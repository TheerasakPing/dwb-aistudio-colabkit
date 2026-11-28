# รายงาน Phase 2.2 — Scene Breakdown & Shot Mapping
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. ขอบเขตที่ส่งมอบ
- เพิ่ม Scene create/update ผ่าน operation `scene` โดยสร้าง Story container เฉพาะเมื่อผู้ใช้เพิ่มฉาก
- เพิ่ม Scene delete ผ่าน `delete_scene`
- Scene ทุกการเปลี่ยนแปลงใช้ project revision guard และ append-only history เดิม
- เพิ่มการผูก Shot กับ Scene ผ่าน `shot.scene_id`
- การแก้ Shot จาก client รุ่นเก่าที่ไม่ส่ง `scene_id` จะรักษาความสัมพันธ์เดิมไว้
- ส่งค่า `scene_id` ว่างเพื่อยกเลิกการผูกฉาก
- ป้องกันการลบ Scene ที่ยังถูกอ้างถึงโดย Shot หรือ Beat
- เพิ่ม Scene workspace UI สำหรับดูจำนวน Shot/Beat เพิ่ม แก้ไข และลบ Scene
- เพิ่ม Scene selector ใน Shot editor และแสดง Scene ID ในลำดับช็อต

## 2. Files
- `app.py` — Scene mutations and Shot relationship preservation
- `web/index.html` — Scene workspace toolbar entry
- `web/app.js` — Scene manager, Scene form and Shot-to-Scene selector
- `web/style.css` — Scene workspace layout
- `tests/test_http_integration.py` — API/history/compatibility regression

## 3. Safety and compatibility
- ทุก mutation ตรวจ `version` ก่อนเขียน
- `history.commit()` เรียก `dwb.check()` ก่อน persist; dangling `scene_id` จึงถูกปฏิเสธ
- Scene ที่ยังมี Shot/Beat อ้างอิงจะลบไม่ได้
- Legacy plan ที่ไม่มี `story` ยังคงไม่มี Story data จนกว่าผู้ใช้จะเพิ่ม Scene
- การแก้ Shot จาก client เก่าจะไม่ทำให้ `scene_id` หาย

## 4. Verification results
- Targeted HTTP integration test: PASS — create Scene, assign Shot, legacy Shot update, reject linked Scene deletion, unassign Shot, delete Scene, verify history.
- Full local suite: 141/141 passed in 15.221 seconds.
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Cross-platform GitHub Actions run `46143850408`: 6/6 jobs passed; 141/141 tests per job; five JavaScript syntax checks passed per job.
- [ ] Browser visual E2E remains a separate acceptance check before declaring UI polish complete.
