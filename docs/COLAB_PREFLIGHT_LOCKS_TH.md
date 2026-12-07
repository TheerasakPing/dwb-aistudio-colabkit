# Colab Dependency Preflight Locks (Thai)

วันที่สร้าง: 7 ธันวาคม 2026  
สถานะ: **PRE-FLIGHT ONLY — ยังไม่ใช่ Runtime Lock และห้ามใช้แทน dependency install ใน Colab**

## ขอบเขต

สร้าง dependency resolution แยกตาม recipe จาก upstream repositories ที่ checkout ด้วย immutable commit SHA ใน `docs/COLAB_RUNTIME_DEPENDENCY_AUDIT_TH.md` โดยใช้ `uv pip compile` สำหรับเป้าหมาย **CPython 3.11 / Linux x86_64 / manylinux_2_28** และสร้าง SHA-256 hashes สำหรับ distribution artifacts:

- `h3-non-gpu.txt` — ComfyUI H3 + VideoHelperSuite
- `relay-non-gpu.txt` — ComfyUI RelayVSR + VideoHelperSuite
- `t4-non-gpu.txt` — ComfyUI H3 + VideoHelperSuite + KJNodes

ไฟล์เหล่านี้เป็น resolver snapshot ของ PyPI ณ วันที่สร้าง ไม่ได้ยืนยันว่า Colab ปัจจุบันใช้ Python 3.11 หรือ ABI/platform tag ตรงกับ target นี้

## สิ่งที่ตัดออกโดยเจตนา

ไม่ได้ resolve หรือ pin แพ็กเกจ GPU/runtime ต่อไปนี้ เพราะต้องยึดเวอร์ชันที่ Colab จัดเตรียมให้จริง และต้องทราบ GPU runtime baseline ก่อน:

`torch`, `torchvision`, `torchaudio`, `triton`, `torchsde`, `kornia`, `spandrel`, `comfy-angle`, `comfy-kitchen`, `comfy-aimdo`

ดังนั้น lock ชุดนี้ **ไม่ใช่ dependency graph ที่สมบูรณ์ของ ComfyUI** และยังไม่สามารถนำไปใช้ติดตั้ง production ได้ นอกจากนี้ `ffmpeg`/`ffprobe` เป็น system binaries ไม่ได้อยู่ใน Python lock นี้

## Validation ที่ทำได้

- H3: resolve 73 distributions, มี 2,065 SHA-256 artifact hashes
- Relay: resolve 74 distributions, มี 2,067 SHA-256 artifact hashes
- T4: resolve 87 distributions, มี 2,424 SHA-256 artifact hashes
- `uv pip install --dry-run --require-hashes` ผ่านครบทั้งสามไฟล์บน local Python 3.11 environment โดยไม่ได้ติดตั้งหรือเปลี่ยนแพ็กเกจ
- ไม่ได้ใช้ local macOS environment เพื่ออ้างว่าเป็น Colab runtime และไม่ได้เปิด Colab, ดาวน์โหลด model หรือเรียก GPU

## สิ่งที่ยังเปิดอยู่

1. ตรวจ Python/CUDA/PyTorch baseline จริงจาก Colab runtime ที่เลือกใช้ ก่อน freeze target
2. เพิ่ม GPU/runtime dependencies และ ComfyUI-specific pinned packages ที่ตัดออก โดยไม่ให้ pip เปลี่ยน Colab Torch build
3. สร้าง final recipe lock แยก H3 / T4 / RelayVSR พร้อม hashes ครบทั้ง graph และกำหนดวิธีติดตั้งใน worker แบบ `--require-hashes`
4. รัน `pip-audit` กับ lock ที่สมบูรณ์ใน Python 3.11 target environment; audit ที่ล้มเหลวจากการใช้ Python 3.9 ไม่ถือเป็นผล audit
5. ตรวจ compatibility ใน CPU-only preflight ก่อนผูก lock เข้า worker

## ข้อห้าม

ห้าม worker ใช้ไฟล์ `preflight-cp311-linux-x86_64` เป็น lock สำหรับ production จนกว่าจะผ่านรายการข้างต้นและมี review/sign-off; ห้ามเริ่ม GPU render เพื่อแก้ปัญหา dependency ก่อนปิด Offline, Security, Native Installation และ Release Candidate gates

## Vulnerability audit — 7 ธันวาคม 2026

ใช้ `pip-audit 2.9.0` ผ่าน Python 3.11 และตรวจ lock แยกตาม recipe:

- H3 non-GPU lock: **No known vulnerabilities found**
- Relay non-GPU lock: **No known vulnerabilities found**
- T4 non-GPU lock: **No known vulnerabilities found**

ผลนี้ครอบคลุมเฉพาะ distributions ที่อยู่ใน preflight lock เท่านั้น ไม่ครอบคลุม GPU/runtime packages, ComfyUI-specific packages ที่ตัดออก, system FFmpeg/FFprobe หรือ Colab environment จริง จึงห้ามใช้สรุปว่า runtime ทั้งหมดปลอดช่องโหว่แล้ว
