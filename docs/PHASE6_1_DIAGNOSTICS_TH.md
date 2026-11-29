# Phase 6.1 — Runtime Diagnostics & Actionable Server Errors

สถานะ: **Implemented — local HTTP integration tests passed**

## สิ่งที่เพิ่ม

- Dashboard มีลิงก์ `ตรวจสุขภาพระบบ` เปิด Diagnostics ในแท็บใหม่ พร้อม `rel=noopener`
- `GET /api/diagnostics` รายงานสถานะ `healthy/degraded`, Python runtime/implementation, OS platform/architecture, workspace read/write, `projects/` และ `examples/`, FFmpeg readiness และ loopback binding
- ไม่เปิดเผย absolute workspace path, environment variables, credentials, provider secrets หรือ request payloads
- Server request rejection บันทึก method, path (ตัด query string), exception type และ HTTP status โดยไม่บันทึก request body
- Unexpected exception ถูกบันทึกฝั่ง server และส่ง HTTP 500 ด้วยข้อความทั่วไปที่แนะนำให้ตรวจ Diagnostics แทนการส่ง stack trace หรือ internal exception กลับ browser
- คง error status เดิมสำหรับ validation/permission/not-found/conflict errors

## ตรวจสอบ

```bash
.venv/bin/python -m py_compile app.py
.venv/bin/python -m unittest tests.test_http_integration -v
node --check web/app.js
 git diff --check
```

ผลบน local workspace: full regression 268/268 PASS; HTTP diagnostics/UI integration 36/36 PASS; Python compile, JavaScript syntax และ diff whitespace PASS

## Manual check

เปิด `http://127.0.0.1:4197/api/diagnostics` ขณะ server ทำงาน จะได้ JSON diagnostics ของเครื่องนั้น

## ข้อจำกัด

- Diagnostics เป็น read-only snapshot ไม่ใช่ telemetry daemon และไม่ส่งข้อมูลออกจากเครื่อง
- ยังไม่ใช่การรับรอง clean install/upgrade ทุก OS; ต้องทำ platform release matrix แยกต่างหาก
- ยังไม่ครอบคลุม localization ทั้ง UI และ accessibility audit ด้วย screen reader
