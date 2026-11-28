# รายงาน Phase 2.5 — Read-only Continuity Rules Engine
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. กฎตรวจสอบ
- Shot ที่ยังไม่ผูก Scene
- Scene ที่ยังไม่มี Shot หรือ Location
- Prop owner ไม่อยู่ในรายชื่อตัวละครของ Scene
- Wardrobe เป็นของตัวละครที่ไม่ได้อยู่ใน Scene
- ตัวละครมี Wardrobe ใน Story Bible แต่ยังไม่ระบุชุดใน Scene
- Prop ถูกใช้หลาย Scene แต่ไม่มี continuity notes
- Shot ของ Scene เดียวกันแยกเป็นหลายช่วงในลำดับกระดาน
- ลำดับ Scene มีช่องว่างหรือไม่เริ่มจาก 1

## 2. Output contract
- `read_only: true`
- Summary แยกจำนวน error / warning / info
- ทุก Finding มี deterministic ID, code, severity, message, source paths และ action ที่แนะนำ
- API: `GET /api/boards/{project}/continuity`
- UI: ปุ่ม “ตรวจบท” แสดงสรุปและรายการ findings
- ไม่มีปุ่มแก้ไขอัตโนมัติและไม่มีการเขียนข้อมูลกลับ

## 3. Files
- `continuity.py` — pure read-only rule engine
- `app.py` — continuity report endpoint
- `web/index.html`, `web/app.js`, `web/style.css` — report UI
- `tests/test_continuity.py` — rule and no-mutation tests
- `tests/test_http_integration.py` — API read-only/history test
- `.github/workflows/offline-checks.yml` — compile continuity module

## 4. Verification results
- Continuity unit tests: 4/4 passed.
- HTTP read-only API test: PASS; no new history revision created.
- Full local suite: 156/156 passed in 17.637 seconds.
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Cross-platform GitHub Actions run `46145414606`: 6/6 jobs passed; 156/156 tests per job; five JavaScript syntax checks passed per job.
- [ ] Browser visual E2E for the continuity report.

## 5. Limitations
- Findings เป็นคำแนะนำให้ผู้กำกับ/ผู้เขียนตรวจ ไม่ใช่ข้อผิดพลาดเชิงบังคับทั้งหมด
- ยังไม่วิเคราะห์ความต่อเนื่องจากภาพ/เสียง หรือ timeline รายเฟรม
- ยังไม่แก้ไขข้อมูลอัตโนมัติ
