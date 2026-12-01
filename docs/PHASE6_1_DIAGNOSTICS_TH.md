# Phase 6.1 — Runtime Diagnostics & Actionable Server Errors

สถานะ: **VERIFIED — local runtime + automated regression passed**

## สิ่งที่ส่งมอบ
- Dashboard มีลิงก์ตรวจสุขภาพระบบ เปิด Diagnostics ในแท็บใหม่ด้วย `rel=noopener`
- `GET /api/diagnostics` รายงาน runtime, OS/architecture, workspace read/write, projects/examples, FFmpeg readiness และ loopback binding
- Diagnostics ไม่เปิดเผย absolute workspace path, environment variables, credentials, provider secrets หรือ request payloads
- Server log บันทึก method, path ที่ตัด query string, exception type และ HTTP status โดยไม่บันทึก request body
- Unexpected exception ส่ง HTTP 500 ด้วยข้อความทั่วไป ไม่ส่ง stack trace หรือ internal exception กลับ browser
- คง HTTP status สำหรับ validation, permission, not-found และ conflict errors

## หลักฐานทดสอบ
- Python 3.11.18: full regression **291/291 PASS**
- Python 3.12: full regression **291/291 PASS**
- Browser E2E: **15/15 PASS**; diagnostics route ตอบ HTTP 200
- Performance profile บน macOS ARM64: diagnostics route median 66.2–81.1 ms; cold first-diagnostics 84.8–169.9 ms (7 iterations; ดู raw report)
- `python app.py --help`, Python compile, JavaScript syntax และ `git diff --check` ผ่าน

## ขอบเขตและข้อจำกัด
- Diagnostics เป็น read-only snapshot ไม่ใช่ telemetry daemon และไม่ส่งข้อมูลออกจากเครื่อง
- Performance numbers เป็น local single-user HTTP measurements ไม่ใช่ load test
- การตรวจนี้ไม่ใช่ penetration test หรือ security certification
