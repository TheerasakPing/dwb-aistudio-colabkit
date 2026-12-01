# Phase 6.5 — Backup, Migration & Upgrade Safety

สถานะ: **LOCAL LIFECYCLE ACCEPTANCE VERIFIED; cross-platform CI pending**

## สิ่งที่ส่งมอบ/ตรวจรับ
- Versioned backup archive พร้อม SHA-256 manifest และ verify ก่อน restore
- Restore ลง destination ใหม่โดยไม่เขียนทับ project เดิมเป็นค่าเริ่มต้น
- Migration Manifest v1 แบบ backup-first: plan (read-only), apply, verify-backup และ rollback
- Rollback ลบเฉพาะ manifest ที่ migration สร้างขึ้น และเก็บ backup เดิมไว้
- Backup รวม Story, assets, history, Story Assistant proposals/audit trail และ Agent task store ตาม contract
- Renders ไม่ถูกรวมโดย default; ต้องระบุ `--include-renders` เอง

## หลักฐานทดสอบ
- `test_real_examples_backup_restore_preserves_every_archived_file`: PASS
- `test_real_second_verse_manifest_upgrade_and_rollback_are_non_destructive`: PASS
- Backup/Restore และ Migration suite รวม symlink, ZIP Slip, duplicate/case-collision paths, checksum mismatch, overwrite guard, Windows ADS path และ rollback guard
- Full regression: **291/291 PASS** บน Python 3.11 และ 3.12
- Clean Python environments 3.11/3.12 ติดตั้ง requirements ใหม่และรัน regression ผ่าน
## คำสั่งที่ใช้ได้
```bash
python project_backup.py create projects/my-film backups/my-film.zip
python project_backup.py verify backups/my-film.zip
python project_backup.py restore backups/my-film.zip projects/my-film-restored
python project_migration.py plan projects/my-film
python project_migration.py apply --backup-dir backups projects/my-film
```

## ข้อจำกัด
- CI matrix Windows/macOS/Ubuntu จะยืนยันอีกครั้งหลัง push commit สุดท้าย
- ทดสอบ lifecycle กับ bundled real examples และ isolated test copies ไม่ได้สำรองหรือแก้ไขข้อมูลโปรเจกต์ส่วนตัวของผู้ใช้
- Repository ปัจจุบันเป็น Python local-server distribution ไม่มี signed native installer; จึงยังไม่มี OS package upgrade/uninstall rollback flow ให้รับรอง
- ก่อนอัปเดต workspace จริง ให้หยุด server/worker และทำ backup แยกก่อนเสมอ
