# Baseline Audit — AI Film Studio

วันที่ตรวจ: 2026-11-28  
Repository: `TheerasakPing/dwb-aistudio-colabkit`  
Branch: `dev`  
ขอบเขต: ตรวจ source code จาก GitHub แบบ static review เท่านั้น ยังไม่ได้ clone/run บนเครื่องจริงหรือเรียก Google Colab/GPU

## 1. ผลตรวจเบื้องต้น

| หัวข้อ | ผลจากการอ่าน source | สถานะ |
|---|---|---|
| Local web server | bind เฉพาะ `127.0.0.1` | ผ่านในระดับ source |
| Project path | จำกัด group เป็น projects/examples และตรวจ resolved path | ผ่านในระดับ source |
| Asset integrity | ใช้ SHA-256 เป็นชื่อไฟล์และตรวจ hash ใน validation | ผ่านในระดับ source |
| Edit concurrency | มี OS-level project lock และ revision check | ผ่านในระดับ source |
| History | append-only revision และ recovery marker | ต้องทดสอบ crash recovery |
| Colab input integrity | ตรวจ hash ของ input assets ก่อน render | ผ่านในระดับ source |
| FFmpeg download | pin URL, ขนาด และ SHA-256 ก่อนติดตั้ง; เลือกอ่านเฉพาะ executable ที่กำหนดจาก ZIP | ผ่านในระดับ source |
| Automated tests | ไม่พบ test suite ใน repository tree ที่ตรวจ | ยังไม่มีหลักฐาน |
| CI | ไม่พบ `.github/workflows` ใน tree ที่ตรวจ | ยังไม่มีหลักฐาน |
| Runtime / GPU | ไม่ได้ execute | ยังไม่ตรวจ |

## 2. Findings ที่ควรแก้ก่อนขยายฟีเจอร์

### AUD-001 — ComfyUI polling ไม่มี deadline

- Severity: **Medium**
- ไฟล์: `live_worker.py`
- จุดอ้างอิง: `run_graph()` บริเวณบรรทัด 127–142
- หลักฐาน: ส่ง prompt แล้ววน `while True`; เมื่อ history ยังไม่มี record จะ sleep 3 วินาทีแล้ววนต่อ โดยไม่มี wall-clock deadline หรือ cancellation check
- ผลกระทบ: งานที่ ComfyUI ค้างหรือไม่ส่ง history อาจทำให้ worker รอไม่สิ้นสุด และไม่คืนสถานะล้มเหลวให้ queue ตามเวลาที่คาด
- แนวทางแก้:
  1. เพิ่ม timeout ต่อ job ที่กำหนดได้ใน recipe/config
  2. ตรวจ worker stop/cancel ระหว่าง polling
  3. แยก transient network error กับ terminal render error
  4. เมื่อ timeout ให้บันทึก receipt ที่ระบุสาเหตุและ prompt ID
- Acceptance: จำลอง endpoint ที่ไม่คืน history แล้ว worker ต้องจบด้วย timeout ภายในเวลาที่กำหนด พร้อม receipt ที่อ่านได้

### AUD-002 — FFmpeg/ffprobe subprocess ไม่มี timeout

- Severity: **Medium**
- ไฟล์: `review_cut.py`
- จุดอ้างอิง: `run()` บรรทัด 44–49
- หลักฐาน: `subprocess.run(...)` ไม่กำหนด `timeout`
- ผลกระทบ: การ probe หรือ encode ที่ติดค้างอาจทำให้การรวมคลิปไม่คืนผล และ UI รอคำขอ
- แนวทางแก้: เพิ่ม timeout ที่เหมาะสมแยก probe/encode, เก็บ stderr แบบจำกัด, จัดการ TimeoutExpired และ cleanup temporary directory อย่างชัดเจน
- Acceptance: ทดสอบด้วย fake executable ที่ค้าง และยืนยันว่าได้ error ที่ชัดเจนพร้อม cleanup

### AUD-003 — Local POST ยอมรับคำขอที่ไม่มี Origin

- Severity: **Low / Hardening**
- ไฟล์: `app.py`
- จุดอ้างอิง: `Handler.dispatch()` บรรทัด 180–196
- หลักฐาน: เงื่อนไข Origin ยอมรับค่า `None` และตรวจ Host เป็น localhost พร้อมกำหนด Content-Type เป็น JSON
- บริบท: การ bind เฉพาะ loopback และตรวจ Host ช่วยลดความเสี่ยงอยู่แล้ว; JSON content type ทำให้ browser cross-origin ปกติต้องผ่าน preflight
- แนวทางแก้: ระบุ policy ให้ชัดว่า endpoint ใดต้องรองรับ non-browser client; สำหรับ browser mutation ให้บังคับ Origin ที่ตรงกับ origin ของแอป หรือใช้ CSRF token แบบ local session โดยไม่ทำให้ CLI ที่ตั้งใจรองรับเสีย
- Acceptance: ทดสอบ same-origin, foreign Origin, Origin null/absent และ direct CLI request ให้ผลตาม policy ที่ประกาศ

### AUD-004 — ไม่มี automated regression suite ที่ตรวจพบ

