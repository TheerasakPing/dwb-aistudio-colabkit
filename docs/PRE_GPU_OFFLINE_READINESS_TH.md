# Pre-GPU Offline Readiness Review (Thai)

**สถานะ:** Offline regression และ CI ผ่าน แต่ Security, Native Installation และ Release Candidate gates ยังไม่ปิด จึงยังไม่เริ่ม Live Colab GPU; GPU จะเป็นขั้นตอนสุดท้ายหลังทุก gate ก่อนหน้าผ่านและผู้ใช้อนุมัติ

**ข้อจำกัด:** เอกสารนี้ไม่ใช่หลักฐานว่า H3 หรือ RelayVSR เคยรันบน GPU จริง และไม่ใช่การอนุมัติ Production Release

## 1. หลักฐานล่าสุด

| รายการ | หลักฐาน | ผล |
|---|---|---|
| Cross-platform regression | [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482) | 13/13 jobs PASS; Windows/macOS/Ubuntu × Python 3.11/3.12; 322 tests per matrix job; Windows CMD recovery test PASS |
| Offline network isolation | Local `test_offline_e2e` with non-loopback socket connections blocked | PASS; complete local workflow uses loopback only |
| Multi-GiB backup/restore | Local isolated 2 GiB synthetic assets+renders fixture | PASS; 131 files, 0 SHA-256 mismatches, 32 MiB traced peak; real media/cancellation still open |
| Root dependency audit | [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482) | `pip-audit` reports no known vulnerabilities in resolved root requirements |
| Colab dependency partial audit | `pip-audit 2.9.0` fresh resolver snapshot | VideoHelperSuite/KJNodes full graphs and H3/Relay non-GPU subsets report no known vulnerabilities; GPU stack excluded and no lockfile yet |
| Reproducible source package | [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482) + artifact verification | Three OS artifacts share identical inner ZIP SHA-256; 185 manifest files verified |
| macOS launcher smoke | Exact Workflow #311 source ZIP rebuilt and executed locally | Inner ZIP SHA matches CI; `Open-Board.command` fresh install, healthy diagnostics, project create/restart and exact 8-file hash preservation PASS; source-version upgrade/rollback PASS; signed native installer remains untested |
| Backup + restore stress | [Workflow #302](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47599449372) | 512 assets + 128 renders, 12 MiB; 643 file hashes ตรงกันหลัง Restore |
| Interrupted restore recovery | [Workflow #289](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47597821136) | 12/12 jobs PASS; extraction interruption และทั้งสอง promotion boundaries |
| Story proposal / localization / accessibility | [Workflow #297](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47598735610) | 33 surfaces, 36 axe scans, zero violations |
| Cut Editor / Audio Library initial load | [Workflow #283](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47540559050) | API initial-load checks ผ่าน |

## 2. Offline gates ที่ตรวจแล้ว

- [x] H3 Colab provider ใช้ `graph.compile_shot()` และ recipe เดิม ไม่เปลี่ยน raw prompt semantics หรือ reference order
- [x] Asset reference ตรวจ path, symlink, file existence และ SHA-256 ก่อนเตรียม payload
- [x] Session ID ต้องเป็น 32-hex; Drive relative path ปฏิเสธ traversal และ unsafe path components
- [x] Notebook สร้างแบบ dynamic ต่อ project/session และไม่มี Google API key, access token, refresh token หรือ Cookie header ฝังใน source
- [x] Notebook ระบุ Drive mount และส่ง Session ID / relative folder ปัจจุบันให้ Worker
- [x] Worker ตรวจ session/Drive destination ก่อนสร้าง worker directory
- [x] Model downloads ตรวจ expected file size และ SHA-256 ก่อน publish ไฟล์
- [x] Worker heartbeat มี worker/session identity และ stale threshold; Queue ตรวจสถานะก่อน dispatch
- [x] Queue priority, cancellation handshake, retry, timeout, lease และ restart recovery มี regression coverage
- [x] เมื่อ request ถูก publish/claim แล้วแต่ไม่มี result receipt ระบบไม่ dispatch ซ้ำอัตโนมัติ
- [x] Generation Manifest เก็บ provider/version, project revision, shot/take, parent lineage, recipe/GPU/seed และ input/output hashes
- [x] Offline performance fixture วัด backup, verification และ restore พร้อมตรวจ SHA-256 ของไฟล์ทั้งหมด
- [x] Process termination ระหว่าง extraction และ restore promotion มี recovery tests ข้าม OS
- [x] Offline E2E lifecycle ผ่านเมื่อบล็อก socket connections ที่ไม่ใช่ loopback
- [x] Root Python dependencies ผ่าน `pip-audit`; transitive Colab ComfyUI/custom-node requirements ยังเป็น security review ที่เปิดอยู่

## 3. สิ่งที่ยังไม่สามารถยืนยันได้โดยไม่ใช้ Colab/GPU จริง

- [ ] Google Drive for desktop ซิงก์โฟลเดอร์ My Drive ที่เลือกไปยัง path ในเครื่องและ Notebook ได้ตรงกัน
- [ ] Colab Runtime จัดสรร GPU L4 หรือ T4 จริง และ `detect_gpu()` รายงานตรงกับ Runtime
- [ ] H3 weights ดาวน์โหลดครบใน Runtime และ ComfyUI โหลด model/nodes ได้จริง
- [ ] Worker heartbeat จริงปรากฏใน Session Drive folder และ UI แสดง Worker ready
- [ ] Board → Queue → Drive request → Worker/ComfyUI → result receipt → local MP4 ทำงานครบ
- [ ] MP4 เปิดเล่นและตรวจภาพ/เสียงได้จริง
- [ ] Generation Manifest input/output SHA-256 ตรงกับไฟล์ MP4 จริง
- [ ] Running cancellation และ restart recovery ทดสอบกับ Worker/Colab จริง
- [ ] RelayVSR 2× ผ่านบน L4 โดยมี parent generation และ manifest ถูกต้อง

## 4. เงื่อนไขก่อนเริ่ม Live GPU

0. ปิด Offline, Security, Native Installation และ Release Candidate acceptance ให้ครบก่อน พร้อม exact-HEAD CI PASS และผู้ใช้อนุมัติอย่างชัดเจน; GPU เป็นขั้นตอนสุดท้ายเท่านั้น
1. ผู้ใช้เปิด DWB Colab Kit และเลือก project/revision ที่อนุมัติแล้ว
2. ผู้ใช้ตรวจ Drive mapping และเลือกโฟลเดอร์ภายใน My Drive
3. ผู้ใช้กดเตรียม Notebook แล้วดาวน์โหลด Notebook ของ Session ปัจจุบัน
4. ผู้ใช้เปิด Colab, เลือก L4 หรือ T4 และกด Run all ด้วยตนเอง
5. ตรวจ Worker ready, Session ID และ heartbeat ก่อนส่งงาน
6. เริ่มจาก H3 หนึ่ง Take; ตรวจ MP4 และ Generation Manifest ก่อนพิจารณา RelayVSR 2×
7. ห้ามส่ง credentials, cookies, tokens หรือข้อมูลลับเข้ามาในแชท/Repository/Log

พื้นที่ Runtime ตาม runbook: H3 ประมาณ 42.5 GB; RelayVSR 2× ประมาณ 5.3 GB เพิ่มเติมสำหรับ upscale

## 5. Release boundary

- Offline CI PASS ไม่เท่ากับ Real GPU Integration PASS
- GitHub-hosted macOS runner ไม่ใช่การตรวจรับเครื่อง Apple Silicon จริง
- ห้ามประกาศ Production Ready หรือเผยแพร่ public release จนกว่า Live GPU gate, native install/upgrade/rollback, manual accessibility review และ release sign-off จะผ่าน
- การทดสอบ Live GPU เป็นขั้นตอนสุดท้ายตามลำดับที่ผู้ใช้กำหนด

Runbook: [COLAB_GPU_INTEGRATION_RUNBOOK_TH.md](COLAB_GPU_INTEGRATION_RUNBOOK_TH.md)
