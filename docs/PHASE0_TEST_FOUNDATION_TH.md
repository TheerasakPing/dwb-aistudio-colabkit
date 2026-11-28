# Phase 0 — Test Foundation และการแก้ปัญหา Timeout

**สถานะ:** เพิ่มโค้ดและ workflow ลง branch `dev` แล้ว; รอผล GitHub Actions บน commit ล่าสุด  
**ขอบเขต:** Offline regression เท่านั้น ไม่เรียก ComfyUI, Google Drive, model download หรือ GPU

## งานที่ดำเนินการ

### 1. AUD-001 — ComfyUI polling ไม่มี deadline
- ปรับ `live_worker.run_graph()` ให้รับ `timeout_seconds` (ค่าเริ่มต้น 3,600 วินาที) และ `poll_interval` (ค่าเริ่มต้น 3 วินาที)
- ใช้ monotonic deadline และตรวจเวลาคงเหลือก่อน/หลัง polling
- เมื่อหมดเวลาให้ยุติด้วย `TimeoutError` พร้อมข้อความชี้ไปยัง `comfy.log`
- ปฏิเสธ timeout และ poll interval ที่ไม่เป็นบวกก่อนส่ง prompt
- ข้อจำกัด: HTTP request แต่ละครั้งยังมี timeout 45 วินาทีตาม `request()`; deadline อาจเกินได้ไม่เกินเวลาของ request ที่กำลังทำงานอยู่

### 2. AUD-002 — FFmpeg/ffprobe subprocess ไม่มี timeout
- ปรับ `review_cut.run()` ให้กำหนด timeout ได้ ค่าเริ่มต้น 600 วินาที
- แปลง `subprocess.TimeoutExpired` เป็นข้อผิดพลาดที่อ่านเข้าใจได้
- ใช้ wrapper เดียวกันทั้ง FFmpeg และ ffprobe จึงครอบคลุมการ probe และ encode/concat
- TemporaryDirectory ยังคงใช้ context manager เพื่อ cleanup เมื่อเกิด exception

### 3. Offline regression tests
เพิ่ม `tests/test_regressions.py` ครอบคลุม:
- การยอมรับพาธโฟลเดอร์ My Drive ที่ซ้อนกัน
- การปฏิเสธ path traversal, reserved Windows name และ path component ว่าง
- การปฏิเสธ ComfyUI timeout ที่ไม่ถูกต้องก่อนส่ง prompt
- การหมดเวลาของ ComfyUI เมื่อ history ไม่ปรากฏ
- การส่ง timeout ไปยัง subprocess และการแปลง TimeoutExpired

รันทดสอบด้วย:
```bash
python -m unittest discover -s tests -v
```

### 4. GitHub Actions
เพิ่ม `.github/workflows/offline-checks.yml`:
- Matrix: Ubuntu, Windows, macOS
- Python 3.11 และ 3.12
- Compile Python modules
- รัน unittest
- ตรวจ syntax ของ JavaScript frontend ด้วย `node --check`
- Trigger เมื่อ push เข้า `main` หรือ `dev`, pull request เข้า `main`, และ manual dispatch

## หลักฐานจาก GitHub

- Repository: https://github.com/TheerasakPing/dwb-aistudio-colabkit
- Branch: `dev` (ไม่แก้ `main`)
- Workflow: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/workflows/offline-checks.yml
- Tests: https://github.com/TheerasakPing/dwb-aistudio-colabkit/blob/dev/tests/test_regressions.py
- Workflow definition: https://github.com/TheerasakPing/dwb-aistudio-colabkit/blob/dev/.github/workflows/offline-checks.yml

## ผลการทดสอบที่ยืนยันแล้ว

GitHub Actions run #1 บน commit `a2d561b4aee3166e01d4b1716dc070cf01adfcf0` จบด้วยสถานะ **success** ครบ 6/6 jobs:
- Ubuntu + Python 3.11
- Ubuntu + Python 3.12
- Windows + Python 3.11
- Windows + Python 3.12
- macOS + Python 3.11
- macOS + Python 3.12

แต่ละ job ผ่าน Python compile, regression tests 6/6 และ JavaScript syntax checks รวมผลทดสอบ 36 test executions ผ่านทั้งหมด

หลักฐาน:
- Workflow run: https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/46127456241
- Commit ที่ทดสอบ: https://github.com/TheerasakPing/dwb-aistudio-colabkit/commit/a2d561b4aee3166e01d4b1716dc070cf01adfcf0

เอกสารฉบับนี้ถูกเพิ่มใน commit ถัดมาโดยไม่มีการเปลี่ยนแปลง source code; workflow สำหรับ commit เอกสารล่าสุดทำงานแยกต่างหาก

งานที่ยังอยู่นอกขอบเขต Phase 0 รอบนี้:
- Local HTTP server integration/security tests
- Project/history recovery tests
- Queue claim/reconcile และ Drive sync race tests
- GPU/Colab integration และการทดสอบ render จริง
- File import fuzzing และ security review เพิ่มเติม
