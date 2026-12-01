# Phase 6.3 — Thai / English Application-wide Localization

สถานะ: **AUTOMATED COVERAGE VERIFIED**

## สิ่งที่ส่งมอบ
- Locale controller กลางใน `web/locale.js` รองรับ `th` และ `en`
- Language selector จำค่าผ่าน `localStorage:dwb-ui-language`; fallback เป็นภาษาไทยเมื่อไม่มีค่า/อ่าน storage ไม่ได้
- เปลี่ยน `html[lang]`, document title, labels, placeholders, tooltips และ accessible names ตาม locale
- ส่ง `localechange` event ให้ Dashboard, Board, Live, Drive, Review Cut และ dynamic UI อัปเดตข้อความ
- ครอบคลุม Project Library, Board, Story Overview, Story Bible, Continuity, Fountain/Screenplay, Storyboard, Story Assistant, Export, Agent Review, Asset Browser, Cut, Backup และ Live dialogs
- แปล empty states, action labels, validation/status text, Story/Scene forms, Story proposal workflow, Animatic, Asset Registry, history และ Agent collaboration dynamic labels ผ่าน locale dictionary
- ไม่แปล project title, screenplay, user content หรือข้อมูลที่ผู้ใช้สร้าง

## หลักฐานทดสอบ
- Static HTML keys และ runtime translation keys ต้องมีครบทั้งภาษาไทย/อังกฤษ รวม key ที่เพิ่มผ่าน `Object.assign()`
- Locale persistence หลัง reload และ document title ไม่ซ้ำ: PASS
- Chromium E2E ตรวจ major workspaces ภาษาไทยและอังกฤษ: PASS
- Cut/Backup/Live dialogs สลับตามภาษาที่เลือก: PASS
- Browser E2E รวม **16/16 PASS**; full regression **292/292 PASS** บน Python 3.11 และ 3.12
- UTF-8 scan ใน `web/` ไม่พบ replacement character หรือ mojibake pattern
- Mobile Project Library/Board ไม่มี horizontal overflow

## ขอบเขตและข้อจำกัด
- Automated coverage ยืนยัน key completeness และ rendered UI ใน workflow ที่ระบุ แต่ไม่ใช่การรับรองโดยนักแปลมืออาชีพ
- ควรมี human proofreading รอบสุดท้ายสำหรับถ้อยคำเชิงภาพยนตร์/ศัพท์เฉพาะก่อนเผยแพร่
- ชื่อโปรเจกต์และเนื้อหาที่ผู้ใช้เขียนคงเดิม ไม่ถูกแปลอัตโนมัติ
