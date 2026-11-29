# Phase 4.10 — Audio Multi-track (ตรวจรับผ่าน)

## สิ่งที่เพิ่มใน Increment นี้

- เพิ่มไฟล์เสียงลงในโปรเจกต์ได้สูงสุด 20 MiB ต่อไฟล์ รองรับ WAV, MP3, M4A, AAC, OGG, FLAC และ OPUS
- ตรวจไฟล์จริงด้วย `ffprobe` ต้องมี Audio Stream และระยะเวลามากกว่า 0 ก่อนบันทึก
- เก็บไฟล์แบบ Content-addressed ด้วย SHA-256 ภายใต้ `renders/audio/` และลงทะเบียนใน `renders/audio/tracks.json`
- แยกบทบาทเสียง Dialogue, Ambience และ Music
- ตั้ง Gain 0–2, Offset 0–24 ชั่วโมง และช่วง Trim ได้ผ่าน API
- Timeline ส่งการตั้งค่า Audio Track ไปกับ Export Profile; ค่าทั้งหมดเป็นส่วนหนึ่งของ Sequence Key เพื่อป้องกัน cache เก่าถูกนำมาใช้
- FFmpeg ผสมเสียงทุกแทร็กเข้ากับเสียงฐานหลังประกอบภาพ โดยรักษาความยาวตามวิดีโอ, AAC 192 kbps และ limiter ป้องกัน peak
- Export Manifest บันทึกชื่อ/บทบาท/พาธ/ระยะเวลา/codec/ขนาด/SHA-256 และ Gain/Offset/Trim ของทุกแทร็ก
- ตรวจ SHA-256 ของไฟล์เสียงซ้ำก่อนใช้ และปฏิเสธไฟล์ที่ถูกแก้ไขหรือเป็น symlink

## API

- `GET /api/boards/{group}/{slug}/audio-tracks` — รายการไฟล์เสียงในโปรเจกต์
- `POST /api/boards/{group}/{slug}/audio-tracks` — `{filename, role, data}` โดย `data` เป็น Base64
- `POST /api/boards/{group}/{slug}/cut` — เพิ่ม `audio_tracks: [{track_id, role, gain, offset, start, end}]`

## หลักฐานตรวจรับ

- Unit tests ครอบคลุม Audio validation, role/gain/offset/trim, duplicate/unknown IDs, symlink, SHA-256 tampering และ Manifest
- FFmpeg integration: สร้างวิดีโอ 2 วินาทีพร้อมเสียงต้นฉบับ 440 Hz และ Overlay 880 Hz; Export ได้ 1280×720, 24 fps, AAC; Manifest มี Audio Track พร้อม SHA-256 ที่ตรงกับไฟล์ต้นฉบับ
- Full Python regression suite: **247/247 tests passed**
- Chromium Browser E2E: **11 assertions passed**, ไม่มี Browser Errors
- JavaScript syntax check, Python compile และ `git diff --check`: PASS
- GitHub Actions Run #63: **completed / success**, commit `9658a7358fc6feb55bdec5c66906561b921c20ca`
- Commit/push: `9658a735` (`test: stabilize timeline browser e2e history checks`), branch `dev`; working tree clean

## ข้อจำกัดที่ทราบ

- การอัปโหลดจำกัด 20 MiB ต่อไฟล์ เพราะ API รับ JSON/Base64 ภายใต้ request body 32 MiB
- การทดสอบนี้ยืนยัน audio mix/export ด้วยไฟล์ทดสอบในเครื่อง ไม่ใช่การทดสอบเสียงจาก Colab GPU
