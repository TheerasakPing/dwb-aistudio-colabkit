# รายงาน Phase 2.3 — Fountain Screenplay Outline & Lossless Import/Export
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. สิ่งที่ส่งมอบ
- `screenplay.py`: Fountain-compatible outline extractor แบบไม่แก้ไขต้นฉบับ
- ตรวจ Scene Heading, Character Cue, Section, Synopsis, Transition, Title Page, Parenthetical, Page Break, Notes และ Boneyard
- รองรับเนื้อหาภาษาไทย/อังกฤษ; Character Cue ภาษาไทยที่ไม่มีรูปแบบตัวพิมพ์ใหญ่ใช้ `@ชื่อ` หรือวาง Parenthetical ต่อจากชื่อเพื่อระบุอย่างชัดเจน
- เพิ่ม API `GET /screenplay/outline` สำหรับสถิติและ Scene Outline
- เพิ่ม API `GET /screenplay/fountain` สำหรับดาวน์โหลด `.fountain`
- เพิ่ม operation `fountain_import` ที่ตรวจ revision และบันทึกผ่าน append-only history
- เพิ่ม UI Fountain สำหรับดู Scene Outline/ตัวละคร/สถิติ นำเข้าไฟล์ และส่งออกต้นฉบับ

## 2. Lossless contract
- `SCRIPT.md` ยังคงเป็น canonical screenplay source
- ไม่มีการ normalize line ending, whitespace หรือ syntax ที่ parser ไม่รู้จัก
- Import เก็บข้อความ UTF-8 ลง `SCRIPT.md` และ history ตามเดิม
- Export ส่งข้อความเดิมกลับโดยไม่แปลง CRLF/CR เป็น LF
- `history.current()` อ่านไฟล์แบบ bytes แล้ว decode UTF-8 เพื่อป้องกัน Python universal-newline conversion ทำลาย line endings
- Legacy prose ที่ไม่มี Fountain syntax ยังคงเปิดได้ โดย parser ไม่สร้าง Scene/Character ปลอม

## 3. ขอบเขตที่ยังไม่อ้างว่าเสร็จ
- นี่คือ Fountain-compatible outline extractor ไม่ใช่ parser ครบทุก grammar ของ Fountain 1.1
- ยังไม่มี rich screenplay editor, pagination จริง, PDF export หรือ screenplay formatting controls
- การ import เป็นการแทนที่บทปัจจุบันหลัง revision check; history เก็บฉบับเดิมไว้
- Browser visual E2E ของหน้าต่าง Fountain ยังต้องตรวจแยก

## 4. Files
- `screenplay.py`
- `history.py`
- `app.py`
- `web/index.html`, `web/app.js`, `web/style.css`
- `tests/test_screenplay.py`, `tests/test_http_integration.py`
- `.github/workflows/offline-checks.yml`

## 5. Verification results
- Fountain parser tests: 7/7 passed.
- HTTP integration tests: import, outline, export, revision guard and history passed.
- Full local suite: 150/150 passed in 16.192 seconds.
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Cross-platform GitHub Actions run `46144529129`: 6/6 jobs passed; 150/150 tests per job; five JavaScript syntax checks passed per job.
- [ ] Browser visual E2E for Fountain workspace.
