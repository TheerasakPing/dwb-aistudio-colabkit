# Phase 4.6 — Transition Engine (Increment 1)

## ความสามารถ
- เพิ่ม Transition ระหว่าง Segment ใน Review Cut: Cut และ Crossfade / Dissolve
- กำหนดระยะเวลา Crossfade ได้ 0.1–2.0 วินาที และต้องสั้นกว่าคลิปทั้งสองฝั่ง
- FFmpeg ใช้ `xfade=fade` สำหรับภาพ และ `acrossfade` สำหรับเสียง เพื่อให้ภาพ/เสียงเปลี่ยนผ่านสอดคล้องกัน
- รองรับรอยต่อหลายตำแหน่งแบบต่อเนื่อง รวมถึง Cut และ Crossfade ผสมกัน
- Sequence Key รุ่น v4 รวม Segment, Generation ID, trim และ Transition ทุกตำแหน่ง
- Export Manifest v2 บันทึก Transition, จำนวน Shot ที่ไม่ซ้ำ และจำนวน Segment

## การตรวจสอบ
- Backend ปฏิเสธจำนวน Transition ไม่ตรงกับรอยต่อ, ชนิดที่ไม่รองรับ, ระยะเวลานอกขอบเขต และ Crossfade ที่ยาวเกินคลิป
- FFmpeg integration จริง: วิดีโอ 2 คลิป คลิปละ 4 วินาที Crossfade 0.5 วินาที ได้ผล 7.500 วินาที พร้อม Audio stream
- Unit/regression suite: 236 tests ผ่าน
- Python compileall, JavaScript syntax check และ `git diff --check` ผ่าน

## ข้อจำกัด/งานถัดไป
- Transition ปัจจุบันเป็น Crossfade/Dissolve แบบ Fade เท่านั้น ยังไม่มี Wipe, Slide หรือ Transition presets
- UI แสดงตัวเลือกต่อรอยต่อและระยะเวลา แต่ยังไม่มี Preview แบบ real-time ระหว่างลากเวลา
- Browser E2E สำหรับการเปลี่ยน Transition และ Export ยังต้องเพิ่ม
- ตรวจความเข้ากันได้ของ FFmpeg build ที่ติดตั้งใน Windows/macOS เพิ่มใน CI
