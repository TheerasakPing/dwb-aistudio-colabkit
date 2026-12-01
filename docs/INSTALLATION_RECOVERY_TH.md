# คู่มือติดตั้งและกู้คืน — DWB AI Film Studio

## ข้อกำหนด
- Python 3.11 ขึ้นไป (แนะนำ Python 3.11 หรือ 3.12)
- macOS, Windows 11 หรือ Linux ที่รองรับ Python
- FFmpeg/ffprobe จำเป็นเฉพาะ workflow ที่ render/assemble วิดีโอ; ส่วน Board, Story และ Project Library ใช้แบบ offline ได้
- Node.js ใช้เฉพาะผู้พัฒนาเพื่อรัน Browser E2E ไม่จำเป็นสำหรับผู้ใช้แอป
- ไม่ต้อง login หรือเชื่อม cloud เพื่อเปิดและจัดการโปรเจกต์ local

## ติดตั้งบน macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py --open
```

## ติดตั้งบน Windows PowerShell
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py --open
```

## เปิด Workspace เดิม
ใช้ `--workspace` ชี้ไปยังโฟลเดอร์ที่มี `projects/` และ `examples/` เดิม อย่าคัดลอกเฉพาะ source code ไปทับ workspace:
```bash
python app.py --workspace "/path/to/existing-workspace" --open
```
ค่าเริ่มต้นของ local server คือ `127.0.0.1:4197`; ตรวจ runtime ได้ที่
`http://127.0.0.1:4197/api/diagnostics`.

## Backup / Verify / Restore
หยุดการ render/worker ก่อนสำรองข้อมูล แล้วสำรอง project ทั้งโฟลเดอร์:
```bash
python project_backup.py create projects/my-film backups/my-film.zip
python project_backup.py verify backups/my-film.zip
python project_backup.py restore backups/my-film.zip projects/my-film-restored
```
Restore ลงโฟลเดอร์ใหม่ก่อนเสมอ; อย่าใช้ `--overwrite` เว้นแต่ตรวจ backup และอนุมัติการแทนที่แล้ว
## Migration / Rollback
เริ่มด้วย dry-run ซึ่งไม่เขียนไฟล์:
```bash
python project_migration.py plan projects/my-film
```
เมื่อยืนยันผลแล้วจึง apply โดยระบุ backup directory:
```bash
python project_migration.py apply --backup-dir backups projects/my-film
```
หากจำเป็นต้อง rollback ให้ใช้ metadata path ที่คำสั่ง apply สร้างขึ้นจริง:
```bash
python project_migration.py rollback --metadata "<migration-metadata-path>" projects/my-film
```
Rollback จะลบเฉพาะ manifest ที่ migration สร้างขึ้นและเก็บ backup ไว้; อย่าลบ backup เองก่อนตรวจสอบผล

## Troubleshooting
- เปิดไม่ขึ้น: ตรวจ `python --version`, activate virtual environment และรัน `python app.py --help`
- Port 4197 ถูกใช้งาน: ปิด server เก่าหรือเลือก `--port` ใหม่
- FFmpeg ไม่พร้อม: เปิด Diagnostics และตรวจ FFmpeg/ffprobe; อย่าดาวน์โหลด binary จากแหล่งที่ไม่เชื่อถือ
- ข้อมูลไม่ครบ: หยุด app/worker, อย่าเขียนทับ workspace, ใช้ Project Inspector และ restore ไปยัง directory ใหม่
- Colab/GPU ไม่เชื่อมต่อ: ตรวจ Session/Drive/Runtime แยกจาก local app; Phase 3 GPU acceptance ยังเป็น gate แยก
