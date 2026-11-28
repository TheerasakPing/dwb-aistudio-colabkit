# รายงาน Phase 1.6 — Project Manifest JSON Schema Validation
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.9.6, jsonschema 4.25.1
สถานะ: Local + cross-platform CI verified

## 1. เป้าหมาย
เชื่อม JSON Schema v1 ที่เคยเป็น contract draft เข้ากับ Project Inspector จริง
เพื่อให้ manifest validation ใช้ schema เป็น source of truth แทนการตรวจ field แบบ manual ที่ซ้ำซ้อน

## 2. Implementation
- เพิ่ม dependency `jsonschema[format]>=4.18,<5` ใน `requirements.txt`
- CI ติดตั้ง dependencies จาก `requirements.txt` แทน hard-coded Pillow
- Project Inspector ใช้ `Draft202012Validator` และ `FormatChecker`
- โหลด schema จาก `docs/schemas/project-manifest-v1.schema.json` และ cache validator
- ตรวจ schema เองด้วย `Draft202012Validator.check_schema()`
- ตรวจ format ของ UUID และ RFC3339 date-time
- ตรวจ required fields, additionalProperties, storage contract, application id และ migration provenance
- คง issue codes เดิมสำหรับผู้ใช้/CLI เช่น unsupported version, invalid UUID, invalid timestamp
- ปรับ schema ให้ migration object ต้องมี `created_at_source` ตามที่ migration implementation เขียนจริง
- ยังคงตรวจ timestamp ของ history events ด้วย helper แยก ไม่ผูกกับ manifest schema

## 3. Compatibility / Safety
- Legacy project ที่ไม่มี manifest ยังเปิดได้ตามเดิมและแสดง warning ว่า manifest missing
- Inspector ยังคง read-only; ไม่สร้าง manifest, ไม่แก้ canonical files และไม่ recover pending marker
- Migration implementation ยังคงเขียน Manifest v1 ที่ schema ยอมรับ
- ไม่มีการ migrate หรือแก้ไขตัวอย่าง project จริงในรอบนี้

## 4. Tests เพิ่มใหม่
- Inspector: unknown top-level property rejected
- Inspector: missing required field rejected
- Inspector: invalid UUID format rejected
- Inspector: migration provenance missing rejected
- Schema: Draft 2020-12 meta-schema validation
- Schema: migration provenance requirement contract

## 5. Commands and observed results
```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -p 'test_project_inspector.py' -v
.venv/bin/python -m unittest discover -s tests -p 'test_project_manifest_schema.py' -v
.venv/bin/python -m compileall -q app.py asset_registry.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py project_backup.py project_inspector.py project_migration.py relay.py review_cut.py tests
.venv/bin/python -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
git diff --check
```

Observed:
- Project Inspector tests: 15/15 passed
- Manifest schema tests: 6/6 passed
- Full suite: 116/116 passed in 14.685 seconds
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- `git diff --check`: PASS

## 6. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46140039001
- Commit: a63cf679a931aaa3a25efd39a8c65d72babbfe93
- 6/6 jobs succeeded: Ubuntu, macOS and Windows × Python 3.11/3.12
- Every job ran 116 tests successfully; dependency install, compile and five JavaScript syntax checks passed

## 7. Remaining work
- [x] Commit and push to `dev`; preserve `main`
- [x] Verify Windows/macOS/Ubuntu × Python 3.11/3.12 CI
- [ ] Decide whether plan/review/history schemas should be separately versioned in a future phase
- [ ] Add packaged-app resource test to ensure the schema JSON ships with the application
