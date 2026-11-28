# รายงาน Phase 1.5 — Versioned Backup / Safe Restore
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.9.6, Pillow 11.3.0
สถานะ: COMPLETE — service/CLI/API/dashboard ผ่าน local tests และ cross-platform CI (run 46139427940: 6/6 jobs, 110 tests/job; subsequent full branch run 46140408856: 6/6 jobs, 116 tests/job)

## 1. สิ่งที่พัฒนา
เพิ่ม `project_backup.py` เป็น service layer สำหรับสำรองและกู้คืนโปรเจกต์ พร้อม CLI
โดยไม่แก้ canonical data model เดิม

API:
- `create_backup(project_root, destination, include_renders=False)`
- `inspect_backup(backup_path)`
- `restore_backup(backup_path, destination, overwrite=False)`

HTTP API:
- `POST /api/boards/<group>/<slug>/backup` — create backup in the workspace-scoped `backups/` folder
- `GET /api/backups` — list local backup files using exact manifest project identity (metadata only; full verification is a separate action)
- `GET /api/backups/<name>/verify` — verify ZIP structure and SHA-256 checksums
- `GET /api/backups/<name>/download` — stream the ZIP to the browser
- `POST /api/backups/<name>/restore` — restore as a new project; never overwrite an existing project

Dashboard wizard:
- Choose a project and whether to include `renders/`
- Create, verify and download local backups
- Restore as a new project, leaving the source project untouched

CLI:
```bash
# สร้าง backup โดยไม่รวม renders
python project_backup.py create ./my-project ./backups/my-project.zip

# รวม renders และไฟล์เทค/วิดีโอ
python project_backup.py create ./my-project ./backups/my-project-full.zip --include-renders

# ตรวจ ZIP structure และ SHA-256 ทุกไฟล์
python project_backup.py verify ./backups/my-project.zip

# Restore ลงโฟลเดอร์ใหม่
python project_backup.py restore ./backups/my-project.zip ./restored-project

# เขียนทับเฉพาะเมื่อยืนยันชัดเจน; โฟลเดอร์เดิมจะถูกเก็บเป็น .replaced-<id>
python project_backup.py restore ./backups/my-project.zip ./existing-project --overwrite
```

## 2. Backup format v1
ZIP archive ประกอบด้วย:
- `backup-manifest.json` ระบุ format version, เวลา, ชื่อโปรเจกต์, renders policy
- file index ของทุกไฟล์ที่สำรอง พร้อม byte size และ SHA-256
- canonical files: shots, script, review
- history และ assets ทั้งหมด รวม orphaned assets เพื่อไม่ทำข้อมูลตกหล่น
- optional metadata/derived files: project manifest, project archive state, Board และ H3 inputs
- `renders/` รวมเมื่อเลือก `include_renders=True` เท่านั้น
- ไม่รวม lock file, pending transaction marker (หากพบ pending จะ block backup), environment secrets และไฟล์ระดับบนสุดที่ไม่อยู่ใน allow-list

ข้อจำกัด archive: 100,000 entries, 20 GiB expanded size, 16 MiB backup manifest

## 3. Restore safety
- ตรวจ ZIP format version, checksum manifest, file size และ SHA-256 ทุกไฟล์ก่อน promote
- ปฏิเสธ absolute path, `..`, backslash, Windows drive/ADS, reserved names และ path component ที่ไม่ปลอดภัย
- ปฏิเสธ duplicate/case-colliding paths, file/directory prefix collision, symlink และ special file
- ปฏิเสธ unknown top-level paths ที่อยู่นอก project layout allow-list
- Restore ลง staging directory ที่อยู่ sibling กับ destination
- ใช้ atomic rename เพื่อ promote staging
- destination ที่มีอยู่ต้องส่ง `overwrite=True` / CLI `--overwrite` อย่างชัดเจน
- เมื่อ overwrite สำเร็จ โฟลเดอร์เดิมจะถูกเก็บไว้ใน sibling `.replaced-<id>`; ไม่ลบอัตโนมัติ
- หาก verify ล้มเหลว destination เดิมจะไม่ถูกแตะต้อง

## 4. Tests เพิ่มใหม่
เพิ่ม `tests/test_project_backup.py` จำนวน 23 test cases:
- round-trip restore และเปรียบเทียบ canonical/history/assets byte-for-byte
- renders excluded/included policy
- pending transaction และ source symlink rejection
- lock-file symlink และ backup-inside-project rejection
- existing backup collision
- tampered checksum detection
- Zip Slip, absolute path, Windows ADS, ZIP symlink
- duplicate path, case-collision, prefix collision
- unsupported archive version
- explicit overwrite และ preservation of previous destination
- failed verification leaves existing destination untouched
- restore destination symlink rejection

## 5. Commands and observed results
```bash
.venv/bin/python -m unittest discover -s tests -p 'test_project_backup.py' -v
.venv/bin/python -m py_compile project_backup.py
```
Observed:
- Backup/restore service suite: 23/23 passed
- HTTP API + dashboard static smoke suite: 9/9 passed (create/list/verify/download/restore, exact project identity, renders policy, symlink rejection, served wizard markup/script)
- Full local suite: 110/110 passed in 14.730 seconds
- Python compile: PASS; five JavaScript syntax checks: PASS; `git diff --check`: PASS
- CLI smoke test on `examples/yuna`: create/verify/restore all succeeded; restored project inspector valid; `shots.json` byte-identical
- CLI smoke test on `examples/yuna`: create/verify/restore all succeeded; restored Project Inspector valid; `shots.json` byte-identical
- Dashboard UI added: project selector, render toggle, backup listing, verify/download and restore-as-new actions (static syntax + HTTP integration tested; visual browser E2E pending)
- No real user project was backed up or overwritten

## 6. Limitations / follow-up
- Service API, CLI, HTTP endpoints and dashboard wizard are implemented locally.
- UI restore currently creates a new project only; overwrite remains CLI-only and requires `--overwrite`.
- No cloud backup, encryption or secret management is included.
- SHA-256 detects accidental/tampered-content mismatch against the manifest but is not a digital signature; an attacker able to rewrite both archive contents and manifest can create a self-consistent archive.
- Large real-world render archives and multi-GB performance have not been benchmarked.
- Core backup service/CLI commit `4c7e063` passed GitHub Actions run 46137816143: 6/6 OS/Python jobs, 100 tests in every job.
- Project identity metadata, HTTP API and dashboard wizard are covered by cross-platform CI run 46139427940 (6/6 jobs, 110 tests/job); the later full branch run 46140408856 also passed 6/6 jobs (116 tests/job).
- Restore keeps the prior destination after explicit overwrite; cleanup is intentionally a separate user action.
- Crash recovery between renaming the old destination and promoting staging may require manual recovery from the preserved `.replaced-<id>` directory.

## 7. Next tasks
- [x] Run full local suite, compile and JavaScript syntax checks
- [x] Cross-platform CI: run 46139427940 ผ่าน 6/6 jobs; subsequent full branch run 46140408856 ผ่าน 6/6 jobs, 116 tests/job
- [x] Add graphical Backup/Restore wizard; API integration + static dashboard smoke tests passed (visual browser E2E deferred as follow-up).
- [ ] Add progress reporting and cancel-safe behavior for large archives
- [ ] Consider optional backup encryption after key management design
