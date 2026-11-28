# รายงาน Phase 2.7 — Production Export Package
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. สิ่งที่ส่งออกได้
- Screenplay PDF ภาษาไทย โดยฝังฟอนต์ Anuphan และรักษาบรรทัดต้นฉบับ
- Storyboard PDF พร้อมภาพเฟรม รายละเอียดกล้อง/เสียง/การแสดง และบันทึก
- Scene Breakdown CSV
- Storyboard CSV
- Portable ZIP package รวม shots.json, SCRIPT.md, review.json, H3 inputs, Fountain, Story Bible JSON, BOARD HTML/Markdown, Continuity report, CSV, PDF และภาพอ้างอิง
- manifest.json ระบุ source revision, event metadata, file count, byte size และ SHA-256 ต่อไฟล์

## 2. Revision / Integrity
- ทุก endpoint อ่าน snapshot ปัจจุบันภายใต้ project lock
- การ export ไม่สร้าง project revision และไม่เขียนทับ canonical files
- ไฟล์ ZIP มี manifest ตรวจสอบ hash ได้ครบทุกไฟล์ (ยกเว้น manifest เองซึ่งเป็นตัวบรรจุรายการ)
- Story Bible images และ Shot media ถูกคัดลอกจาก content-addressed assets
- PDF ใช้ฟอนต์ Anuphan ที่ bundled มากับแอป ไม่ต้องพึ่ง network/font ภายนอก

## 3. Endpoints
- `GET /api/boards/{id}/export/screenplay.pdf`
- `GET /api/boards/{id}/export/storyboard.pdf`
- `GET /api/boards/{id}/export/scenes.csv`
- `GET /api/boards/{id}/export/storyboard.csv`
- `GET /api/boards/{id}/export/package.zip`
- `GET /api/boards/{id}/export/print` (print-ready HTML)

## 4. Files
- `project_export.py` — CSV, PDF และ portable ZIP builder
- `app.py` — revision-pinned export endpoints
- `web/app.js`, `web/index.html`, `web/style.css` — Export workspace
- `requirements.txt` — ReportLab PDF renderer
- `tests/test_http_integration.py` — API, PDF signatures, ZIP contents, manifest hashes และ no-new-revision assertions

## 5. Verification results
- Full local suite: 158/158 passed in 18.522 seconds.
- Export HTTP integration: PASS — PDF signatures, ZIP file set, Story Bible/Scene CSV, image bytes and revision pin.
- ZIP manifest: every listed file size and SHA-256 verified.
- Screenplay PDF includes the embedded Anuphan font.
- Export requests do not create extra project revisions.
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Cross-platform GitHub Actions run `46146688626`: 6/6 jobs passed; 158/158 tests per job; five JavaScript syntax checks passed per job.
- [ ] Browser visual E2E for Export workspace.

## 6. ขอบเขต
- PDF เป็นเอกสารสำหรับอ่าน/พิมพ์ ไม่ใช่ไฟล์ต้นฉบับที่แก้ไขกลับเข้า Story Model ได้
- manifest เป็น SHA-256 integrity list ไม่ใช่ digital signature
- Browser visual E2E ของหน้าต่าง Export ยังไม่ผ่านการตรวจด้วย browser จริง
