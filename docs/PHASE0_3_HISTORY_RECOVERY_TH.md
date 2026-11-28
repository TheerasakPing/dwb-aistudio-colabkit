# รายงาน Phase 0.3 — Project / History Crash Recovery
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, shell Python 3.9.6
สถานะ: Local tests passed; cross-platform CI pending for this phase

## 1. ขอบเขตการตรวจสอบ
ตรวจ `history.py` transaction protocol:
- `.pending.json` เป็น recovery marker ก่อนเขียน projection files
- `finish()` สร้าง projection files, history event และลบ marker
- `current()` เรียก recovery ก่อนอ่านข้อมูลปัจจุบัน
- `commit()` ไม่สร้าง event ใหม่เมื่อ plan/script/review เหมือน revision ล่าสุด

## 2. Tests เพิ่มใหม่
| Test | Expected behavior | Result |
|---|---|---|
| Pending transaction recovery | สร้าง history event และ projection files ครบ | PASS |
| Partial stale projections | เขียนไฟล์ฉายสถานะจาก pending event ทับข้อมูลค้าง | PASS |
| Idempotent recovery | เรียก recover ซ้ำไม่สร้าง event ซ้ำ | PASS |
| Current auto recovery | current() recover ก่อนอ่าน project | PASS |
| Duplicate commit | ข้อมูล revision เดิมไม่เพิ่ม event ใหม่ | PASS |

## 3. Test command / evidence
```bash
python3 -m unittest discover -s tests -v
```
Observed:
- 25 tests passed
- Runtime: 7.420 seconds
- Process exit code: 0
- Test suite includes 5 history recovery, 14 HTTP integration and 6 existing regression tests

## 4. Data safety notes
- Tests ใช้ TemporaryDirectory เท่านั้น
- ไม่อ่านหรือเขียน Project จริงของผู้ใช้
- Recovery marker เป็น JSON event และใช้ helper จริงของระบบ
- ไม่มีการเรียก GPU, Colab หรือ Google Drive
- ยังไม่ได้ทดสอบไฟดับ/kill process จริงบน project ที่ใช้งานจริง; ใช้ deterministic crash-state fixture

## 5. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46129955999
- Commit tested: 728461659408cf64b490002a5902e8f1e151908c
- 6/6 jobs succeeded: macOS/Windows/Ubuntu on Python 3.11 and 3.12
- Every job ran all 25 tests successfully; compile and five JavaScript syntax checks passed

## 6. Next tasks
- [ ] Queue / Drive synchronization idempotency and race tests
- [ ] File import security and malformed-image tests
- [ ] Offline E2E smoke test
- [ ] Cross-platform CI for this phase and inspect all job logs
