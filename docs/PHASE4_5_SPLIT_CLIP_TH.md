# Phase 4.5 — Split Clip (Increment 1)

## ผลงาน
- เพิ่มคำสั่ง “แยกคลิปตรงกลาง” ใน Review Cut เพื่อแบ่งช่วง Timeline ของเทคเป็นสอง Segment
- แต่ละ Segment เก็บ `segment_id`, `shot_id`, เวลาเริ่ม/จบ และอ้างอิง Generation ID เดิม
- Backend ตรวจ Segment ID ไม่ซ้ำ, Shot ต้นทางมีอยู่, ช่วงเวลาเป็นตัวเลขบวกและไม่เกินความยาวไฟล์ต้นฉบับ
- Export เรียง Segment ตามลำดับ Timeline และใช้ FFmpeg trim แต่ละช่วงก่อน concat
- Sequence Key รุ่น v3 รวม Segment ID, Generation ID และขอบเขตเวลา จึงไม่ใช้ไฟล์ Export เก่ากับการตัดต่อคนละแบบ
- Export Manifest รุ่น v2 ระบุ Segment ID, Shot ID, Generation ID และ checksum ของไฟล์ต้นฉบับ

## การรักษาข้อมูลต้นฉบับ
- ไม่เขียนทับ ไม่ย้าย และไม่แก้ไขไฟล์ Generation ต้นฉบับ
- ไม่สร้าง Generation ใหม่จากการ Split
- Split เป็นการแก้ไข Timeline แบบ non-destructive เท่านั้น

## หลักฐานทดสอบ
- Unit/regression suite: 234 tests ผ่าน
- Python compileall, JavaScript syntax check และ `git diff --check` ผ่าน
- FFmpeg integration จริง: สร้าง source test 8 วินาทีพร้อมเสียง แบ่งเป็น 0–3 และ 3–8 วินาที แล้ว Export ได้ 8.000 วินาที มี audio stream และ Manifest v2 ระบุสอง Segment โดยใช้ Generation ID เดียวกัน
- Integration นี้ใช้ไฟล์ testsrc/sine ภายในเครื่อง ไม่ใช่หลักฐานการเรนเดอร์ Google Colab/GPU จริง

## ขอบเขตที่ยังไม่รวม
- กำหนดตำแหน่ง Blade เอง (ปัจจุบันแบ่งที่กึ่งกลางช่วง)
- ลากเรียง Segment หลัง Split และการแก้ไข trim ราย Segment
- Transition, multi-track, waveform และ undo/redo
- Browser E2E interaction

## Phase 4.6 — Transition Engine
- รองรับ Cut และ Crossfade/Dissolve ระหว่าง Segment
- FFmpeg `xfade` + `acrossfade` ทำ Transition ภาพและเสียง โดยระยะเวลา Crossfade 0.1–2.0 วินาที
- Sequence Key v4 ผูกกับ Transition ทั้งหมด และ Export Manifest v2 บันทึกชนิด/ระยะเวลา Transition
- ผลทดสอบจริง: 2 คลิป คลิปละ 4 วินาที Crossfade 0.5 วินาที ได้ 7.500 วินาทีและมีเสียง
- ดูรายละเอียดที่ `PHASE4_6_TRANSITION_ENGINE_TH.md`
