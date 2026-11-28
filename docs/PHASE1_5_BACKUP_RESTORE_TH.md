# รายงาน Phase 1.5 — Versioned Backup / Safe Restore
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.9.6, Pillow 11.3.0
สถานะ: Implementation + local verification passed; cross-platform CI pending

## 1. สิ่งที่พัฒนา
เพิ่ม `project_backup.py` เป็น service layer สำหรับสำรองและกู้คืนโปรเจกต์ พร้อม CLI
โดยไม่แก้ canonical data model เดิม

API:
- `create_backup(project_root, destination, include_renders=False)`
- `inspect_backup(backup_path)`
- `restore_backup(backup_path, destination, overwrite=False)`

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
เพิ่ม `tests/test_project_backup.py` จำนวน 22 test cases:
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
- Backup/restore suite: 22/22 passed
- Full local suite after integration: 100/100 passed in 9.412 seconds
- Python compile: PASS; five JavaScript syntax checks: PASS; `git diff --check`: PASS
- CLI smoke test on `examples/yuna`: create/verify/restore all succeeded; restored project inspector valid; `shots.json` byte-identical
- Basic manual round-trip on `examples/yuna`: backup created, checksum verified, restored project inspector reports valid, shots.json byte comparison equal
- No real user project was backed up or overwritten

## 6. Limitations / follow-up
- Service API and CLI are implemented; graphical Backup/Restore wizard is not implemented yet.
- No cloud backup, encryption or secret management is included.
- Large real-world render archives and multi-GB performance have not been benchmarked.
- Cross-platform CI for this implementation is pending.
- Restore keeps the prior destination after explicit overwrite; cleanup is intentionally a separate user action.
- Crash recovery between renaming the old destination and promoting staging may require manual recovery from the preserved `.replaced-<id>` directory.

## 7. Next tasks
- [x] Run full local suite, compile and JavaScript syntax checks
- [ ] Verify six CI jobs on Windows/macOS/Ubuntu and Python 3.11/3.12
- [ ] Add graphical Backup/Restore wizard to the product UI
- [ ] Add progress reporting and cancel-safe behavior for large archives
- [ ] Consider optional backup encryption after key management design
