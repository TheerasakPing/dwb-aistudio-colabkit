# แผนดำเนินงานและตรวจรับฉบับปฏิบัติการ — DWB AI Film Studio

วันที่ตรวจสอบ: 2026-12-05  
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

- Branch `dev` ที่ตรวจ: `02f4aae238d3498d361f40ea2ea4110a390d6379`
- Repository default branch คือ `main`; งานพัฒนาที่ระบุในแผนอยู่บน `dev`
- Phase 0–2 ผ่านเกณฑ์ implementation/offline acceptance ตาม Master Plan
- Phase 4 Review/Edit/Delivery และ Phase 5 AI Director/Multi-Agent ถูกบันทึกว่าผ่าน implementation/acceptance ใน Master Plan; ไม่เปิดทำซ้ำ เว้นแต่ regression test พบปัญหา
- Phase 3: provider contract และ H3 adapter compatibility มี offline coverage; Queue 2.0 ยังมีรายการค้าง และ real Colab GPU render ยังไม่ผ่านการตรวจรับ
- Phase 6: ทุก sub-phase ยังมี release gates ค้างตามเอกสาร Phase 6 reports

### CI ล่าสุดที่ตรวจได้

Workflow #140, commit `02f4aae238d3498d361f40ea2ea4110a390d6379`:
- Portable source package: PASS
- Chromium accessibility E2E: PASS
- Ubuntu Python 3.12 job: PASS
- Windows Python 3.12 regression job: FAIL
- macOS Python 3.11 regression job: FAIL
- macOS Python 3.12 job: CANCELLED
- ต้องดึง failure logs/tracebacks ของ Windows และ macOS เพื่อหาสาเหตุจริงก่อนแก้ ห้ามเดาสาเหตุหรือแก้ test ให้ผ่านด้วยการลด assertion

CI run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46992899423

### Root cause ที่ตรวจพบหลังอ่าน CI job logs

- Windows Python 3.11/3.12 และ macOS Python 3.11 ล้มที่ test เดียวกัน: `test_interrupted_restore_promotion_restores_previous_destination` โดย `OSError` ที่ test คาดหวังไม่ถูก raise
- Restore implementation resolve parent directory ก่อนสร้าง destination (`candidate.parent.resolve()`) แต่ test เปรียบเทียบ destination แบบ raw path กับ path ที่ถูก resolve แล้ว ทำให้ failure-injection hook ไม่ match บน runner บาง OS; จึงยังไม่ได้จำลอง interruption ตามที่ตั้งใจ
- การทดลอง patch concrete `Path.rename` ใน commit `1e39765` ยังไม่แก้ เพราะเงื่อนไข path comparison เดิมยังไม่ normalize
- ปรับ test ล่าสุดให้ patch `os.rename` โดยตรง และเทียบ `Path(destination).resolve()` กับ `target.resolve()`; คง assertion ว่า promotion ถูกขัดจังหวะและ destination เดิมต้องถูกคืนสภาพ
- การแก้ล่าสุด commit `c44f9b2b4f3d70b07d2bff12180d9be317568a25`; Workflow #145 กำลังทำ cross-platform matrix และ browser jobs จึงยังไม่ถือว่า Gate A ผ่าน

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
- [ ] ดึง log ของ job Windows Python 3.12 และ macOS Python 3.11
- [ ] แยก root cause ตาม traceback/test name/platform
- [ ] ทำซ้ำปัญหาใน environment ที่เหมาะสม หรือเพิ่ม regression test ที่ reproduce ได้
- [ ] แก้ implementation โดยไม่ลดความเข้มของ security/data-integrity assertions
- [ ] ตรวจ Python compile, full unittest, JavaScript syntax และ diff whitespace
- [ ] รัน GitHub Actions matrix 3 OS × Python 3.11/3.12
- [ ] ยืนยัน 6/6 jobs PASS บน commit เดียวกัน
- [ ] บันทึก commit SHA, run URL, จำนวน tests และผลแต่ละ job

Exit: 6/6 jobs PASS บน exact same HEAD; ไม่มี cancelled/queued job ที่ถูกนับเป็น PASS

### Gate B — Phase 6.2 Accessibility

- [x] Skip links และ semantic landmarks มี implementation
- [x] Reduced-motion support มี implementation
- [x] Chromium accessibility E2E ผ่านใน run #140
- [ ] ตรวจผล axe ทั้ง Project Library, Board, Dialogs และ Mobile viewport จาก artifact/log ของ run #140
- [ ] ตรวจ keyboard-only navigation ทุก workflow สำคัญ
- [ ] ตรวจ focus order, focus visibility, focus trap/return และ route preservation
- [ ] ตรวจชื่อ/role/value ของ controls และ accessible labels
- [ ] ทำ manual screen-reader review บน platform ที่รองรับ
- [ ] บันทึก WCAG 2.2 A/AA findings และ disposition
- [ ] Reviewer sign-off

Exit: browser audit ครบทุกหน้าและ viewport, ไม่มี critical/serious violation ที่ยังไม่แก้, keyboard และ screen-reader review มีหลักฐาน

### Gate C — Phase 6.3 Thai / English Localization

