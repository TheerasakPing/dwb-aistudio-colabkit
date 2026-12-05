# คู่มือทดสอบ Production Integration: Google Colab + GPU

เอกสารนี้เป็นขั้นตอนตรวจรับ Phase 3 ด้วยบัญชี Google Drive / Google Colab จริง ผู้ใช้เป็นผู้อนุมัติการเชื่อม Drive, เลือก GPU และกด Run all เอง ระบบจะไม่เริ่มงาน GPU โดยอัตโนมัติ

> สถานะ: **รอทดสอบกับบัญชีและ Runtime จริง** — การทดสอบ Local fixture และ GitHub Actions ไม่ใช่หลักฐาน GPU integration

## 1. สิ่งที่ต้องเตรียม

- เครื่องที่เปิด DWB Colab Kit และโปรเจกต์ที่จะทดสอบได้
- Google Drive for desktop ลงชื่อเข้าใช้บัญชีเดียวกับที่จะใช้ใน Colab และซิงก์โฟลเดอร์ My Drive
- บัญชี Google Colab ที่สามารถเลือก GPU L4 หรือ T4 ได้ตามสิทธิ์/compute units
- โปรเจกต์ทดสอบที่มี Story/Shot ผ่านการอนุมัติ, first frame และ references ที่จำเป็น
- พื้นที่ว่างใน Colab runtime สำหรับโมเดล: H3 ประมาณ 42.5 GB; RelayVSR 2× ประมาณ 5.3 GB (เฉพาะเมื่อทดสอบ upscale)

ห้ามใส่ Google credentials, cookies, access tokens หรือข้อมูลลับลงใน project, notebook ที่ commit, log หรือหลักฐานที่แชร์

## 2. เตรียม Session และ Notebook

1. เปิดโปรเจกต์ในแอป และตรวจ Raw prompt / Raw ref ของ Shot ที่จะทดสอบ
2. รับกระดาน (Approve) revision ที่ต้องการผลิต
3. เปิด Live Colab แล้วตั้งค่า Drive โดยเลือกโฟลเดอร์ My Drive ที่ซิงก์ในเครื่อง และกำหนดโฟลเดอร์งานภายใน My Drive
4. ตรวจให้ path ในเครื่องและ path ฝั่ง Notebook ชี้ไปยังโฟลเดอร์เดียวกัน จากนั้นบันทึกการตั้งค่า Drive
5. กด **เตรียม Notebook** แล้วดาวน์โหลด Notebook ประจำ Session ผ่านเมนู Live Colab
6. เก็บชื่อไฟล์ Notebook และ Session ID ไว้ในบันทึกทดสอบ ห้ามแก้ Session ID ภายใน Notebook

Notebook ถูกสร้างแบบ dynamic จาก Session ปัจจุบันผ่าน `GET /api/.../live/notebook.ipynb` ไม่ได้เก็บเป็น Notebook คงที่ใน repository ดังนั้นทุกครั้งที่เริ่ม Session ใหม่ต้องดาวน์โหลดไฟล์ใหม่

## 3. เปิด Colab Runtime และตรวจ Worker

1. เปิด Google Colab → File → Upload notebook แล้วเลือก Notebook ที่ดาวน์โหลดจาก Session ปัจจุบัน
2. เลือก Runtime GPU เป็น L4 หรือ T4 ตามแผนทดสอบ
3. กด Run all และอนุญาตให้ Notebook mount Google Drive
4. ตรวจผล `detect_gpu()` ว่าตรงกับ GPU ที่ Colab จัดสรรจริง
5. รอจนหน้า Live Colab ในแอปแสดงสถานะ **พร้อมรับเทค** และแสดง GPU/profile ที่ตรงกับ Runtime
6. ตรวจ heartbeat ใน Session Drive folder ภายใต้ `live/<session-id>/workers/<worker-id>.json` ว่า `worker`, `session`, `time`, `phase` ตรงกับ Session และ heartbeat ยังใหม่ (ไม่เกิน 180 วินาที)

ห้ามเริ่มส่งงานหาก Notebook ยังไม่ขึ้นพร้อมรับเทค, session ไม่ตรง, Drive sync ผิดบัญชี หรือ heartbeat stale

## 4. ทดสอบ One-shot end-to-end

1. เลือก Shot ที่อนุมัติแล้วหนึ่งรายการ และกด **รัน 1 เทค** จากการ์ด Shot
   - เลือก Priority ก่อนส่งงาน: Low / Normal / High; งานที่ยัง queued จะเรียง High → Normal → Low และ FIFO ภายในระดับเดียวกัน งานที่เริ่มส่งหรือกำลังรันแล้วจะไม่ถูกแทรกกลางคัน
