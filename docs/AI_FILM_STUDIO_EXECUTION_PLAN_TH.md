# แผนดำเนินงานและตรวจรับฉบับปฏิบัติการ — DWB AI Film Studio

วันที่ตรวจสอบ: 2026-12-06  
Repository: `TheerasakPing/dwb-aistudio-colabkit`  
Branch พัฒนา: `dev`  
Baseline: `main` (ห้ามแก้โดยตรง)  
สถานะ: **IN PROGRESS — NOT READY FOR PRODUCTION RELEASE**

## 1. วัตถุประสงค์

ใช้เอกสารนี้เป็นรายการงานปฏิบัติการต่อจาก Master Plan และ Phase reports ที่มีอยู่ เพื่อปิดงานที่ยังไม่ผ่านจริง โดยไม่ทำซ้ำงานที่ตรวจรับแล้ว และไม่ประกาศว่างานเสร็จเพียงเพราะมี implementation อยู่ใน source code

หลักการ:
- Local-first; เก็บข้อมูลโปรเจกต์ไว้ใน Workspace ของผู้ใช้
- ทำงานใน fork และ branch `dev` เท่านั้น; ไม่แก้ `main` และไม่ push ไป upstream
- ไม่สร้าง mock data ใน production; fixture ใช้ได้เฉพาะ test ที่แยกชัดเจน
- ไม่แก้ไข/เขียนทับข้อมูลจริงของผู้ใช้ในการทดสอบ; ใช้สำเนาและ temporary workspace
- ไม่เริ่ม GPU job, เชื่อม Drive, ส่งข้อมูลออกภายนอก หรือเผยแพร่ Release โดยไม่มีการอนุมัติจากผู้ใช้
- ทุกข้อที่ปิดต้องมี test command, commit SHA, CI run หรือหลักฐาน runtime ที่ตรวจซ้ำได้
- แยก Implemented, Tested, Verified และ Accepted ออกจากกัน

## 2. สถานะฐานที่ตรวจพบ

