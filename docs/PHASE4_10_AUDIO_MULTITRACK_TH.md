# Phase 4.10 — Audio Multi-track (Implementation Increment 1)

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

## หลักฐานทดสอบในเครื่อง

- Unit tests: Audio validation, role/gain/offset/trim, duplicate/unknown IDs, symlink, SHA-256 tampering และ Manifest
- FFmpeg integration: สร้างวิดีโอ 2 วินาทีพร้อมเสียงต้นฉบับ 440 Hz และ Overlay 880 Hz; Export ได้ 1280×720, 24 fps, AAC; Manifest มี 1 Audio Track พร้อม SHA-256 ที่ตรงกับไฟล์ต้นฉบับ
- Full Python regression suite: 246 tests passed ก่อนเพิ่ม hash-tampering test (ต้องรันซ้ำหลังแก้ไข)

## ข้อจำกัด / งานที่ยังไม่ปิด

- Browser E2E ยังต้องรันด้วย Chromium/Playwright ในสภาพแวดล้อมที่ติดตั้ง dependency ครบ; เครื่องที่ใช้รอบนี้ไม่มี Node package `playwright`
- การอัปโหลดจำกัด 20 MiB ต่อไฟล์ เพราะ API รับ JSON/Base64 ภายใต้ request body 32 MiB
- UI เพิ่มไฟล์เสียง, โหลดคลังไฟล์เสียงเดิม, เลือกบทบาท, ปรับ Gain/Offset และ Trim Start/End ได้
- ยังไม่ถือว่า Phase 4 เสร็จจนกว่า Browser E2E, API upload validation และ final regression/CI จะผ่าน
