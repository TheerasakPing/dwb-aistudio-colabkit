# Phase 4.9 — Export Profiles

## โปรไฟล์ที่รองรับ
- Preview: 1280×720, 24 fps, H.264 CRF 26
- Social Vertical: 1080×1920, 30 fps, H.264 CRF 20
- Landscape Master: 1920×1080, 24 fps, H.264 CRF 18
- ทุกโปรไฟล์ normalize pixel format เป็น yuv420p และ audio เป็น AAC 48 kHz stereo
- Profile เป็นส่วนหนึ่งของ Sequence Key จึงไม่ใช้ไฟล์ cache ข้าม profile
- Export Manifest บันทึกชื่อ profile และค่าการ encode ที่ใช้จริง

## Validation
- Unit tests ตรวจ profile settings, key identity และ reject profile ที่ไม่รองรับ
- Local FFmpeg integration ใช้คลิป testsrc+sine จริง 2 วินาที ตรวจ ffprobe output:
  - Preview: 1280×720 / 24 fps / AAC stereo
  - Social Vertical: 1080×1920 / 30 fps / AAC stereo
  - Landscape Master: 1920×1080 / 24 fps / AAC stereo
- Browser E2E ตรวจว่าการเลือก profile ส่งค่าไป backend preview request

## ข้อจำกัด
- ยังไม่มีหลาย audio lane / music / ambience / dialogue mixer
- ไม่มี subtitle/burn-in และยังไม่มี crop framing UI เฉพาะ vertical; ปัจจุบันใช้ fit+pad เพื่อไม่ตัดภาพ
- CI อาจไม่มี FFmpeg integration dependency; local FFmpeg evidence แยกจาก CI
