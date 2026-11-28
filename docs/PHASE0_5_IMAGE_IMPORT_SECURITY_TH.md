# รายงาน Phase 0.5 — Image Import Security Hardening
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.9.6, Pillow 11.3.0
สถานะ: Local + cross-platform CI verified

## 1. ผลการตรวจ source
ตรวจเส้นทางนำเข้าภาพจาก CLI และ HTTP API ซึ่งเรียก `dwb.import_image()` เป็นแกนกลาง
พบว่ามี pixel limit, format allow-list, EXIF transpose, metadata stripping, SHA-256 asset naming
และ symlink checks อยู่แล้ว แต่ยังไม่มี byte limit ภายใน import function โดยตรง
ทำให้การเรียกจาก CLI หรือ caller อื่นไม่ถูกจำกัดด้วย HTTP request body limit

## 2. การเปลี่ยนแปลง
- เพิ่ม `MAX_IMAGE_BYTES = 32 * 1024 * 1024` (32 MiB)
- อ่าน source Path/stream แบบ bounded read และปฏิเสธก่อน decode หากเกินกำหนด
- ยังคงอนุญาต PNG, JPEG และ WebP เท่านั้น
- ปฏิเสธภาพเคลื่อนไหว แม้เป็น WebP ที่ Pillow รองรับ
- แปลงภาพเป็น PNG และล้าง metadata ก่อนจัดเก็บ
- ยังคง pixel ceiling 80 ล้านพิกเซล และแปลง Pillow decompression-bomb warnings เป็น errors
- แปลงไฟล์เสียหาย/ไม่ใช่ภาพเป็น actionable ValueError
- คงการตรวจ assets symlink และ content-addressed target symlink

## 3. Tests เพิ่มใหม่ (12 cases)
| Test | Expected behavior | Result |
|---|---|---|
| PNG/JPEG/WebP | รับภาพนิ่งและ normalize เป็น PNG | PASS |
| Content addressing | hash ตรงกับ bytes และ deduplicate | PASS |
| EXIF privacy | ไม่เก็บ EXIF metadata ต่อ | PASS |
| Animated WebP | ปฏิเสธภาพเคลื่อนไหว | PASS |
| Malformed bytes | ปฏิเสธข้อมูลที่ไม่ใช่ภาพ | PASS |
| GIF | ปฏิเสธ format ที่ไม่อยู่ใน allow-list | PASS |
| Spoofed extension | ไม่เชื่อ extension อย่างเดียว | PASS |
| Stream >32 MiB | ปฏิเสธก่อน decode | PASS |
| Path >32 MiB | ปฏิเสธก่อน decode | PASS |
| >80 MP | ปฏิเสธภาพขนาดเกินกำหนด | PASS |
| Assets symlink | ปฏิเสธ directory escape | PASS |
| Target symlink | ไม่เขียนทับไฟล์ปลายทางภายนอก | PASS |

## 4. Commands and observed results
```bash
.venv/bin/python -m unittest discover -s tests -p 'test_image_import_security.py' -v
.venv/bin/python -m compileall -q app.py asset_registry.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py project_inspector.py project_migration.py relay.py review_cut.py tests
.venv/bin/python -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
git diff --check
```

Observed:
- Image import security: 12/12 passed
- Full suite: 78/78 passed in 8.854 seconds
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- `git diff --check`: PASS
- Process exit code: 0

## 5. Environment
- Shell Python: 3.9.6 (macOS Command Line Tools)
- Pillow: 11.3.0, installed in repository-local ignored `.venv`
- No global Python packages were installed or modified
- Virtual environment is ignored by Git and stored on the Data drive workspace

## 6. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46137053247
- Commit: 96f10ec093a61c9d2780412acbecac46e9d47fe9
- 6/6 jobs succeeded: Windows, macOS and Ubuntu × Python 3.11 and 3.12
- Every job ran 78 tests successfully; Python compile and all five JavaScript syntax checks passed

## 7. Limitations
- Cross-platform CI verified for commit 96f10ec; subsequent commits require their own CI run.
- No fuzzing campaign or malicious corpus test has been performed.
- No actual multi-gigabyte source was read; over-limit tests use sparse files / bounded in-memory fixtures.
- No live user project was modified.
- This is focused input hardening, not a complete image decoder security certification.

## 8. Next tasks
- [ ] Commit and push this change on dev; preserve main
- [x] Inspect six CI jobs for this exact commit; all six passed
- [ ] Review import route and browser upload UX for size/error feedback
- [x] Phase 1.5 backup/restore service started; see PHASE1_5_BACKUP_RESTORE_TH.md
