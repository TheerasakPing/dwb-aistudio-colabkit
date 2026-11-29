# Phase 6.3 — Thai / English Localization

สถานะ: IN PROGRESS — foundation และ Project Library slice implemented; complete application-wide localization is not yet claimed.

## สิ่งที่ทำใน slice นี้

- เพิ่ม `web/locale.js` เป็น locale controller กลาง รองรับ `th` และ `en`
- เพิ่มตัวเลือกภาษาใน Project Library; บันทึกค่าผ่าน `localStorage` key `dwb-ui-language` และ fallback เป็นภาษาไทยเมื่อไม่มีค่าหรือ storage ใช้งานไม่ได้
- อัปเดต `<html lang>`, document title, `data-i18n`, placeholder และ accessible labels เมื่อเปลี่ยนภาษา
- แปลข้อความหลักของ Project Library, สถานะว่าง, navigation, ปุ่มสำรอง/กู้คืน และคำศัพท์ UI ที่ใช้ร่วมกัน
- ส่ง `localechange` event ให้โมดูล UI อื่นปรับข้อความสถานะตามภาษา; Live queue labels มี mapping ภาษาอังกฤษเบื้องต้น
- ไม่แปล Story, screenplay, project title, user content หรือข้อมูลจากโปรเจกต์

## การตรวจสอบ

- `tests/test_localization_contract.py`: ตรวจ language selector, module load, locale persistence, event และ bilingual empty-state keys
- JavaScript syntax checks สำหรับ `locale.js`, `app.js`, `dashboard.js`, `live.js`, `graph.js`, `review-cut.js`
- Full regression และ cross-platform CI ต้องยืนยันกับ commit ที่รวมงานนี้ก่อนยกระดับสถานะ

## ขอบเขตที่ยังเหลือ

- แปลข้อความทุก dialog, forms, tooltips, validation errors, graph cards และ dynamic notifications
- ตรวจ UI จริงทั้งภาษาไทย/อังกฤษด้วย Chromium E2E และตรวจการตัดคำ/overflow บน desktop/mobile
- ตรวจความครบถ้วนของ accessibility labels และ plural/date/number formatting
- เพิ่ม coverage test ที่ตรวจ key usage ทั้งแอป ไม่ใช่เฉพาะ Project Library

## Acceptance gate

ห้ามปิด Phase 6.3 จนกว่าข้อความ UI ที่ผู้ใช้มองเห็นทั้งหมดจะมีคำแปลครบ, ไม่มี key ตกหล่น, locale คงอยู่หลัง reload, UI E2E ผ่านทั้งสองภาษา และ CI ของ commit ล่าสุดผ่าน
