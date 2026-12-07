# Installation & Recovery Guide

เอกสารนี้อธิบายการเปิด DWB AI Film Studio แบบ Local-first บน macOS, Linux และ Windows

## Requirements

- Python **3.10 หรือใหม่กว่า** (แนะนำ Python 3.11/3.12)
- macOS: ใช้ `Open-Board.command` หรือ `Open-Board.sh`
- Linux: ใช้ `Open-Board.sh`
- Windows 10/11: ใช้ `Open-Board.cmd`
- Internet ใช้ตอนติดตั้ง Python dependencies และเมื่อผู้ใช้เลือกใช้บริการภายนอก เช่น AI Provider, Google Drive หรือ Colab
- Local UI/API ทำงานเป็น local server และ bind เฉพาะ `127.0.0.1`; ไม่มีการอัปโหลดโปรเจกต์โดยอัตโนมัติ

## First launch

1. ติดตั้ง Python 3.10+ ให้เรียกได้จาก Terminal/Command Prompt
2. เปิด launcher ของระบบปฏิบัติการ
3. Launcher สร้าง virtual environment ใน `.venv/` และติดตั้ง `requirements.txt` หาก dependencies ยังไม่ครบ
4. แอปเปิด local web UI และผูก server กับ loopback เท่านั้น
5. ใช้ project ที่มีอยู่ใน Workspace ได้ทันทีโดยไม่ต้องสมัครบัญชีสำหรับการทำงาน local; ข้อมูลจะไม่ถูกอัปโหลดอัตโนมัติ แต่การใช้ AI Provider, Google Drive หรือ Colab จะส่งเฉพาะข้อมูลที่จำเป็นตามการกระทำที่ผู้ใช้เลือก

สามารถกำหนด interpreter เองบน macOS/Linux ได้ เช่น:

```bash
DWB_PYTHON=/opt/homebrew/bin/python3 ./Open-Board.sh
```

## Existing virtual environment from an older Python

Launcher ตรวจเวอร์ชันของทั้ง system Python และ interpreter ภายใน `.venv` ก่อนเปิดแอป

- หาก `.venv` เดิมใช้ Python ต่ำกว่า 3.10 จะถูกย้ายเก็บเป็น `.venv-legacy/` หรือชื่อ suffix ที่ยังไม่ซ้ำ
- Launcher จะสร้าง `.venv/` ใหม่ด้วย Python ที่เลือกไว้ และติดตั้ง dependencies ตาม requirements
- โฟลเดอร์เดิมไม่ถูกลบโดย launcher; สามารถลบ `.venv-legacy*` เองได้หลังยืนยันว่าไม่ต้องใช้แล้ว

## Data safety

- Project data อยู่ใน Workspace เช่น `projects/`; backup อยู่ใน `backups/`; render output อยู่ใน `renders/`
- Runtime agent state ใน `.agents/` เป็น local data และไม่ควร commit
- Launcher ไม่ลบหรือ migrate project, history, assets, backups หรือ renders
- ก่อน upgrade หรือย้ายเครื่อง ให้สร้าง backup และ verify ก่อนเสมอ
- Restore ปกติจะสร้าง project ใหม่ ไม่เขียนทับต้นฉบับ

ตัวอย่างคำสั่ง Backup / Verify / Restore:

```bash
python project_backup.py create projects/my-film backups/my-film.zip
python project_backup.py verify backups/my-film.zip
python project_backup.py restore backups/my-film.zip projects/my-film-restored
```

## Troubleshooting

- ตรวจ system interpreter: `python3 --version` หรือ `py -3 --version`
- ตรวจ virtual environment: `.venv/bin/python --version` (Windows: `.venv\\Scripts\\python.exe --version`)
- ติดตั้ง dependencies ซ้ำ: `.venv/bin/python -m pip install -r requirements.txt`
- ถ้า Python เก่ากว่า 3.10 ให้ติดตั้งเวอร์ชันใหม่และเปิด launcher อีกครั้ง
- หากมี `.venv-legacy` อยู่แล้ว Launcher จะเลือกชื่อสำรองใหม่โดยไม่เขียนทับโฟลเดอร์เดิม

## Distribution boundary

Repository นี้แจกจ่ายเป็น Python local-server source workflow พร้อม launcher scripts; ยังไม่มี signed native installer หรือ macOS notarization package. การสร้าง GitHub Release/tag ต้องผ่าน final review และได้รับอนุมัติจากผู้ใช้ก่อน

## In-place upgrade preservation acceptance

The launchers do not migrate, recreate, or remove project/session data, SQLite state, `.nexo/`, backups, or render output. An offline launcher regression test now seeds an existing project session, database file, and `.nexo` workspace marker, starts the launcher with an existing compatible virtual environment, and verifies all three files remain byte-for-byte unchanged. This validates the launcher's non-destructive behavior; it does not replace a signed installer upgrade/rollback test on each target OS.
