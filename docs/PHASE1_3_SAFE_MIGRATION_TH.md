# Phase 1.3 — Safe Manifest Migration
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.12.16
สถานะ: Implemented and cross-platform CI 6/6 passed

## 1. Implementation
เพิ่ม `project_migration.py`:
- `plan_manifest_migration()`: read-only dry-run; ไม่สร้าง UUID หรือเขียนไฟล์
- `apply_manifest_migration()`: บังคับ backup ทั้งโปรเจกต์ก่อนเขียน Manifest
- `verify_migration_backup()`: ตรวจ SHA-256 ของทุกไฟล์ใน backup
- `rollback_manifest_migration()`: ลบเฉพาะ manifest ที่ตรงกับ hash ที่ migration สร้าง
- CLI: plan / apply / verify-backup / rollback

## 2. Safety guarantees
- ต้องผ่าน Project Inspector และไม่มี Pending Transaction
- ปฏิเสธ symlink ทุกจุดใน project tree
- Backup directory ต้องอยู่นอก project root
- Backup copy ถูกตรวจ checksum เทียบกับ source ก่อน migration
- Manifest ถูกเขียนแบบ atomic และตรวจซ้ำด้วย Project Inspector
- Canonical files, History และ Assets เดิมไม่ถูก rewrite
- Backup ที่ถูกแก้ไขหรือ Manifest ที่ถูกแก้ไขจะทำให้ rollback ถูกปฏิเสธ
- Backup และ metadata sidecar จะถูกเก็บไว้หลัง migration/rollback

## 3. Dry-run against real legacy examples
รัน CLI plan กับตัวอย่างจริง โดยไม่ apply:
| Project | History | Assets | Files | Planned writes | Result |
|---|---:|---:|---:|---|---|
| examples/yuna | 1 | 1 | 7 | project.manifest.json only | READY |
| examples/second-verse | 10 | 13 | 29 | project.manifest.json only | READY |

ไม่มี manifest ถูกสร้างใน examples ทั้งสองชุด

## 4. Migration Tests
12 tests:
- Dry-run is read-only and exact write scope
- Timestamp provenance from first history event
- Empty history uses migration timestamp provenance
- Backup + checksum verification + manifest creation
- Canonical file/asset bytes unchanged
- Rollback removes only migration manifest
- Backup directory inside project rejected
- Pending transaction blocks migration
- Any symlink in project tree blocks migration
- Modified backup or manifest prevents rollback
- Repeated migration reports already migrated

## 5. Commands / Results
```bash
../.venv/bin/python project_migration.py plan examples/yuna
../.venv/bin/python project_migration.py plan examples/second-verse
../.venv/bin/python -m unittest discover -s tests -p 'test_project_migration.py' -v
../.venv/bin/python -m compileall -q project_inspector.py project_migration.py tests
../.venv/bin/python -m unittest discover -s tests -v
```

Observed:
- Migration tests: 12 passed
- Full suite: 67 passed in 10.018 seconds; all 67 also passed in every CI job
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- Exit code: 0

## 6. CLI Usage
Dry-run:
```bash
python project_migration.py plan /path/to/project
```
Apply only after reviewing dry-run and selecting a backup folder outside the project:
```bash
python project_migration.py apply /path/to/project --backup-dir /path/to/external/backups
```
Verify or rollback:
```bash
python project_migration.py verify-backup /path/to/backups/<id>.migration.json
python project_migration.py rollback /path/to/project --metadata /path/to/backups/<id>.migration.json
```

## 7. Important limitations
- Migration was applied only to TemporaryDirectory copies in tests.
- Real example projects were dry-run only; no manifest was created in the repository examples.
- Backup copies the entire project including renders and may require substantial free disk space.
- Rollback removes the exact generated manifest; it does not revert unrelated user edits made after migration.
- Baseline CI run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46132818175 (6/6 jobs; 66 tests per job).\n- Follow-up backup metadata path containment adds one test; its CI run is pending.
- Full JSON Schema validator integration remains a follow-up; current inspector validates required v1 contract fields directly.

## 8. Next
- [x] Cross-platform CI and log inspection: run 46132972254
- [x] Asset Registry read-only report implemented locally; see PHASE1_4_ASSET_REGISTRY_TH.md
- [ ] General Backup / Restore format and round-trip workflow