- [ ] ทำ inventory ของ visible UI strings จากทุก workspace และ modal
- [ ] ตรวจ Project Library, Story, Fountain, Story Bible, Scene/Shot, Character/Location/Prop/Wardrobe
- [ ] ตรวจ Storyboard, Continuity, Story Assistant, Agent Dashboard, QC, Timeline, Review Cut และ Export
- [ ] ตรวจ Live Colab, Drive picker, Queue, Worker status และ generation errors
- [ ] ตรวจ dialogs, forms, tooltips, placeholders, validation, toast, notifications และ empty/error states
- [ ] แปล UI ที่ยัง hard-code; ไม่แปล user-authored story/script/project content
- [ ] ตรวจ missing translation keys และ fallback behavior
- [ ] ตรวจ locale persistence หลัง reload และการเปลี่ยนภาษาโดยไม่ reload
- [ ] ตรวจ date/number/plural formatting และ HTML lang
- [ ] ทดสอบ text overflow, clipping, wrapping บน desktop/mobile
- [ ] เพิ่ม automated coverage ให้ครอบคลุม UI strings ทั้งแอป
- [ ] Chromium E2E ทั้งภาษาไทยและอังกฤษบน exact HEAD
- [ ] Thai linguistic review และ reviewer sign-off

Exit: ไม่มี UI string ที่ตกหล่นโดยไม่จัดประเภท, locale คงอยู่หลัง reload, E2E ทั้งสองภาษา PASS และผ่าน human review

### Gate D — Phase 6.4 Performance & Security

Performance:
- [x] Existing example performance smoke
- [x] Synthetic 1,000-shot catalog
- [x] Concurrent catalog reads 8 workers / 32 requests
- [ ] ทบทวน CI performance artifacts และกำหนด budgets จากข้อมูล baseline จริง
- [ ] เพิ่ม fixture ขนาดใหญ่สำหรับ asset collections และ multi-GB render collections
- [ ] วัด cold/warm load, memory, backup/verify, catalog latency และ concurrent workload
- [ ] วัดบนเครื่องเป้าหมายจริงแยกจาก GitHub-hosted runner

Security:
- [x] Security headers/CSP และ Origin/Host policy มี tests
- [x] Image import validation, size/dimension limits, metadata stripping และ symlink checks มี tests
- [ ] ทบทวน local server binding, port exposure และ browser/CLI trust boundary
- [ ] ทบทวน path traversal, symlink, archive extraction, ZIP bomb, collision และ file permission cases
- [ ] ทบทวน subprocess/FFmpeg invocation, timeout, cancellation และ output containment
- [ ] ทบทวน Colab/Drive credentials, secrets, logs และ diagnostic redaction
- [ ] ตรวจ dependency/security advisories และ document residual risk
- [ ] ทำ security review บน macOS/Windows target environments
- [ ] Reviewer sign-off

Exit: performance budgets มีหลักฐาน, large-asset stress tests ผ่าน, security findings ถูกแก้หรือจัดระดับ/อนุมัติเป็น residual risk อย่างชัดเจน

### Gate E — Phase 6.5 Backup / Migration / Upgrade

- [x] Versioned backup, manifest และ SHA-256 verification implementation
- [x] Restore staging และ atomic promotion implementation
- [x] Backup-first manifest migration และ guarded rollback implementation
- [x] Focused backup/restore/migration regression tests
- [ ] Chromium backup/restore E2E PASS บน exact latest HEAD
- [ ] Full 6-job CI PASS บน exact same HEAD
- [ ] ทดสอบกับสำเนา project representative ที่มี Story, screenplay, assets, history และ renders
- [x] มี test exception ที่ staging-to-destination promotion boundary
- [ ] ทดสอบ process termination จริงในแต่ละ promotion boundary และ recovery
- [ ] ทดสอบ extraction interruption และ cleanup ของ staging/replaced folders
- [ ] วัด backup/restore large assets และ renders พร้อม progress/cancel behavior
- [ ] ยืนยัน project IDs, revisions, assets, selected takes/renders และ manifests หลัง restore/migration
- [ ] ทดสอบ upgrade/rollback ของ launcher บนเครื่อง macOS Apple Silicon และ Windows จริง
- [ ] Reviewer sign-off

Exit: browser E2E, CI, interruption recovery และ target-machine upgrade/rollback ผ่าน โดยไม่ทำข้อมูลต้นฉบับสูญหาย

### Gate F — Phase 6.6 Packaging & Release

- [x] Versioned portable source package
- [x] SHA-256 manifest และ sidecar checksum generation
- [x] Exclude workspace data, backups, renders, runtime state, caches, logs และ secret files
- [ ] ตรวจ archive และ checksum บน Windows, macOS และ Ubuntu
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

- [ ] ตรวจ current queue implementation เทียบ Phase 3 report
- [ ] ตรวจ priority, cancel, retry, timeout, concurrency limit และ idempotency
- [ ] ตรวจ worker lease/heartbeat, stale-job detection และ restart recovery
- [ ] ทดสอบ queued cancellation และ running cancellation
- [ ] ทดสอบ ambiguous result receipt โดยไม่ dispatch ซ้ำอัตโนมัติ
- [ ] ทดสอบ restart ระหว่าง enqueue, claim, render และ result publication
- [ ] เพิ่ม regression tests และ cross-platform CI evidence

Exit: queue job lifecycle ถูกต้องหลัง restart; ไม่มี duplicate render โดยไม่ตั้งใจ; retry/cancel state ตรวจสอบย้อนกลับได้

### 3.2 Live Colab GPU acceptance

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
- [ ] CI 6/6 PASS บน exact HEAD
- [ ] Accessibility browser + keyboard + screen-reader review ผ่าน
- [ ] Localization Thai/English ครบทุก workspace
- [ ] Performance และ security review ผ่าน
- [ ] Backup/restore/migration/interruption recovery ผ่าน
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
