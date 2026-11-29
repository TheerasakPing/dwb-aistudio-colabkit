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
