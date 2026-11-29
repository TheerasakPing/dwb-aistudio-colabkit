# Phase 4.8 — Export Approval Gate และ Timeline Pair Safety

## สิ่งที่เพิ่ม
- Final Review Cut Export ต้องผ่าน Review `approved` ของทุก Source Generation ที่อยู่ใน Timeline ก่อนเริ่ม FFmpeg
- Preview/ตรวจรายการยังทำได้โดยไม่ต้องอนุมัติ เพื่อให้ผู้กำกับตรวจและแก้ Timeline ได้ก่อน
- แสดงสถานะ Review ของแต่ละ Segment ใน Timeline
- เมื่อ Reorder Segment จะรักษา Transition เฉพาะคู่ Segment เดิมที่ยังอยู่ติดกัน; คู่ใหม่ใช้ Cut เพื่อไม่ย้าย Crossfade ไปผิดรอยต่อ
- เพิ่ม unit tests สำหรับ approved/pending/rejected และ Browser E2E สำหรับการจัดการรอยต่อ

## Validation
- Python regression: 238 tests ผ่าน
- Chromium E2E: PASS; Split, Trim, Reorder, Undo/Redo; Browser Errors 0
- compileall, JavaScript syntax และ `git diff --check` ผ่าน

## ขอบเขตความปลอดภัย
- Approval gate ตรวจสถานะจาก Job record จริงของ Generation ไม่ใช้ค่าที่ส่งมาจาก Browser
- การ Split หนึ่ง Generation เป็นหลาย Segment ใช้ Review status ของ Generation เดียวกัน
- ไม่มีการเปลี่ยนไฟล์ Render ต้นฉบับ

## ยังไม่ใช่ Phase 4 Exit
ยังต้องทำ Audio/Multitrack, Export profiles, Media validation และ Manifest สำหรับทุก profile ก่อนปิด Phase 4
