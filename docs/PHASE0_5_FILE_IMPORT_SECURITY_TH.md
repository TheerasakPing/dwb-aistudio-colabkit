# รายงาน Phase 0.5 — File Import Security
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.12.16, Pillow 12.3.0
สถานะ: Local + cross-platform CI verified

## 1. Findings and code changes
- ตรวจสอบ `dwb.import_image()` และเส้นทางการจัดเก็บ Asset
- ป้องกันโฟลเดอร์ `assets` ที่เป็น symlink หรือ resolve ออกนอก project root
- ป้องกันไฟล์ปลายทาง Asset ที่เป็น symlink
- เพิ่มขนาดภาพสูงสุด 80,000,000 pixels ก่อน pixel conversion เพื่อลดความเสี่ยง memory exhaustion
- ยังคงรับ PNG, JPEG และ WebP แล้ว normalize เป็น PNG
- คงการล้าง metadata และ SHA-256 content-addressed naming

## 2. Tests เพิ่มใหม่
| Test | Expected behavior | Result |
|---|---|---|
| PNG metadata stripping | Comment metadata ไม่ติดไปยัง PNG ที่บันทึก | PASS |
| Content-addressed asset | Filename SHA-256 ตรงกับ content | PASS |
| JPEG / WebP normalization | แปลงเป็น PNG | PASS |
| Unsupported GIF | ปฏิเสธด้วย ValueError | PASS |
| Malformed image | ปฏิเสธไฟล์ที่ไม่ใช่ภาพ | PASS |
| Assets symlink escape | ปฏิเสธก่อนเขียนออกนอก workspace | PASS |
| Asset target symlink | ปฏิเสธ symlink ที่ปลายทาง | PASS |
| Oversized image | ปฏิเสธภาพเกิน 80 ล้านพิกเซลก่อน convert | PASS |

## 3. Commands and observed results
```bash
../.venv/bin/python -m unittest discover -s tests -p 'test_image_import_security.py' -v
../.venv/bin/python -m compileall -q app.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py relay.py review_cut.py tests
../.venv/bin/python -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
```

Observed:
- Image-specific tests: 7 passed
- Full test suite: 38 passed in 7.366 seconds
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- Process exit code: 0

## 4. Environment
- Virtual environment: `/Volumes/Data/workspace/DWB/ai-film-studio/.venv`
- Python: 3.12.16
- Pillow: 12.3.0
- Installed only inside the project workspace on Data drive; system Python unchanged.

## 5. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46130687884
- Commit tested: 4691516348acd96b753e20451029220bcae3b268
- 6/6 jobs succeeded on Windows/macOS/Ubuntu and Python 3.11/3.12
- Every job ran all 38 tests successfully; compile and JavaScript syntax checks passed

## 6. Limitations / review notes
- Cross-platform CI verified for this exact change in run 46130687884.
- Pixel limit is an application-level safeguard, not a full image decoder sandbox.
- Symlink checks reduce path escape risk; filesystem race hardening remains subject to local OS semantics.
- Tests use temporary directories; no user project media was modified.
- No cloud upload, GPU or Colab workflow was exercised.

## 7. Next tasks
- [x] Offline E2E smoke test added; see PHASE0_6_OFFLINE_E2E_TH.md
- [ ] Review local CSRF/missing-Origin policy while preserving CLI compatibility
- [x] Run 46130687884: inspect all six job logs; 38 tests passed in each job
