# รายงาน Phase 2.4 — Story Bible Entity Workspace
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. ขอบเขตที่ส่งมอบ
- Story Bible UI แบบแยกหมวด: Character, Location, Prop และ Wardrobe
- เพิ่ม/แก้ไข/ลบ Entity ด้วย stable IDs และ revision guard
- แนบภาพอ้างอิงผ่าน content-addressed asset store เดิม
- Scene Breakdown เชื่อม Location, Characters, Props และ Wardrobe ได้
- ลำดับ Scene และสถานะยังคงใช้ Story schema เดิม
- Story Overview รองรับ Logline, Synopsis, Genre, Target Audience, Premise, Central Conflict, Stakes และ Themes
- เพิ่ม Acts/Beats CRUD พร้อม revision guard และป้องกันลบ Act ที่ยังถูก Scene/Beat อ้างถึง

## 2. Integrity rules
- Entity ทุกตัวผ่าน `story-v1.schema.json` และ `story.validate()` ก่อน persist
- IDs ซ้ำข้าม collection ถูกปฏิเสธ
- ลบ Character ไม่ได้หาก Scene, Prop หรือ Wardrobe ยังอ้างถึง
- ลบ Location/Prop/Wardrobe ไม่ได้หาก Scene ยังอ้างถึง
- ผู้ใช้ต้องถอดความเชื่อมโยงก่อนลบ เพื่อไม่ให้เกิด dangling references
- ภาพอ้างอิงไม่ถูกลบอัตโนมัติเมื่อ Entity ถูกลบ เพราะ asset อาจถูกใช้งานร่วม; Asset Registry จะแสดงไฟล์ orphan ให้ตรวจสอบ
- ทุก mutation ใช้ revision guard และ append-only history

## 3. Files
- `app.py` — Story Bible create/update/delete operations and reference guards
- `web/index.html` — Story Bible toolbar entry
- `web/app.js` — category workspace, entity forms, image upload, Scene relationship selectors
- `web/style.css` — Bible workspace layout
- `tests/test_http_integration.py` — API, asset, revision and deletion guard integration test

## 4. Verification results
- Story Bible API integration: PASS — create all four entity types, attach image, link Scene, reject four dangling deletes, unlink and delete safely.
- Full local suite: 151/151 passed in 16.882 seconds.
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Cross-platform GitHub Actions run `46145038988`: 6/6 jobs passed; 151/151 tests per job; five JavaScript syntax checks passed per job.
- [ ] Browser visual E2E for Story Bible and Scene relationship selectors.

## 5. Scope boundary
- Character relationship map and per-scene prop/wardrobe state timeline remain later work.
- AI suggestions are proposals and require explicit approval before mutation.