- Severity: **Medium**
- ขอบเขต: repository tree ที่ตรวจไม่พบ test directory หรือ workflow CI
- ผลกระทบ: การแก้ Board/CLI/history/queue มีโอกาสทำ regression โดยไม่มี gate อัตโนมัติ
- แนวทางแก้: เริ่มจาก unittest ของ pure functions และ temporary-directory fixtures; เพิ่ม smoke test เปิด server/โหลดตัวอย่าง/แก้ revision/restore/pack โดยไม่เรียก GPU; แยก GPU integration test เป็น manual/opt-in
- Acceptance: คำสั่ง test ทำงานได้จาก clean environment และ CI แสดงผลจริง ไม่ใช้ mock แทน integration ที่อ้างว่าผ่าน

## 3. จุดแข็งที่ควรรักษา

- Server bind ที่ `127.0.0.1` ไม่เปิดรับ LAN โดยปริยาย
- จำกัด project group เป็น `projects` และ `examples`; มี path containment check
- POST จำกัดขนาด request และบังคับ JSON content type
- ใช้ revision/version guard ป้องกันการเขียนทับกระดานฉบับใหม่
- มี project lock ระหว่าง CLI และ web server
- ภาพนำเข้า normalize orientation และล้าง metadata ก่อนเก็บ
- Asset content-addressed ด้วย SHA-256
- Colab worker ตรวจ hash input และจำกัด output ให้อยู่ใต้ ComfyUI output directory
- FFmpeg Windows build ตรวจขนาดและ SHA-256 ก่อนใช้งาน

## 4. ขอบเขตที่ยังไม่ได้ยืนยัน

รายการต่อไปนี้ห้ามถือว่าผ่านจนกว่าจะรันทดสอบจริง:

- Python syntax/import บน Python 3.11+ และ dependency installation
- Board UI ใน Chrome/Edge และการทำงานบน macOS
- การทำงานพร้อมกันระหว่าง browser กับ CLI
- การกู้คืนเมื่อ process ถูก kill ระหว่าง commit/history write
- Drive sync race, reconnect, duplicate worker และ stale claim
- Colab L4/T4 setup, model download, H3 render และ RelayVSR
- FFmpeg installation/export บน Windows และ macOS
- ความถูกต้องของ audio sync, frame rate, aspect ratio และ output manifest

## 5. Phase 0 Test Plan

### P0-A — Static checks
- [ ] Python compile check ทุกไฟล์ `.py`
- [ ] ตรวจ JavaScript syntax ทุกไฟล์ `.js`
- [ ] ตรวจ import graph และ dependency list
- [ ] ตรวจ secret / token / credential patterns
- [ ] ตรวจ URL, model revision, checksum และ license references

### P0-B — Local smoke
- [ ] ติดตั้งจาก clean virtual environment
- [ ] เปิด `python app.py --workspace <temp-workspace> --port <free-port>`
- [ ] โหลด catalog และเปิด example board
- [ ] อ่าน graph, raw H3 inputs และ history
- [ ] เพิ่ม/แก้/ย้าย shot และยืนยัน version increment
- [ ] ทดสอบ stale version ต้องถูกปฏิเสธ
- [ ] restore revision และตรวจข้อมูลกลับมาตรง
- [ ] pack reviewed project และตรวจ ZIP contents

### P0-C — Safety / failure tests
- [ ] foreign Host และ foreign Origin ถูกปฏิเสธ
- [ ] request body เกิน 32 MiB ถูกปฏิเสธ
- [ ] path traversal และ symlink escape ถูกปฏิเสธ
- [ ] invalid base64/image ถูกปฏิเสธโดยไม่ทำให้ state เสีย
- [ ] worker timeout/cancel และ stale claim recovery
- [ ] FFmpeg timeout และ temp cleanup

### P0-D — Regression
- [ ] Board example second-verse
- [ ] Board example yuna
- [ ] CLI `--help`, `board`, `graph`, `check-h3`, `pack`
- [ ] H3 prompt compilation และ reference ordering
- [ ] Live queue state transitions โดยไม่ส่ง GPU job จริง

## 6. ลำดับการแก้ที่แนะนำ

1. เพิ่ม timeout/cancellation ใน worker polling และ media subprocess
2. เพิ่ม automated tests สำหรับ history, graph, project validation และ queue state
3. ทำ local smoke test แบบไม่ใช้ GPU
4. เพิ่ม CI สำหรับ static checks และ unit/smoke tests
5. จึงเริ่ม Product Foundation / schema evolution

## 7. Audit decision

**ยังไม่อนุมัติให้ rewrite หรือเปลี่ยน architecture ในรอบนี้**  
ให้คงโครงสร้างเดิมและแก้ reliability gaps แบบเล็กและตรวจสอบได้ก่อน โดยทุกการเปลี่ยนแปลงต้องมี test evidence และ regression check บน Board/CLI/History/Queue

หมายเหตุ: ข้อค้นพบทั้งหมดเป็น static findings จาก source ณ branch `dev`; ไม่ใช่ผล penetration test, runtime test หรือการรับรองความปลอดภัยของระบบ
