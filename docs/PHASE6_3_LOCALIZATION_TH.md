# Phase 6.3 — Thai / English Localization

สถานะ: IN PROGRESS — 33 English UI surfaces pass strict browser audit; application-wide coverage and Thai/native review remain.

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

## Latest localization audit evidence (2026-12-02)

- The browser audit on commit `8153bab495af905ac741f11be5ccc53386d34361` switched the Project Library to English, reloaded, and confirmed the preference persisted.
- The visible Project Library English scan found zero Thai text nodes.
- The browser run stopped at the Board canvas visibility failure before checking Board, Timeline and the remaining workspaces.
- Modal audits now fail the browser run when audited English UI surfaces contain untranslated Thai text. Remaining untested forms and dynamic states are listed above.
- Commits `d054899` and `dc8936e` address the Board layout and improve diagnostics, but no full latest-HEAD browser result is available yet.

## Latest strict localization audit — 5 December 2026

- Workflow #297, commit `8c061016`: Chromium Accessibility E2E PASS; strict English localization sweep remains 28 surfaces.
- English UI scan reports zero visible Thai text nodes and Thai UI attributes on 33 audited surfaces: Project Library, Board, Timeline dialog, Story Workspace, Story Bible, Continuity, Asset Browser, Agent QC, Story Assistant, Storyboard, Screenplay/Fountain, Export, Review, Script Editor, Story metadata form, Act form, Scene form, Bible character/location/prop/wardrobe forms, Story proposal form, AI Provider generation form, Live Colab, Drive settings, Drive folder picker, Cut editor and Backup manager.
- Nested forms are audited in strict mode. User-authored review content is explicitly marked `data-user-content` and excluded from UI-string assertions; the localizer translates only exact known UI text nodes and selected UI attributes.
- Locale switch is reversible in both directions (including Story form labels and accessibility attributes) and persists after reload. JavaScript syntax checks cover `locale.js`, `app.js`, `dashboard.js`, `graph.js`, `live.js` and `review-cut.js`.
- The audit is intentionally not a blanket scan of story/script text; user-authored content must remain unchanged.

Evidence: [Workflow #257](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47598735610).

### Remaining coverage before acceptance

- Audit additional proposal review actions, additional dynamic states and remaining dialogs not covered by the current 33-surface sweep.
- Audit dynamic validation errors, toasts, notifications, tooltips, empty/loading/error states and aria-label/title/placeholder attributes across all pages.
- Review Thai terminology and line wrapping; check date/number formatting and mobile overflow.
- Complete human Thai linguistic review and screen-reader review.

## Latest verified browser evidence — Workflow #294

- Exact commit: `46c7afa0dea287e89a9cb5f04246fa1f88195f8f`.
- Strict English localization audit: 33 workspace/dialog/toast/error surfaces; every surface reported `thaiTextNodeCount: 0`.
- Chromium axe: 35 scans with zero reported violations.
- Disposable Story Beat edit, proposal detail, rejection feedback and JSON validation error states are included.
- Browser run ended with `httpFailures: []` and `browserErrors: []`.

Evidence: [Workflow #283](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47540559050).

## Latest exact-HEAD acceptance — Workflow #294

- Exact commit: `8d4830feb18f7386ad554c8eeab799b3039a9261`.
- Strict English localization audit: 32 workspace/dialog/toast/error surfaces; every surface reported `thaiTextNodeCount: 0`.
- Chromium axe: 35 scans with zero violations.
- Includes Story proposal JSON validation error and save/rejection/approval feedback.
- Primary-button hover contrast was corrected after axe identified a serious low-contrast state.
- Browser run ended with `httpFailures: []` and `browserErrors: []`.

Evidence: [Workflow #294](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47598464233).

## Acceptance gate

ห้ามปิด Phase 6.3 จนกว่าข้อความ UI ที่ผู้ใช้มองเห็นทั้งหมดจะมีคำแปลครบ, ไม่มี key ตกหล่น, locale คงอยู่หลัง reload, UI E2E ผ่านทั้งสองภาษา และ CI ของ commit ล่าสุดผ่าน
