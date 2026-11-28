# รายงาน Phase 2.8 — Human-approved Story Assistant
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; real-browser E2E passed 2026-11-28

## 1. แนวทางความปลอดภัย
ระบบนี้แยก “ข้อเสนอจาก AI” ออกจาก “ข้อมูล Story จริง” อย่างชัดเจน การสร้าง/นำเข้าข้อเสนอไม่แก้ `shots.json`, `SCRIPT.md` หรือสร้าง History revision ผู้ใช้ต้องตรวจ Before/After diff และกดอนุมัติด้วยตนเอง

## 2. ความสามารถ
- นำเข้า patch จาก AI ภายนอกหรือเขียนข้อเสนอเองได้
- Target ที่อนุญาต: Logline, Synopsis, Genre, Target Audience, Premise, Central Conflict, Stakes, Themes, Acts, Beats, Characters, Locations, Props, Wardrobe, Scenes และ Screenplay
- เก็บ Before/After, rationale, source, base revision และเวลาสร้าง
- ตรวจ schema, foreign keys, Story asset hashes และ project invariants ก่อนบันทึกข้อเสนอและก่อนอนุมัติ
- ป้องกัน stale approval หาก project revision เปลี่ยนหลังสร้างข้อเสนอ
- Approve สร้าง History revision ใหม่โดยระบุ proposal ID ใน action
- Reject เก็บเหตุผลโดยไม่เปลี่ยน Story
- Audit events เป็นไฟล์ append-only แยกตาม proposal
- เก็บ `proposals/` และ audit events ใน Backup/Restore
- มี Prompt helper เพื่อส่ง context ไปยัง AI ภายนอก
- มี optional OpenAI-compatible adapter เปิดใช้เมื่อกำหนด `DWB_AI_API_KEY`, `DWB_AI_MODEL` และ optional `DWB_AI_BASE_URL`
- AI generation สร้าง pending proposal เท่านั้น ไม่เขียน Story อัตโนมัติ; app ไม่เก็บหรือแสดง API key

## 3. การตั้งค่า AI Provider (Optional)
กำหนด environment variables ก่อนเริ่มแอป:

```bash
export DWB_AI_API_KEY="<your-provider-key>"
export DWB_AI_MODEL="<model-name>"
# Optional; default is OpenAI-compatible Chat Completions endpoint
export DWB_AI_BASE_URL="https://api.openai.com/v1/chat/completions"
```

รองรับ HTTPS endpoint หรือ HTTP localhost สำหรับ provider ในเครื่องเท่านั้น ค่า API key จะไม่ถูกส่งกลับไปยัง UI หรือบันทึกลงไฟล์โปรเจกต์ หากไม่ได้ตั้งค่า ระบบยังสร้างข้อเสนอด้วย Prompt helper แบบ manual ได้

## 4. API
- `GET /api/boards/{id}/proposals`
- `POST /api/boards/{id}/proposals`
- `GET /api/boards/{id}/proposals/{proposal_id}`
- `POST /api/boards/{id}/proposals/{proposal_id}/approve`
- `POST /api/boards/{id}/proposals/{proposal_id}/reject`
- `GET /api/boards/{id}/assistant/status`
- `POST /api/boards/{id}/assistant/generate` (optional configured provider; creates a pending proposal only)

## 5. Files
- `story_assistant.py` — proposal validation, diff, revision pinning and audit
- `ai_provider.py` — optional OpenAI-compatible Chat Completions adapter
- `app.py` — proposal and provider API routes
- `project_backup.py` — preserve proposal/audit files in backup
- `web/index.html`, `web/app.js`, `web/style.css` — review and approval UI
- `tests/test_story_assistant.py` — lifecycle, safety and stale revision tests
- `tests/test_ai_provider.py` — provider configuration, response parsing and mocked request tests
- `tests/test_http_integration.py` — HTTP proposal create/approve/reject tests
- `tests/test_project_backup.py` — proposal/audit backup round-trip

## 6. Verification results
- Story Assistant unit tests: 9/9 passed, including crash recovery and rejection of non-finite JSON values.
- AI provider adapter tests: 5/5 passed with mocked HTTP; no live API request or paid token usage.
- HTTP integration: proposal create/list/detail/approve/reject passed.
- Stale revision and dangling foreign-key proposals are rejected.
- Proposal create/reject are non-mutating; explicit approval creates a new History revision.
- Backup/Restore round-trip preserves proposal and audit files.
- Story Overview + Acts/Beats CRUD and delete guards passed HTTP integration.
- Provider adapter tests use mocked HTTP responses; no real API key or paid request is used.
- HTTP generate endpoint creates a pending proposal and leaves project revision unchanged.
- Python compile: PASS; JavaScript syntax: 5/5 PASS; `git diff --check`: PASS.
- Full local suite: 188/188 passed (latest integrated run); Python compile, five JavaScript syntax checks and `git diff --check` passed.
- Cross-platform GitHub Actions run `46150433505`: 6/6 jobs passed; 188 tests/job across Windows, macOS and Ubuntu with Python 3.11/3.12; Python compile and five JavaScript syntax checks passed in every job.
- [x] Real-browser E2E for Assistant review/approval UI: create proposal without mutation, approve into a new revision, reject without mutation; Chromium 148 / Playwright 1.60 / macOS, viewport 1440×1000, zero browser console/page/request errors. Reproducible script: `tests/browser/story_assistant_e2e.cjs`.

## 7. วิธีรัน Browser E2E ซ้ำ

ติดตั้ง Playwright แยกจาก runtime ของแอป แล้วเปิด local server ในอีก terminal:

```bash
npm install --prefix /tmp/dwb-colabkit-e2e playwright
python app.py --workspace /absolute/path/to/repo --port 4198
NODE_PATH=/tmp/dwb-colabkit-e2e/node_modules node tests/browser/story_assistant_e2e.cjs
```

หากต้องติดตั้ง Chromium ให้กำหนด `PLAYWRIGHT_BROWSERS_PATH` ไปยัง browser cache ของเครื่อง แล้วรัน `playwright install chromium`

## 8. ข้อจำกัดที่เปิดเผย
- Adapter รองรับ OpenAI-compatible Chat Completions เท่านั้น; ต้องตั้งค่า environment variables ก่อนเปิดแอป
- หากไม่ตั้งค่า provider ระบบยังทำงานแบบ manual Prompt helper ได้
- ยังไม่ได้ทดสอบกับบัญชี/โมเดลจริง; automated tests ใช้ mocked provider response
- Proposal approval ไม่รับรูปภาพใหม่โดยตรง; ใช้ได้เฉพาะ asset path ที่มีอยู่และผ่าน checksum validation
- Browser visual E2E ตรวจแล้วด้วย Chromium จริงตาม `tests/browser/story_assistant_e2e.cjs`; ทดสอบ create/approve/reject และไม่พบ browser errors
