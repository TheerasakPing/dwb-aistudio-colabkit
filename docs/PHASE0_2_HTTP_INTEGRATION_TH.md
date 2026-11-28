# รายงาน Phase 0.2 — Local HTTP Integration & Security Tests
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, shell Python 3.9.6
สถานะ: Local + cross-platform CI verified

## 1. วัตถุประสงค์
ทดสอบ HTTP handler และ server factory ของแอปด้วย HTTP จริงบน loopback และ workspace ชั่วคราว
โดยไม่เรียก Google Drive, Colab, GPU หรือบริการภายนอก

## 2. การเปลี่ยนแปลง
- เพิ่ม `app.create_server(workspace, port=4197, drive_config=None)`
- Server factory ใช้ bind address `127.0.0.1` เหมือน entry point จริง
- ปรับ entry point ให้ใช้ factory เดียวกัน เพื่อลดความต่างระหว่าง production และ test setup
- เพิ่ม `tests/test_http_integration.py` จำนวน 14 test cases

## 3. Coverage
| Test | Expected behavior | Result |
|---|---|---|
| Server bind | IPv4 loopback only | PASS |
| GET catalog | Local board catalog responds | PASS |
| Matching Origin | Same-origin POST accepted | PASS |
| Missing Origin | Direct CLI-compatible POST accepted | PASS |
| Foreign Origin | POST denied | PASS |
| Invalid Host | Request denied | PASS |
| localhost alias | Matching localhost Host/Origin accepted | PASS |
| Non-JSON content type | POST denied | PASS |
| Malformed JSON | HTTP 400 | PASS |
| Empty body | HTTP 400 | PASS |
| Body > 32 MiB | Rejected before body read | PASS |
| Symlink project escape | Rejected | PASS |
| Stale revision | HTTP 409 | PASS |
| Project create/read | Created revision can be read back | PASS |

## 4. Commands and observed results
```bash
python3 -m compileall -q app.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py relay.py review_cut.py tests
python3 -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
```

Observed:
- Python compile: PASS
- Unit + HTTP integration: 20 tests, 7.139 seconds, OK
- JavaScript syntax checks: PASS (all five commands exited 0)
- Process exit code: 0

## 5. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46129751758
- Commit tested: d9931d784ea59f081fab31efd6ee2cfd30cffab5
- 6/6 jobs succeeded: macOS/Windows/Ubuntu on Python 3.11 and 3.12
- Every job ran all 20 tests successfully; compile and five JavaScript syntax checks passed

## 6. Security observations / open items
- Host validation is enforced for GET and POST.
- POST requires JSON content type and validates Origin when supplied.
- Missing Origin remains accepted to preserve direct CLI compatibility. This is a known local CSRF hardening gap; do not claim CSRF protection is complete.
- Next security design should distinguish browser requests from CLI callers using an explicit local capability/token or equivalent mechanism without breaking supported CLI workflows.
- Body-size guard rejects values above 32 MiB before reading the request body.
- Symlink project root escape is rejected by safe_project.
- This report is not a penetration test or external security certification.

## 7. Limitations
- Verified locally on macOS ARM64 with shell Python 3.9.6; cross-platform coverage is provided by CI run 46129751758.
- Cross-platform CI verified in run 46129751758 on Windows, Ubuntu and macOS with Python 3.11/3.12.
- No GPU, Colab, live Drive sync or production media render was exercised.
- Tests use temporary directories and controlled HTTP requests; no user project data was modified.

## 8. Next tasks
- [x] Project/history crash recovery tests added; see PHASE0_3_HISTORY_RECOVERY_TH.md
- [x] Queue/Drive sync idempotency and race-condition tests added; see PHASE0_4_QUEUE_RACE_TH.md
- [ ] File import security review and malformed-image tests
- [ ] Offline E2E smoke test
- [x] Run 46129751758: inspect all six job logs; 20 tests passed in each job
