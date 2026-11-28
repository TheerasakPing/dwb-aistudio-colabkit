# รายงาน Phase 2.6 — Storyboard Workflow & Frame Order
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. สิ่งที่ส่งมอบ
- เพิ่ม `reorder_shot` mutation สำหรับย้ายเฟรมในลำดับ `plan.shots`
- การจัดลำดับทุกครั้งตรวจ revision และสร้าง history revision ใหม่
- เพิ่ม `storyboard_note` ต่อ Shot จำกัดไม่เกิน 4,000 ตัวอักษร
- Client รุ่นเก่าที่แก้ Shot โดยไม่ส่ง `storyboard_note` จะรักษาบันทึกเดิม
- เพิ่ม Storyboard workspace แสดงเฟรมตาม Scene พร้อม preview, duration, note และปุ่มเลื่อนขึ้น/ลง
- สร้าง `BOARD.md` และ `BOARD.html` โดยจัดกลุ่มตาม Scene และแสดง Storyboard note
- ทุก mutation ผ่าน `dwb.check()` จึงยังตรวจ SHA-256 asset และ Story references ก่อน persist

## 2. Safety / compatibility
- Shot ID ไม่เปลี่ยนเมื่อ reorder
- การ reorder ไม่แก้ `scene_id` หรือ asset references
- Index ที่อยู่นอกช่วงหรือ Shot ที่ไม่มีอยู่ถูกปฏิเสธ
- `storyboard_note` เป็น optional; Legacy plan และ Shot เดิมยัง valid
- ทุกการเปลี่ยนแปลงถูกบันทึกใน append-only history

## 3. Files
- `app.py` — reorder operation and legacy note preservation
- `dwb.py` — storyboard note validation
- `board.py` — scene-grouped Markdown/HTML storyboard
- `web/index.html`, `web/app.js`, `web/style.css` — Storyboard workspace
- `tests/test_http_integration.py` — reorder, note preservation, generated board and history test

## 4. Verification results
- Storyboard HTTP integration: PASS — reorder, preserve note with legacy client, generated BOARD.md/HTML and reject invalid index.
- Full local suite: 157/157 passed in 18.499 seconds.
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Cross-platform GitHub Actions run `46145880768`: 6/6 jobs passed; 157/157 tests per job; five JavaScript syntax checks passed per job.
- [ ] Browser visual E2E for Storyboard workspace.

## 5. Scope boundary
- Frame reordering is global across the Shot sequence; grouping by Scene is a presentation view.
- No timeline editing, trim handles, audio tracks or render scheduling in this sub-phase.