- Latest verified code/CI snapshot on `dev`: `595c551e3a560a12517b591a678eb8109353179d` (Workflow #306)
- Repository default branch คือ `main`; งานพัฒนาที่ระบุในแผนอยู่บน `dev`
- Phase 0–2 ผ่านเกณฑ์ implementation/offline acceptance ตาม Master Plan
- Phase 4 Review/Edit/Delivery และ Phase 5 AI Director/Multi-Agent ถูกบันทึกว่าผ่าน implementation/acceptance ใน Master Plan; ไม่เปิดทำซ้ำ เว้นแต่ regression test พบปัญหา
- Phase 3: provider contract, H3 adapter compatibility และ Queue 2.0 offline readiness ผ่าน; เหลือ live Colab GPU render acceptance ซึ่งผู้ใช้กำหนดให้เป็นการทดสอบขั้นสุดท้าย
- Phase 6: ทุก sub-phase ยังมี release gates ค้างตามเอกสาร Phase 6 reports

### CI ล่าสุดที่ตรวจได้

Workflow #306, commit `595c551e3a560a12517b591a678eb8109353179d`:
- Windows Python 3.11 / 3.12: PASS
- macOS Python 3.11 / 3.12: PASS
- Ubuntu Python 3.11 / 3.12: PASS
- Chromium Accessibility E2E: PASS
- Chromium Backup/Restore E2E: PASS
- Real-example + synthetic asset/render performance smoke: PASS
- Portable package build + checksum on Windows / macOS / Ubuntu: PASS (3/3)

**12/12 jobs PASS on the same exact commit.** Evidence: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47600186972

### Root cause ที่แก้และตรวจผ่านแล้ว

- Windows/macOS restore interruption test เดิมไม่ได้ intercept filesystem rename ได้สม่ำเสมอ เพราะ path เปรียบเทียบ raw กับ resolved path
- ปรับ failure injection ให้ patch `os.rename` และ normalize destination ด้วย `Path.resolve()`; ไม่ลด assertions เรื่องการกู้ destination เดิม
- Cross-platform regression ผ่านบน Windows, macOS และ Ubuntu ทั้ง Python 3.11/3.12 ใน Workflow #217
- Browser backup/restore E2E ผ่านครบ: สร้างโปรเจกต์, ZIP backup, SHA-256 verify, restore เป็นโปรเจกต์ใหม่, compare plan/script และยืนยันต้นฉบับไม่เปลี่ยน
- Colab worker session path hardening ผ่าน matrix: strict 32-hex session ID, reject traversal/absolute/reserved components และ symlink escape

## 2.1 ลำดับดำเนินงานที่ผู้ใช้ยืนยันล่าสุด

ผู้ใช้กำหนดให้ **การทดสอบ Google Colab GPU จริงเป็นขั้นตอนสุดท้าย** ห้ามเริ่ม live GPU render, H3 take จริง หรือ RelayVSR 2× ระหว่างปิดงานส่วนอื่น

ลำดับปฏิบัติการที่ต้องยึด:
1. ปิด CI / Regression และ automated checks ที่รันแบบ offline
2. ปิด Accessibility และ Localization
3. ปิด Performance และ Security Review
4. ปิด Backup / Restore / Migration / Recovery
5. ปิด Packaging, Release Candidate และเอกสาร
6. ปิด Queue 2.0 และตรวจ Production Engine แบบ offline โดยไม่เริ่ม GPU job
7. ทำ Final Pre-GPU Readiness Review: ตรวจ credentials handling, notebook, Drive mapping, manifests, queue state, cancellation/recovery และ runbook โดยไม่เชื่อมต่อหรือใช้ GPU จริง
8. **ขั้นตอนสุดท้ายของการทดสอบ:** ผู้ใช้อนุมัติ Live Colab Runtime แล้วจึงทำ H3 GPU render จริงและ RelayVSR 2× พร้อมเก็บหลักฐาน

การสร้าง Release Candidate และตรวจแพ็กเกจแบบ offline ทำได้ก่อน GPU test; ห้ามเผยแพร่ public Production Release หรือประกาศ end-to-end production acceptance จนกว่า GPU gate ขั้นสุดท้ายจะผ่าน

## 3. ลำดับการดำเนินงาน

### Gate A — ทำให้ CI บน exact HEAD กลับมาเขียว

รายการ:
- [x] ดึง log ของ job Windows Python 3.12 และ macOS Python 3.11
- [x] แยก root cause ตาม traceback/test name/platform
- [x] เพิ่ม regression test ที่จำลอง filesystem interruption ได้
- [x] แก้ failure-injection test โดยไม่ลด security/data-integrity assertions
- [x] ตรวจ Python tests และ JavaScript syntax (`node --check` สำหรับ locale/app/dashboard/graph)
- [x] รัน GitHub Actions matrix 3 OS × Python 3.11/3.12
- [x] ยืนยัน 6/6 OS/Python jobs และ 3/3 package OS jobs PASS บน commit `84f5672` (Workflow #217)
- [x] บันทึก commit SHA, run URL และผลแต่ละ job

Exit: 6/6 jobs PASS บน exact same HEAD; ไม่มี cancelled/queued job ที่ถูกนับเป็น PASS

### Gate B — Phase 6.2 Accessibility

- [x] Skip links และ semantic landmarks มี implementation
- [x] Reduced-motion support มี implementation
- [x] Chromium accessibility E2E ผ่านใน Workflow #217
- [x] ตรวจ axe WCAG 2.0/2.1/2.2 A/AA และ responsive/mobile checks ใน Workflow #217; zero violations
- [ ] ตรวจ keyboard-only navigation ทุก workflow สำคัญ (ยังผ่านเฉพาะ skip-link และ Timeline dialog)
- [x] ตรวจ skip-link focus, route preservation และ Timeline keyboard open/close; [ ] ตรวจ focus trap/return ครบทุก dialog
- [x] ตรวจ Board accessible name และ axe accessible-name/rule checks; [ ] manual control review
- [ ] ทำ manual screen-reader review บน platform ที่รองรับ
- [x] บันทึก axe WCAG 2.2 A/AA findings; zero violations ใน 36 scans
- [ ] Reviewer sign-off

Exit: browser audit ครบทุกหน้าและ viewport, ไม่มี critical/serious violation ที่ยังไม่แก้, keyboard และ screen-reader review มีหลักฐาน

### Gate C — Phase 6.3 Thai / English Localization

- [ ] ทำ inventory ของ visible UI strings จากทุก workspace และ modal (ปัจจุบัน audited 33 surfaces)
- [x] ตรวจ Project Library, Story, Fountain, Story Bible, Scene/Shot, Character/Location/Prop/Wardrobe ใน 28 surfaces ที่กำหนด
- [x] ตรวจ Storyboard, Continuity, Story Assistant, Agent Dashboard, QC, Timeline, Review Cut และ Export
- [x] ตรวจ Live Colab, Drive settings, folder picker และ static status labels; [ ] dynamic Queue/Worker errors
- [x] ตรวจ dialogs, forms, placeholders และ accessible attributes ใน 28 surfaces; [ ] tooltips, validation, toast, notifications และ empty/error states ทั้งหมด
- [x] แปล UI strings ที่พบใน audit และ preserve user-authored story/script/project content; [ ] remaining UI states
- [x] ตรวจ static accessibility attribute mapping และ JS syntax; [ ] exhaustive missing-key/fallback audit
- [x] ตรวจ locale persistence หลัง reload และการเปลี่ยนภาษาโดยไม่ reload
- [ ] ตรวจ date/number/plural formatting และ HTML lang
- [ ] ทดสอบ text overflow, clipping, wrapping บน desktop/mobile
- [ ] เพิ่ม automated coverage ให้ครอบคลุม UI strings ทั้งแอป
- [x] Chromium E2E ไทย/อังกฤษบน commit `8c061016` สำหรับ 28 surfaces
- [ ] Thai linguistic review และ reviewer sign-off

Exit: ไม่มี UI string ที่ตกหล่นโดยไม่จัดประเภท, locale คงอยู่หลัง reload, E2E ทั้งสองภาษา PASS และผ่าน human review

### Gate D — Phase 6.4 Performance & Security

Performance:
- [x] Existing example performance smoke
- [x] Synthetic 1,000-shot catalog
- [x] Concurrent catalog reads 8 workers / 32 requests
- [x] ทบทวน CI performance artifact #217; [ ] กำหนด budgets จาก target-machine baseline จริง
- [x] เพิ่ม fixture 512 assets + 128 renders (12 MiB); [ ] multi-GB render fixture
- [x] วัด memory, backup/verify, catalog latency และ concurrent workload บน CI; [ ] cold/warm และ target-machine workloads
- [ ] วัดบนเครื่องเป้าหมายจริงแยกจาก GitHub-hosted runner

Security:
- [x] Security headers/CSP และ Origin/Host policy มี tests
- [x] Image import validation, size/dimension limits, metadata stripping และ symlink checks มี tests
- [x] Source review local server loopback binding และ browser/CLI trust boundary; [ ] native OS review
- [x] ทดสอบ Colab worker traversal/absolute/reserved/symlink escape และ existing archive/path regression; [ ] native OS residual review
- [x] Source review FFmpeg argv/no-shell และ bounded timeout; [ ] native OS/cancellation review
- [x] ตรวจว่า Drive mapping เก็บเฉพาะ local/relative paths และ worker session ID; [ ] exhaustive secret/log redaction review
- [ ] ตรวจ dependency/security advisories และ document residual risk
- [ ] ทำ security review บน macOS/Windows target environments
- [ ] Reviewer sign-off

Exit: performance budgets มีหลักฐาน, large-asset stress tests ผ่าน, security findings ถูกแก้หรือจัดระดับ/อนุมัติเป็น residual risk อย่างชัดเจน

### Gate E — Phase 6.5 Backup / Migration / Upgrade

- [x] Versioned backup, manifest และ SHA-256 verification implementation
- [x] Restore staging และ atomic promotion implementation
- [x] Backup-first manifest migration และ guarded rollback implementation
- [x] Focused backup/restore/migration regression tests
- [x] Chromium backup/restore E2E PASS บน commit `84f5672` (Workflow #217)
- [x] Full 6-job OS/Python matrix PASS บน commit `84f5672` (Workflow #217)
- [x] ทดสอบ round-trip กับ checked-in Yuna representative fixture ที่มี Story, screenplay, assets, history และ renders
- [ ] ทดสอบกับสำเนา sanitized ของ user project บน target machine หากต้องการยืนยันข้อมูลจริง; ห้ามใช้ไฟล์ต้นฉบับเพียงชุดเดียว
- [x] มี test exception ที่ staging-to-destination promotion boundary
- [x] ทดสอบ process termination จริงในแต่ละ promotion boundary และ recovery (Workflow #289, 12/12 PASS)
- [x] ทดสอบ extraction interruption; ยืนยันต้นฉบับไม่เปลี่ยนและ staging ที่ค้างถูกเก็บไว้เพื่อตรวจสอบ (Workflow #289)
- [x] วัด backup/verify/restore synthetic assets+renders 12 MiB และตรวจ SHA-256 ครบ 643 ไฟล์ (Workflow #302)
- [ ] วัด multi-GB backup/restore พร้อม progress/cancel behavior บน target hardware
- [ ] ยืนยัน project IDs, revisions, assets, selected takes/renders และ manifests หลัง restore/migration
- [ ] ทดสอบ upgrade/rollback ของ launcher บนเครื่อง macOS Apple Silicon และ Windows จริง
- [ ] Reviewer sign-off

Exit: browser E2E, CI, interruption recovery และ target-machine upgrade/rollback ผ่าน โดยไม่ทำข้อมูลต้นฉบับสูญหาย

### Gate F — Phase 6.6 Packaging & Release

- [x] Versioned portable source package
- [x] SHA-256 manifest และ sidecar checksum generation
- [x] Exclude workspace data, backups, renders, runtime state, caches, logs และ secret files
- [x] Build, extract, verify manifest/checksums และ compile packaged Python sources บน Windows, macOS และ Ubuntu (Workflow #231, 3/3)
- [ ] Clean install และ dependency bootstrap บนทุก OS
- [ ] เปิด Workspace เดิมและยืนยันข้อมูลไม่สูญหาย
- [ ] Upgrade/rollback และ backup/restore acceptance
- [ ] ตรวจ README, README_TH, troubleshooting, known limitations และ recovery guide
- [ ] Release notes และ version metadata
- [ ] รวม CI, browser, security, accessibility, localization และ migration evidence
- [ ] Final reviewer sign-off
- [ ] ขออนุมัติผู้ใช้ก่อนสร้าง public Release

Exit: release candidate ผ่าน platform matrix และ data-preservation tests; ห้ามใช้คำว่า Production Ready หรือเผยแพร่ release ก่อนทุก gate ผ่าน

## 4. Phase 3 — Production Engine / Colab GPU Gate

Phase 3 เป็น integration gate แยกจาก Phase 6 และต้องปิดก่อนอ้างว่าระบบสร้างวิดีโอจริงได้ครบวงจร

### 3.1 Queue 2.0

- [x] ตรวจ current queue implementation เทียบ Phase 3 report
- [x] ตรวจและทดสอบ priority, cancel, retry, timeout, concurrency limit และ idempotency
- [x] ตรวจ worker lease/heartbeat, stale-job detection และ restart recovery
- [x] ทดสอบ queued cancellation และ running cancellation
- [x] ทดสอบ ambiguous result receipt โดยไม่ dispatch ซ้ำอัตโนมัติ
- [x] ทดสอบ restart รอบ enqueue, claim/running และ result receipt; published request ที่ผลไม่แน่ชัดต้องไม่ dispatch ซ้ำ
- [x] เพิ่ม regression tests และยืนยัน Windows/Ubuntu CI + Chromium E2E; [x] macOS Python 3.11/3.12 CI jobs completed/success on Workflow #304

Exit: queue job lifecycle ถูกต้องหลัง restart; ไม่มี duplicate render โดยไม่ตั้งใจ; retry/cancel state ตรวจสอบย้อนกลับได้

### 3.2 Live Colab GPU acceptance

Pre-GPU offline readiness record: [PRE_GPU_OFFLINE_READINESS_TH.md](PRE_GPU_OFFLINE_READINESS_TH.md).

#### Offline notebook preflight — completed before GPU

- [x] Generate Notebook dynamically for the current project and Session ID.
- [x] Reject invalid Session IDs and unsafe Drive relative paths, including traversal.
- [x] Verify Notebook source mounts Drive and routes the current Session ID / relative folder to the Worker.
- [x] Verify no Google API key, access token, refresh token or Cookie header is embedded in generated Notebook source.
- [x] Windows/macOS/Ubuntu × Python 3.11/3.12 regression matrix PASS; Workflow #304 12/12.
- [ ] Manually inspect the generated Notebook from the installed app and confirm the Drive folder mapping before approving any Colab Runtime.

Evidence: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47599750590.

ข้อกำหนดที่ต้องให้ผู้ใช้ดำเนินการ/อนุมัติ:
- เตรียม Google Drive for desktop และ Google Colab account
- เลือก GPU L4 หรือ T4 ตามสิทธิ์/ทรัพยากรที่มี
- ตรวจ Notebook ที่สร้างจาก Session ปัจจุบันและ Session ID
- กด Run all และอนุญาต mount Drive ด้วยตนเอง
- ยืนยัน Worker ready และ heartbeat/session ตรงกัน
- อนุมัติการรันหนึ่ง H3 Take จริง

Acceptance:
- [ ] GPU ที่ detect ได้ตรงกับ Colab runtime จริง
- [ ] Worker/Session/Drive folder identity ตรงกัน
- [ ] Board → Queue → Drive request → Worker/ComfyUI → result receipt → local MP4 ครบ
- [ ] MP4 เปิดเล่นได้และตรวจภาพ/เสียงได้จริง
- [ ] Generation Manifest input/output SHA-256 ตรงกับไฟล์จริง
- [ ] บันทึก GPU, model, seed, parameters, revision, timing และ error
- [ ] ไม่มี secret/credential ใน repository, notebook ที่แชร์ หรือ logs
- [ ] ทดสอบ cancellation/restart recovery ตามเวลาที่ผู้ใช้อนุมัติ
- [ ] ทดสอบ RelayVSR 2× บน L4 แยกจาก H3 generation
- [ ] บันทึก PASS/FAIL และข้อจำกัด

Exit: อย่างน้อยหนึ่ง H3 render จริงบน Colab GPU ผ่านครบทุก acceptance; Offline CI ไม่สามารถแทนหลักฐานนี้ได้

Runbook: [COLAB_GPU_INTEGRATION_RUNBOOK_TH.md](COLAB_GPU_INTEGRATION_RUNBOOK_TH.md)

## 5. Phase ที่ไม่เปิดทำซ้ำ

- Phase 0–2: คงสถานะผ่านตาม Master Plan; แก้เฉพาะ regression ที่พบ
- Phase 4: Review/Edit/Delivery คงสถานะ implementation ผ่าน; ทดสอบ regression ร่วมกับ Release
- Phase 5: AI Director/Multi-Agent คงสถานะผ่านตาม acceptance report; ห้ามเพิ่ม autonomous destructive actions หรือ bypass human approval

## 6. Release checklist — Definition of Done

ถือว่าโครงการพร้อม Release เมื่อครบทุกข้อ:
- [x] CI 6/6 OS/Python matrix jobs และ 13/13 total workflow jobs PASS บน exact HEAD (Workflow #306)
- [ ] Accessibility browser + keyboard + screen-reader review ผ่าน
- [ ] Localization Thai/English ครบทุก workspace
- [ ] Performance และ security review ผ่าน
- [ ] Backup/restore/migration ผ่าน; interruption recovery tests PASS on Workflow #289, native upgrade/rollback and representative user-project acceptance remain
- [ ] macOS Apple Silicon clean install/upgrade/rollback ผ่าน
- [ ] Windows clean install/upgrade/rollback ผ่าน
- [ ] Portable package/checksum verified
- [ ] Phase 3 Queue 2.0 และ live Colab GPU H3 render ผ่าน
- [ ] Release docs และ evidence bundle ครบ
- [ ] ผู้ใช้อนุมัติ version และ public release

## 7. วิธีรายงานความคืบหน้า

ทุกงานต้องรายงาน:
1. Task ID / Phase / acceptance criteria
2. Files changed และเหตุผล
3. Tests executed พร้อม command และจำนวน tests
4. CI run URL และ exact commit SHA
5. Known limitations / residual risks
6. สถานะ: PLANNED, IN PROGRESS, IMPLEMENTED, VERIFIED, ACCEPTED หรือ BLOCKED

ห้ามเปลี่ยนสถานะเป็น VERIFIED/ACCEPTED หากไม่มีหลักฐานตรงกับ exact code revision ที่ตรวจรับ
