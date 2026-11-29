# Phase 4.7 — Timeline Editor Improvements (Increment 1)

## ขอบเขต
- Split แบบระบุตำแหน่งเวลาในช่วง In/Out ของ Segment
- ปรับ In/Out แยกแต่ละ Segment หลัง Split
- Drag-and-drop และปุ่มขึ้น/ลงเพื่อจัด Segment ใหม่
- Undo/Redo สูงสุด 100 ขั้น สำหรับ Split, Segment Trim และ Segment Reorder

## ความปลอดภัยของข้อมูล
- ทุก Segment ยังคงอ้างอิง Shot/Generation ต้นฉบับเดิม
- ไม่แก้ไขหรือลบไฟล์ Render ต้นฉบับ
- เมื่อ reorder Segment จะ reset transitions เป็น Cut ทั้งหมดเพื่อไม่ให้ Crossfade เดิมไปผูกกับคู่ Segment ที่เปลี่ยนไป
- Sequence Key คำนวณใหม่จาก Segment order, source generation, trim range และ transitions

## ข้อจำกัดที่ยังเปิดอยู่
- Split position ใช้กล่องรับเวลา ไม่ใช่ playhead บน waveform/video ruler
- Undo/Redo เป็น client-side session history ไม่ persist เมื่อปิด dialog/reload
- ยังไม่มี Browser E2E สำหรับ Timeline Editor; ต้องเพิ่ม test ที่รัน Chromium จริง
- Reorder จะ reset transitions เป็น Cut; ยังไม่ remap transition ตามคู่ Segment เดิม
- ไม่มี live preview ระหว่างลาก

## Validation
- รัน Python regression suite, compileall, JavaScript syntax และ `git diff --check` ก่อน merge
- FFmpeg integration fixture ที่มีอยู่ใน Phase 4.5/4.6 ไม่ใช่หลักฐาน Colab GPU
