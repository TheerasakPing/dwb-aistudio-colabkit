# รายงาน Phase 2.6 — Storyboard Workflow & Frame Order
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
สถานะ: Local + cross-platform CI passed; browser visual E2E deferred

## 1. สิ่งที่ส่งมอบ
- เพิ่ม `reorder_shot` mutation สำหรับย้ายเฟรมในลำดับ `plan.shots`
- การจัดลำดับทุกครั้งตรวจ revision และสร้าง history revision ใหม่
- เพิ่ม `storyboard_note` ต่อ Shot จำกัดไม่เกิน 4,000 ตัวอักษร
- Client รุ่นเก่าที่แก้ Shot โดยไม่ส่ง `storyboard_note` จะรักษาบันทึกเดิม
- เพิ่ม Storyboard workspace แสดงเฟรมตาม Scene พร้อม preview, duration, note และปุ่มเลื่อนขึ้น/ลง
- สร้าง `BOARD.md` และ `BOARD.html` โดยจัดกลุ่มตาม Scene และแสดง Storyboard note
- ทุก mutation ผ่าน `dwb.check()` จึงยังตรวจ SHA-256 asset และ Story references ก่อน persist
- เพิ่ม Local Animatic renderer ใช้ First Frame ของทุก Shot ตามลำดับจริงและ duration ที่กำหนด
- เลือก output aspect 16:9 / 9:16 / 1:1 ได้ พร้อม scale/pad และ encode H.264 MP4 24 fps
- รองรับ Scratch audio WAV/MP3/M4A/AAC/OGG ขนาดไม่เกิน 20 MiB; ตรวจ Audio stream ด้วย ffprobe ก่อนฝังเสียง
- สร้าง SHA-256 manifest ที่ pin กับ Story revision, shot IDs, image paths, duration และ audio hash
- Animatic เก็บใน `renders/animatics/`; รวมใน Backup เมื่อเลือก Include renders

## 2. Safety / compatibility
- Shot ID ไม่เปลี่ยนเมื่อ reorder
- การ reorder ไม่แก้ `scene_id` หรือ asset references
- Index ที่อยู่นอกช่วงหรือ Shot ที่ไม่มีอยู่ถูกปฏิเสธ
- `storyboard_note` เป็น optional; Legacy plan และ Shot เดิมยัง valid
- ทุกการเปลี่ยนแปลงถูกบันทึกใน append-only history

## 3. API
- `GET /api/boards/{id}/animatic` — current revision animatic status and FFmpeg availability
- `POST /api/boards/{id}/animatic` — render from the current revision, optional base64 scratch audio
- `GET /api/boards/{id}/animatic/{key}` — stream MP4 with HTTP range support

## 4. Files
- `app.py` — reorder operation, legacy note preservation and Animatic endpoints
- `dwb.py` — storyboard note validation
- `board.py` — scene-grouped Markdown/HTML storyboard
- `animatic.py` — revision-pinned FFmpeg render, scratch-audio validation and manifest
- `web/index.html`, `web/app.js`, `web/style.css` — Storyboard and Animatic workspace
- `tests/test_animatic.py` — mocked FFmpeg and asset/path safety tests
- `tests/test_http_integration.py` — reorder, notes, generated board, history and Animatic API tests

## 5. Verification results
- Storyboard HTTP integration: PASS — reorder, preserve note with legacy client, generated BOARD.md/HTML and reject invalid index.
- Storyboard-only regression at initial delivery: 157/157 passed in 18.499 seconds.
- Current integrated local suite including Animatic + Story Assistant: 188/188 passed (latest full-suite run after adding HTTP byte-range coverage).
- Python compile: PASS.
- JavaScript syntax: 5/5 PASS.
- `git diff --check`: PASS.
- Mocked FFmpeg tests: 6/6 passed, including missing binary, invalid audio extension and symlink guard.
- Real FFmpeg 9.0.2 E2E: PASS on a temporary copy of `examples/yuna` using its real first-frame asset; generated silent 16:9 H.264 MP4 (1280×720, 4.0 s) and 9:16 MP4 with AAC scratch audio (720×1280, 4.0 s); ffprobe verified streams and durations.
- Cross-platform GitHub Actions run `46150433505`: 6/6 jobs passed; 188 tests/job; Python compile and five JavaScript syntax checks passed in every job.
- [ ] Browser visual E2E for Storyboard/Animatic workspace.

## 6. Scope boundary
- Frame reordering is global across the Shot sequence; grouping by Scene is a presentation view.
- This is a rough-cut animatic, not a full timeline editor: no trim handles, transitions, audio mixing or keyframe animation.
- Scratch audio is a single guide track, not a multi-track audio editor.
