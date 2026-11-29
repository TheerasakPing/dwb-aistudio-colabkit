# Phase 4.4 — Timeline Reorder (Increment 1)

## สิ่งที่เพิ่ม
- จัดลำดับช็อตใน Review Cut ได้ด้วยปุ่มขึ้น/ลง (keyboard/touch friendly)
- รองรับลากแล้ววางเพื่อย้ายช็อตบน desktop
- Backend รับ `order` เฉพาะเมื่อเป็น permutation ของ Shot ID ปัจจุบันครบทุกตัวและไม่มีค่าซ้ำ
- ลำดับใหม่ถูกใช้สร้าง Sequence Key จึงไม่ใช้ไฟล์ Export เก่าที่เรียงลำดับไม่ตรง
- Export Manifest บันทึก Source และ Timeline ตามลำดับที่ส่งออกจริง

## ขอบเขตที่ยังไม่ทำ
- Split clip / blade editing
- Transition (crossfade/dissolve/wipe)
- Multi-track video/audio และ waveform
- Undo/redo ของ timeline edits

งานนี้เป็น increment แรกของ Timeline Editor ไม่ใช่การประกาศว่า full editor เสร็จแล้ว

## Acceptance checks
- [x] Reorder ด้วยปุ่มขึ้น/ลง
- [x] Drag-and-drop บน desktop
- [x] Backend ตรวจลำดับครบ/ไม่ซ้ำ
- [x] ลำดับใหม่เปลี่ยน sequence identity
- [ ] Browser E2E interaction
- [ ] CI matrix ผ่าน

## Phase 4.5 — Split Clip (Increment 1)
- Review Cut รองรับการแยกช่วงของเทคเดียวเป็นสอง Timeline segments โดยเริ่มจากจุดกึ่งกลางช่วงที่เลือก
- Segment แต่ละส่วนอ้างอิง Shot และ Generation ID ต้นฉบับเดิม ไม่มีการคัดลอกหรือแก้ไขไฟล์ต้นฉบับ และไม่สร้าง Generation ใหม่
- Backend ตรวจ Segment ID ไม่ซ้ำ, Shot ต้นทางมีอยู่, ช่วงเวลาเป็นตัวเลขและไม่เกินความยาวเทค
- ลำดับและขอบเขตของแต่ละ Segment รวมอยู่ใน Sequence Key; Export Manifest v2 ระบุ Segment ID และ Source Shot
- Transition, การลากเรียง Segment หลัง Split, การกำหนดตำแหน่ง Blade เอง และ Undo/redo ยังเป็นงานถัดไป
