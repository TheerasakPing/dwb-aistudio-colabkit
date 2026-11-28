# Phase 1.2 — Read-only Project Inspector
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.12.16, Pillow 12.3.0
สถานะ: Implemented and verified; cross-platform CI 6/6 passed

## 1. Implementation
เพิ่ม `project_inspector.py` เป็นเครื่องมือตรวจสอบโปรเจกต์แบบ read-only:
- ตรวจ canonical files: shots.json, SCRIPT.md, review.json
- ตรวจ History sequence และ event snapshot
- ตรวจ Pending Transaction โดยไม่เรียก recover และไม่ลบ marker
- ตรวจ Asset references, missing/orphaned files และ SHA-256
- ตรวจ symlink ของ project root, assets, history files, manifest และ archive state
- ตรวจ Project Manifest v1 fields และ storage contract
- แยก derived files ที่หายออกจาก canonical errors
- แสดง `ok` และ `safe_for_migration` แยกกัน
- ไม่มีการเขียนไฟล์หรือแก้ไขโปรเจกต์

## 2. CLI
```bash
python project_inspector.py <project-path> --pretty
```
Exit code 0 เมื่อ canonical integrity ผ่าน; legacy manifest ที่ยังไม่มีจะแสดง warning และยังเปิดโปรเจกต์ได้

## 3. ผลตรวจ Legacy Examples จริง
| Project | History | Assets | Missing | Orphan | Hash mismatch | Result |
|---|---:|---:|---:|---:|---:|---|
| examples/second-verse | 10 | 13 | 0 | 0 | 0 | PASS |
| examples/yuna | 1 | 1 | 0 | 0 | 0 | PASS |

- ทั้งสองโปรเจกต์ไม่มี `project.manifest.json` และถูกระบุเป็น legacy warning
- `examples/yuna` ไม่มี `h3_inputs.json`; Inspector ระบุเป็น optional derived file ไม่ใช่ canonical failure
- ไม่มีการสร้าง manifest หรือเปลี่ยนไฟล์ตัวอย่างระหว่างตรวจ

## 4. Inspector Tests
8 tests:
- Inspect legacy examples read-only
- Accept valid Manifest v1
- Reject timezone-less timestamp
- Detect asset hash mismatch
- Report orphan asset without deleting
- Detect history sequence gap and filename mismatch
- Report pending marker without recovery/removal
- Reject project root symlink

Manifest schema contract tests เพิ่มอีก 3 รายการ

## 5. Commands / Results
```bash
../.venv/bin/python -m unittest discover -s tests -p 'test_project_inspector.py' -v
../.venv/bin/python -m unittest discover -s tests -p 'test_project_manifest_schema.py' -v
../.venv/bin/python -m compileall -q app.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py relay.py review_cut.py project_inspector.py tests
../.venv/bin/python -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
```

Observed:
- Inspector tests: 11 passed
- Manifest schema contract tests: 3 passed
- Full suite: 54 passed in 8.590 seconds
- Python compile: PASS
- JavaScript syntax checks: PASS
- Exit code: 0

## 6. Limitations
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46132107950
- Commit: 9eeff216473f565cc1cd948568b5b0a1f8169b1b
- 6/6 jobs passed; every job ran all 54 tests successfully on Windows/macOS/Ubuntu and Python 3.11/3.12.
- This is not a migration tool; it does not create or modify manifests.
- It does not repair missing assets, history gaps or corrupt files.
- Pending marker is reported; recovery remains a separate explicit action.
- Manifest validation currently enforces v1 contract fields in Python; full JSON Schema validator integration is a follow-up.

## 7. Next
- [x] Review inspector report format and legacy edge cases against second-verse and yuna
- [x] Add schema contract tests for required fields and legacy storage paths; full JSON Schema validator remains a follow-up
- [ ] Implement migration dry-run and backup
- [ ] Implement manifest creation only after dry-run review
