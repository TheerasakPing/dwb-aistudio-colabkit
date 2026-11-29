# Phase 4.1 — Review Export Manifest

## ขอบเขต

เพิ่มหลักฐานกำกับไฟล์ Review Cut ที่สร้างจากเทคจริงในโปรเจกต์ โดยไม่เปลี่ยน Story Model, Queue protocol, generation manifest เดิม หรือรูปแบบ MP4 ที่ผู้ใช้ดาวน์โหลดอยู่

## สิ่งที่เพิ่ม

- สร้าง `renders/cuts/review-<sequence-key>.json` คู่กับ MP4 Review Cut
- ระบุ schema `dwb.review-export.v1`, เวลา export, sequence key และจำนวนช็อต
- บันทึก source take ต่อช็อต: shot ID/title, take number, generation ID, relative path, SHA-256 และ metadata ภาพ/เสียงจาก ffprobe
- บันทึก output MP4: relative path, SHA-256, ขนาด byte และ metadata ภาพ/เสียง
- เขียน manifest ผ่าน temporary file แล้ว atomic replace เพื่อลดโอกาสได้ JSON ครึ่งไฟล์
- API `POST /cut` และ `POST /cut/2x` ส่ง manifest ที่สร้าง/ตรวจซ้ำกลับไปพร้อมผลลัพธ์
- หาก source take หาย จะไม่สร้าง manifest ที่อ้างอิงไฟล์ไม่ครบ
- หากพบ MP4 เดิมอยู่แล้ว ระบบยังตรวจ source/output ด้วย ffprobe และสร้าง manifest ให้ได้ โดยไม่ encode ซ้ำ

## Take selection

`review_cut.sequence()` ยังคงใช้ take ที่ผู้ใช้เลือกไว้ใน `renders/live.json` ก่อน หากไม่มี selection จึง fallback ไปยัง take ล่าสุดที่เสร็จสมบูรณ์ การทดสอบใหม่ยืนยันว่า selected take ชนะ latest take

## การตรวจสอบ

- `tests/test_review_cut.py`: 3/3 ผ่าน
  - manifest ผูก SHA-256 กับ source และ output จริง
  - ปฏิเสธ source ที่หาย
  - เลือก take ที่ผู้ใช้ pin ไว้ ไม่สลับไป take ล่าสุด
- `compileall` สำหรับ `review_cut.py`, `app.py` และ test ผ่าน
- `node --check web/review-cut.js` ผ่าน
- `git diff --check` ผ่าน

## ขอบเขตที่ยังไม่อ้างว่าผ่าน

- ยังไม่ใช่ Timeline Editor และยังไม่มี trim/split/transition
- ยังไม่มี multi-track audio mixer, dialogue/ambience/music gain automation
- ยังไม่มี QC gate ที่ตรวจ duration/FPS/resolution/audio sync แบบครบทุก profile
- ยังไม่มี export presets preview/social vertical/landscape master แบบเลือกได้
- Unit tests ใช้ ffprobe fixture/mock; ไม่ใช่หลักฐาน render จริงบน Colab GPU
