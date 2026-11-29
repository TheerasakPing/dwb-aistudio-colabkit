# Phase 6.2 — Keyboard Navigation & Reduced Motion

สถานะ: **Implemented — static/HTTP accessibility smoke checks passed**

## สิ่งที่ส่งมอบ

- เพิ่ม Skip Link แยกตามหน้าคลังโปรเจกต์และหน้ากระดาน เพื่อข้าม navigation ซ้ำ
- เพิ่ม focus target ที่ Project Grid และ Canvas; Canvas ระบุเป็น region พร้อม accessible name
- เพิ่ม focus outline สำหรับ target ที่ถูกข้ามไป
- รองรับ `prefers-reduced-motion: reduce` ระดับ global โดยลด animation/transition และปิด smooth scrolling
- คง responsive breakpoints เดิม ไม่เปลี่ยน workflow ของ pointer/touch

## การทดสอบ

- `tests.test_http_integration.LocalHTTPIntegrationTests.test_workspace_pages_expose_keyboard_skip_links_and_landmarks` PASS
- `node --check web/app.js` PASS
- `node --check web/dashboard.js` PASS
- `git diff --check` PASS

## Known limitations

- ยังไม่ได้รับรอง WCAG 2.2 AA ทั้งระบบ
- ยังไม่มี screen-reader audit, automated axe scan หรือการทดสอบ keyboard interaction ด้วย browser จริงใน environment นี้
- Dynamic controls ที่สร้างจาก JavaScript ต้องผ่าน audit แยกตาม workflow
