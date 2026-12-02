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

## Latest browser audit evidence (2026-12-02)

- Workflow run #111 tested commit `8153bab495af905ac741f11be5ccc53386d34361`.
- Project Library English page: axe scan reported 41 passes and zero violations; the English UI scan found zero visible Thai text nodes.
- The run then failed because Chromium resolved `#canvas[role="region"]` but considered it not visible. The later Board/dialog/mobile scans did not run, and the backup/restore browser E2E step was skipped.
- Commit `d054899f407a200d0b549e578d8db27ff6ec9bca` adds explicit grid row sizing for the non-home workspace.
- Commit `dc8936e0088bc6be208161cfc58a8607614e3fda` improves the browser test to wait for a non-zero visible Board layout and report computed layout diagnostics if it fails.
- These follow-up commits have not yet received a same-HEAD successful browser CI result.

## Known limitations

- ยังไม่ได้รับรอง WCAG 2.2 AA ทั้งระบบ
- ยังไม่มี screen-reader audit, automated axe scan หรือการทดสอบ keyboard interaction ด้วย browser จริงใน environment นี้
- Dynamic controls ที่สร้างจาก JavaScript ต้องผ่าน audit แยกตาม workflow
