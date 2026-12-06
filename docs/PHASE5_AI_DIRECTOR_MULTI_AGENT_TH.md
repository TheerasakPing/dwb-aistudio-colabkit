# Phase 5 — AI Director & Multi-Agent

สถานะ: **Implementation complete — offline/local acceptance**

## เป้าหมายและขอบเขต

Phase 5 เพิ่มระบบ Agent แบบ local-first สำหรับตรวจคุณภาพงานภาพยนตร์ โดยทุกงานผูกกับ Project Revision และ Input SHA-256 อย่างชัดเจน Agent ในรุ่นนี้เป็น deterministic local reviewers ที่ใช้กฎตรวจสอบของโปรเจกต์ ไม่อ้างว่าเป็น LLM ที่กำลังทำงานเบื้องหลัง และไม่เรียก Provider ภายนอก

## ส่วนประกอบที่ส่งมอบ

1. **Agent Task Contract v1** (`agent_contract.py`)
   - Role/task allow-list: `continuity_reviewer`, `media_qc`
   - Hash-pinned project revision และ canonical input JSON
   - จำกัด capability แบบ read-only และ evidence ต้องอยู่ใน scope
   - Report schema ปิด field ที่ไม่รู้จักและปฏิเสธ action/tool/command/patch/write/render
2. **Orchestrator + Task Store** (`agent_orchestrator.py`)
   - SQLite ต่อโปรเจกต์ที่ `.agents/tasks.sqlite3`, WAL + FULL synchronous; รวม `.agents` ใน Project Backup/Restore
   - Lifecycle: pending → running → completed/failed; stale/cancelled เป็น terminal states
   - ป้องกัน run ซ้ำด้วยสถานะและ transaction `BEGIN IMMEDIATE`
   - จำกัดประวัติสูงสุด 2,000 tasks และ list API สูงสุด 200 records
   - ตรวจ Revision ก่อนเริ่ม หากเปลี่ยนจะ mark stale และต้องสร้าง Task ใหม่
3. **Continuity Reviewer**
   - เรียกกฎตรวจจริงจาก `continuity.analyze()` บน Story/Shot snapshot ที่ถูก pin
   - แปลงผลเป็น report ที่อ้าง evidence เฉพาะ scope ของ Task
4. **Media QC Reviewer**
   - อ่าน Generation Manifest จริง ตรวจ path containment, symlink, ไฟล์มีอยู่, SHA-256 และ byte size
   - รายงานไฟล์หาย/ไม่ตรง hash/ขนาดผิด โดยไม่แก้หรือลบ media
5. **Report Viewer + Human Review**
   - ปุ่ม `Agent QC` ใน Toolbar
   - สร้าง/เริ่มงาน ดู findings, report hash, status และยืนยันว่าได้ตรวจรายงานแล้ว
   - Human review เป็นการรับทราบรายงานเท่านั้น ไม่อนุมัติการแก้ Story หรือสั่ง Render
6. **Audit Trail**
   - เก็บ task lifecycle และ report review ใน SQLite
   - แต่ละ event มี SHA-256 chain ต่อจาก event ก่อนหน้า; API แสดงสถานะตรวจ hash/link
7. **Local HTTP API**
   - `GET /api/boards/{group}/{project}/agents` — task list + audit summary
   - `POST .../agents` — สร้าง Task ด้วย `{ "role": "continuity_reviewer" | "media_qc" }`
   - `GET .../agents/tasks` และ `GET .../agents/{task_id}`
   - `POST .../agents/{task_id}/run`, `/cancel`, `/review`
   - `GET .../agents/audit`

## Security & non-goals

- ไม่มี `story.write`, `assets.write`, `render.execute`, provider invocation หรือ shell/tool capability
- ไม่แก้ `shots.json`, script, Story Bible, history, assets, manifests หรือ queue
- Report ต้องผ่าน `agent_contract.validate_report()` ก่อนบันทึก
- Project revision drift ทำให้ Task เป็น `stale`; ไม่ใช้ snapshot เก่าไปตรวจแล้วอ้างว่าเป็น revision ล่าสุด
- งานถูก dispatch แบบ explicit local request; ไม่มี autonomous background scheduler, external LLM, cloud agent, multi-host worker หรือ parallel execution ใน Phase 5 นี้
- ปุ่ม “ยืนยันตรวจรายงานแล้ว” เป็น audit acknowledgement ไม่ใช่การ approve patch

## Checklist ตรวจรับ

- [x] Contract + role/capability allow-list + input/report hash
- [x] Persistent task store และ state transitions
- [x] Idempotent single-run guard และ revision pinning
- [x] Continuity reviewer เชื่อมกฎตรวจ Story จริง
- [x] Media QC ตรวจ manifest/output จริง
- [x] Task cancellation สำหรับ pending task
- [x] Report viewer และ Human Review acknowledgement
- [x] Audit hash chain และ tamper detection
- [x] HTTP integration/security tests
- [x] Python compile + JavaScript syntax + full regression
- [ ] Live external LLM / Colab GPU agent validation — deliberately out of scope; requires separately approved credentials/runtime

## Latest verification — 6 December 2026

- Targeted `tests.test_agent_contract` + `tests.test_agent_orchestrator`: 14/14 PASS.
- Exact-HEAD [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482), commit `8452e0188cf3a01673c552c8b8ac2133abbddc3a`: 13/13 jobs PASS; Windows/macOS/Ubuntu × Python 3.11/3.12; 322 tests per matrix job (321 passed, one platform-inapplicable launcher test skipped).
- External LLM/provider invocation and Colab GPU agent validation have not been run; they remain a separately approved final gate after Offline, Security, Native Installation and RC acceptance.

## การทดสอบซ้ำ

```bash
.venv/bin/python -m unittest tests.test_agent_contract tests.test_agent_orchestrator -v
.venv/bin/python -m unittest tests.test_http_integration -v
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m py_compile app.py agent_contract.py agent_orchestrator.py
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
```

การทดสอบใช้ temporary project และ synthetic media fixtures เท่านั้น ไม่แตะโปรเจกต์จริงของผู้ใช้ ไม่ใช้ GPU/network และไม่เรียก provider
