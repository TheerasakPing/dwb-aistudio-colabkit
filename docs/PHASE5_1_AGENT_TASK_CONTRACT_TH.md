# Phase 5.1 — Agent Task Contract และ Read-only Permission Boundary

สถานะ: Implemented locally; awaiting cross-platform CI and reviewer acceptance.

## เป้าหมาย
วางสัญญาข้อมูลกลางก่อนเพิ่ม Orchestrator หรือเชื่อมโมเดลจริง Agent ต้องได้รับงานที่ระบุบทบาท ประเภทงาน ขอบเขตข้อมูล Revision ต้นทาง และ SHA-256 ของ input อย่างชัดเจน

## บทบาทและสิทธิ์ใน Increment นี้

| Role | Task | Capabilities |
|---|---|---|
| `continuity_reviewer` | `continuity_review` | `story.read`, `assets.read`, `report.write` |
| `media_qc` | `media_qc` | `media.read`, `manifest.read`, `report.write` |

Capabilities เป็น allow-list แบบตายตัว ไม่มี `story.write`, `render.execute`, `file.delete`, `provider.invoke` หรือ external publish ใน Increment นี้ การสร้าง Task ไม่ได้รัน Agent หรือเรียก provider ใด ๆ

## Task Contract (`dwb.agent-task.v1`)
- task ID, role, task type, project ID และ base revision SHA-256
- scope เป็นรายการ reference ที่ไม่ซ้ำและจำกัดขนาด
- capabilities ต้องตรงกับ role registry ทุกประการ ป้องกัน privilege escalation
- inputs เป็น JSON จำกัด 4 MiB และผูกด้วย SHA-256 จาก canonical JSON
- status ที่ยอมรับ: pending/completed/failed/cancelled

## Report Contract (`dwb.agent-report.v1`)
- ผูก task ID และ input SHA-256 กลับไปยัง Task ต้นทาง
- Findings จำกัด 500 รายการ; severity info/warning/error
- ทุก Finding ต้องมี evidence reference อยู่ใน scope ของ Task
- ปฏิเสธ field ที่สั่ง action/tool/command/patch/write/render
- ผลตรวจระบุ `requires_human_review=true` และ `project_mutated=false`
- เก็บ report hash สำหรับตรวจสอบย้อนหลัง

## ขอบเขตที่ยังไม่อ้างว่าทำเสร็จ
- ยังไม่มี Orchestrator, scheduler, worker execution หรือ model/provider invocation
- ยังไม่มี UI สำหรับมอบหมาย/ตรวจรับ Agent report
- ยังไม่มี persistent task store หรือ cross-agent dependency graph
- ยังไม่ใช่หลักฐานว่า Agent จริงทำงานถูกต้อง; tests ตรวจ contract และ security boundary เท่านั้น

## Verification
- `python -m unittest tests.test_agent_contract -v`: 7/7 ผ่าน
- ต้องรัน full regression, compile, JavaScript syntax, diff check และ cross-platform CI ก่อนรับรอง
