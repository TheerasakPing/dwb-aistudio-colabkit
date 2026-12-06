# Phase 6.2 — Keyboard Navigation & Reduced Motion

สถานะ: **Automated Chromium acceptance PASS on commit `46c7afa0dea287e89a9cb5f04246fa1f88195f8f`; manual accessibility review remains**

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

## Skip-link route preservation fix

The browser audit exposed a real routing defect: activating the Board skip link changed `location.hash` to `#canvas`, while the application uses the hash as its active project ID. This could send the app back to the Project Library during keyboard navigation.

- Commit `c76c61f`: intercept skip-link activation, focus the target and scroll it into view without mutating the project route.
- Commit `9251001`: assert both dashboard and board skip links preserve the current route.
- The latest Chromium run for this fix is pending; do not mark this acceptance item complete until the browser E2E passes on the same HEAD.

## Latest Chromium acceptance — 5 December 2026

- Workflow #297, commit `8c061016`: Chromium Accessibility E2E PASS.
- Verified: dashboard skip link receives first keyboard focus; skip link moves focus to project grid without changing the project route; reduced-motion disables smooth scrolling; Thai/English language switch and persistence work; board canvas has an accessible name; timeline dialog opens and closes with keyboard.
- axe scan ran across 31 desktop/dialog/mobile surfaces for WCAG 2.0/2.1/2.2 A/AA and best-practice rules; every scan reports `violations: []`. The final browser report has no JavaScript/browser errors. axe `incomplete` checks remain subject to human review.
- The same run completed strict English localization across 33 surfaces, including nested Story/Bible forms, Beat edit, proposal detail and AI Provider generation form, Live Colab, Drive settings, folder picker, Cut editor and Backup manager.
- Nested dialog forms now move focus into their active content and restore focus to the invoking control when dismissed.
- The CI run includes desktop Chromium plus responsive/mobile viewport checks. It does not replace native VoiceOver/NVDA testing.

Evidence: [Workflow #257](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47598735610).

## Latest exact-HEAD acceptance — Workflow #283

- Chromium Accessibility E2E: PASS.
- axe ran 36 scans; zero violations reported.
- Strict English localization audit covered 30 workspace/dialog surfaces; zero untranslated Thai UI text/attribute nodes.
- No HTTP failures or browser errors were reported.
- Manual VoiceOver/NVDA and full keyboard-only review remain outstanding.

Evidence: [Workflow #283](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47540559050).

## Latest exact-HEAD acceptance — Workflow #294

- Exact commit: `8d4830feb18f7386ad554c8eeab799b3039a9261`.
- axe: 35 scans, zero violations.
- Strict English localization: 32 surfaces, including Story proposal validation, rejection and approval feedback.
- Primary-button hover contrast regression corrected and verified.
- No HTTP failures or browser errors.

Evidence: [Workflow #294](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47598464233).

## Known limitations

- ยังไม่ได้รับรอง WCAG 2.2 AA ทั้งระบบ
- ยังไม่มี manual screen-reader review ด้วย VoiceOver/NVDA และยังไม่ได้ตรวจ keyboard-only workflow ครบทุกฟอร์ม/ทุกหน้า
- Dynamic controls ที่สร้างจาก JavaScript ต้องผ่าน audit แยกตาม workflow
