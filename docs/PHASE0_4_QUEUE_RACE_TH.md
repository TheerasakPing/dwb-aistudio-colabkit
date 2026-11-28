# รายงาน Phase 0.4 — Queue / Drive Idempotency & Race Tests
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, shell Python 3.9.6
สถานะ: Local + cross-platform CI verified

## 1. ขอบเขต
ทดสอบ queue state transitions และ Drive reconciliation โดยใช้ local temporary folders
และ controlled Drive fixture ที่มี contract เดียวกับ ProjectDrive ที่จำเป็นต่อกรณีทดสอบ
ไม่มีการเชื่อมต่อ Google Drive จริง, Colab, GPU หรือ network service

## 2. Tests เพิ่มใหม่
| Test | Expected behavior | Result |
|---|---|---|
| Duplicate request ID | ไม่สร้าง job ซ้ำ | PASS |
| Concurrent duplicate requests | Production RLock + project lock serialize requests | PASS |
| Reconcile publish | request.json ถูก publish เพียงครั้งเดียว | PASS |
| Stable request identity | request/session/shot IDs ไม่เปลี่ยนเมื่อ reconcile ซ้ำ | PASS |
| Stale worker heartbeat | ปฏิเสธ enqueue เมื่อ heartbeat เก่ากว่า 180 วินาที | PASS |
| Cancel queued job | ยกเลิก queued ได้ แต่ running ยกเลิกผ่านเส้นทางนี้ไม่ได้ | PASS |

## 3. Commands and observed results
```bash
python3 -m unittest discover -s tests -p 'test_live_queue_recovery.py' -v
python3 -m compileall -q app.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py relay.py review_cut.py tests
python3 -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
```

Observed:
- Queue-specific tests: 6 passed
- Full test suite: 31 passed in 7.209 seconds
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- Process exit code: 0

## 4. Safety / limitations
- All files are inside TemporaryDirectory fixtures.
- Drive behavior uses a controlled local fixture, not a real Google Drive mount.
- Tests exercise production queue functions and production lock primitives.
- No actual Colab notebook, remote worker, GPU render or real Drive race was executed.
- These are deterministic regression tests, not proof of all distributed filesystem failure modes.

## 5. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46130394916
- Commit tested: 3de72e91c4d208efcc4fe93335a862a879d84afa
- 6/6 jobs succeeded on Windows/macOS/Ubuntu and Python 3.11/3.12
- Every job ran all 31 tests successfully; compile and JavaScript syntax checks passed

## 6. Next tasks
- [x] File import security review and malformed-image tests added; see PHASE0_5_FILE_IMPORT_SECURITY_TH.md
- [ ] Offline E2E smoke test
- [x] Run 46130394916: inspect all six job logs; 31 tests passed in each job
- [ ] Review missing-Origin local CSRF hardening without breaking CLI compatibility
