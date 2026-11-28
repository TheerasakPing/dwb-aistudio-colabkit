# รายงาน Phase 0.6 — Offline End-to-End Smoke Test
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.12.16, Pillow 12.3.0
สถานะ: E2E local + cross-platform CI verified; later Origin-marker change is pending CI

## 1. Workflow ที่ทดสอบ
ใช้ HTTP server factory จริงและ workspace ชั่วคราว ทำ workflow ต่อเนื่อง:
1. เปิดหน้าเว็บจาก local server
2. สร้าง Project และ Script revision แรก
3. อ่าน Project กลับผ่าน API
4. แก้ Script และสร้าง revision ใหม่
5. อัปโหลด First Frame และสร้าง Shot S01
6. ตรวจไฟล์ Asset และ `h3_inputs.json`
7. รับรองแผนและตรวจ Revision history
8. อ่าน Current Project กลับและยืนยันสถานะ approved
9. เก็บโปรเจกต์เข้าคลังและตรวจ catalog state

## 2. Test result
- Test file: `tests/test_offline_e2e.py`
- Test case: 1 full lifecycle test
- Result: PASS
- GPU/Colab/Google Drive: ไม่ถูกเรียก
- Project data: TemporaryDirectory เท่านั้น

## 3. Commands
```bash
../.venv/bin/python -m unittest discover -s tests -p 'test_offline_e2e.py' -v
../.venv/bin/python -m unittest discover -s tests -v
```

Observed:
- E2E smoke test: 1 passed
- Full test suite after E2E addition: 39 passed in 7.767 seconds; compile and five JavaScript syntax checks passed
- No external provider or GPU side effects

## 4. Cross-platform CI evidence
- GitHub Actions run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46130913961
- Commit tested: 090687c56c65ed88d2771dc4ff86b8240e280121
- 6/6 jobs succeeded on Windows/macOS/Ubuntu and Python 3.11/3.12
- Every job ran all 39 tests successfully; compile and JavaScript syntax checks passed
- A subsequent Origin-marker hardening change adds one HTTP test; its CI run is pending

## 5. Limitations
- This is an API/local-server lifecycle smoke test, not a browser automation test.
- It does not certify actual ComfyUI, Google Colab, Drive sync, model download or media rendering.
- Cross-platform CI for this E2E addition is pending.

## 6. Next
- [x] Missing-Origin policy hardened: same-origin browser POST or marked direct CLI request.
- [ ] Close Phase 0 after cross-platform CI for the complete offline suite.
- [ ] Start Phase 1 Product Foundation only after Phase 0 exit criteria are satisfied.
