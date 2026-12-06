# Phase 5.1 — Agent Task Contract และ Read-only Permission Boundary

สถานะ: Contract increment implemented and integrated into Phase 5; cross-platform CI #311 PASS; reviewer sign-off remains.

## เป้าหมาย
วางสัญญาข้อมูลกลางให้ Agent ทุกงานระบุบทบาท ประเภทงาน ขอบเขตข้อมูล Revision ต้นทาง และ SHA-256 ของ input อย่างชัดเจน โดย Contract นี้ถูกนำไปใช้กับ Orchestrator และ local reviewers ใน Phase 5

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

## ขอบเขตปัจจุบันและข้อจำกัด
- เอกสารนี้บันทึกเฉพาะ Contract increment 5.1; Orchestrator, persistent task store, deterministic local reviewers, Report Viewer และ Local HTTP API ส่งมอบแล้วตาม [Phase 5 AI Director & Multi-Agent](PHASE5_AI_DIRECTOR_MULTI_AGENT_TH.md)
- Phase 5 ตั้งใจไม่รวม external LLM/provider invocation, autonomous background scheduler, parallel worker execution หรือ multi-host agents
- การทดสอบยืนยัน Contract และ local deterministic reviewers เท่านั้น ไม่ใช่หลักฐานว่า external LLM/Colab GPU agent ทำงานถูกต้อง

## Verification — 6 December 2026
- `tests.test_agent_contract` + `tests.test_agent_orchestrator`: 14/14 ผ่าน
- Full cross-platform Workflow #311: 13/13 jobs PASS; Windows/macOS/Ubuntu × Python 3.11/3.12; 322 tests ต่อ matrix job (321 ผ่าน, 1 platform-specific skip)
- External LLM/Colab GPU validation ยังคงเป็น final gate แยกต่างหาก หลัง Offline, Security, Native Installation และ RC acceptance ผ่าน
