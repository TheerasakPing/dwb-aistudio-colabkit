# Phase 4.3 — Take Review และ Review Notes

## ขอบเขต
- เพิ่ม Review Note แยกตาม Generation ID ของเทคต้นฉบับ
- บันทึกผลตรวจได้ 3 สถานะ: รอตรวจ, ผ่าน, ไม่ผ่าน
- บันทึกเวลาแก้ไข Review และคงข้อมูลไว้ใน `renders/live.json`
- แสดงช่อง Review ในรายการเทคที่เรนเดอร์เสร็จแล้วเท่านั้น
- ไม่แก้ไฟล์ MP4, Generation Manifest, Story Model หรือข้อมูล Prompt

## ความปลอดภัยและข้อจำกัด
- รับเฉพาะเทคสถานะ `done` และไม่ใช่ไฟล์ Upscale derivative
- จำกัด Review Note ไม่เกิน 4,000 ตัวอักษร
- ตรวจ enum ของสถานะฝั่ง backend; UI ไม่ใช่ขอบเขตความปลอดภัย
- Review status เป็น workflow metadata ไม่ได้เปลี่ยนสถานะ Generation และยังไม่บล็อกการ Export โดยอัตโนมัติ
- ข้อมูล Review เป็น local project metadata ที่ถูกเก็บร่วมกับ live queue; ควรสำรองโปรเจกต์ตามรอบ

## Acceptance checks
- [x] บันทึก Note และสถานะต่อเทค
- [x] ปฏิเสธสถานะที่ไม่รู้จักและ Note ที่ยาวเกินกำหนด
- [x] ปฏิเสธการ Review เทคที่ยังไม่เสร็จ
- [ ] ยืนยัน UX ผ่าน browser E2E
- [ ] CI ผ่านทุกแพลตฟอร์ม

## วิธีทดสอบ
```bash
.venv/bin/python -m unittest tests.test_live_queue_recovery -v
node --check web/live.js
```