2. ระหว่างทำงาน ให้เปิดหน้าต่างแอปและเซลล์ Worker ใน Colab ค้างไว้
3. ตรวจว่า Queue แสดงสถานะ sending/running และมี `request.json` ในโฟลเดอร์ปลายทางของ Worker
4. รอ Worker ส่ง `result.json` กลับ ห้ามกด Retry หรือสร้าง Session ใหม่ในขณะที่ผลลัพธ์ยังไม่แน่ชัด
5. ตรวจว่า Queue เปลี่ยนเป็น done, ไฟล์ MP4 ถูกซิงก์เข้ามาใน project `renders/` และเปิดดูภาพ/เสียงได้จริง
6. เปิด Generation Manifest และเทียบ input SHA-256, output SHA-256/ขนาดไฟล์, Shot/Take, revision, recipe, GPU และ seed กับไฟล์ที่ได้จริง
7. บันทึกเวลารวม, เวลาดาวน์โหลดโมเดล (ถ้ามี), เวลาประมวลผล, GPU ที่ได้จริง และข้อผิดพลาดที่พบ

## 5. ทดสอบ Upscale (L4 เท่านั้น)

1. ใช้ Take ที่สร้างสำเร็จและมี MP4 อยู่จริง
2. เปิด Runtime L4 และตรวจ Worker ready ก่อน
3. กด **อัปสเกล 2×** กับ Take ต้นฉบับ
4. ตรวจว่าเป็น job ใหม่ มี parent generation ชี้กลับไปยัง Take ต้นฉบับ และ input hash ตรงกับ MP4 ต้นฉบับ
5. ตรวจ output MP4 และ manifest ของ upscale ว่าระบุ RelayVSR, scale 2× และ output hash ตรงกับไฟล์จริง

## 6. ทดสอบ Cancellation และ Restart Recovery

ทำเฉพาะเมื่อมีเวลาทดสอบและยอมรับการสูญเสียเวลาประมวลผลได้ ห้ามใช้กับงาน production ที่มีค่าใช้จ่าย/เวลาสูง

### Cancellation

- ทดสอบ cancel งานที่ queued: ต้องยกเลิกทันทีโดยไม่สร้าง request
- ทดสอบ cancel งาน running: ต้องเกิด `cancel.json`, UI แสดง `cancel_requested` และรอ Worker ส่ง `result.json` เป็น `cancelled`
- บันทึกว่า ComfyUI `/interrupt` เป็น cooperative; ไม่รับประกัน hard kill GPU node ทันที

### Restart recovery

- ทดสอบกรณีงานยังไม่ publish `request.json`: เมื่อ Worker ใหม่พร้อม งานสามารถ rebind ไป Worker ใหม่ได้โดยคง job identity
- ทดสอบกรณี publish request/claim แล้วแต่ไม่มี result receipt: ระบบต้อง mark failed พร้อมเตือนผลลัพธ์ไม่แน่นอน และต้องไม่ dispatch ซ้ำอัตโนมัติ
- ตรวจโฟลเดอร์ Drive ของ Worker เดิมก่อน Retry ทุกครั้ง เพื่อป้องกัน duplicate render

## 7. หลักฐานที่ต้องแนบเพื่อเสนอรับรอง

- [ ] วันที่/เวลาและ timezone ของการทดสอบ
- [ ] OS และเวอร์ชันแอป/commit SHA
- [ ] Session ID และ Worker ID (ไม่แนบ credentials)
- [ ] GPU ที่ `detect_gpu()` ตรวจพบจริง พร้อมภาพหน้าจอ Colab Runtime
- [ ] ภาพสถานะ Worker ready ในแอป
- [ ] Queue job ID และ request/result receipt ที่ลบข้อมูลลับแล้ว
- [ ] MP4 output ที่เปิดเล่นและตรวจภาพ/เสียงได้
- [ ] Generation manifest พร้อม input/output SHA-256 ที่ตรงกับไฟล์จริง
- [ ] ผล cancellation/restart recovery (ถ้าทดสอบ) และ Drive folder ของ Worker เดิม/ใหม่
- [ ] สรุป PASS/FAIL ต่อ acceptance criteria และ known limitations

## 8. เกณฑ์ผ่าน Integration

- Worker ที่เชื่อมอยู่เป็น Session เดียวกับ Notebook ที่ดาวน์โหลด
- GPU profile ที่รายงานตรงกับ Colab Runtime จริง
- งานหนึ่งรายการเดินทางครบ Board → Queue → Drive request → Worker/ComfyUI → result receipt → local MP4 → Generation Manifest
- Output เปิดเล่นได้จริงและ hash/metadata ใน manifest ตรงกับไฟล์
- ไม่มีการส่งงานซ้ำโดยอัตโนมัติเมื่อผลลัพธ์เดิมไม่แน่ชัด
- ไม่มี secret ใน project, notebook ที่แชร์, logs หรือ Git

**Phase 3 ยังไม่ผ่าน** จนกว่าจะมีหลักฐาน integration จริงอย่างน้อยหนึ่ง H3 render บน Colab GPU ที่ผู้ใช้อนุมัติ พร้อม manifest ที่ตรวจ hash กับไฟล์ output ได้
