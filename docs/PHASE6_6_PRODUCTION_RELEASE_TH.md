# Phase 6.6 — Production Release Preparation

สถานะ: **RELEASE CANDIDATE PREPARED — waiting for final CI and human sign-off**

## สิ่งที่เตรียมไว้
- `CHANGELOG.md` แบบ Unreleased-first; ไม่สร้าง version tag ซ้ำกับ upstream
- คู่มือติดตั้ง/กู้คืนภาษาไทย: `INSTALLATION_RECOVERY_TH.md`
- Phase 6.1–6.5 reports พร้อม test evidence, performance reports และ security limitations
- CI workflow สำหรับ push บน `main`, `dev`, `feature/**`; PR เข้า `main`; และ manual dispatch
- CI ครอบคลุม Python 3.11/3.12 × Ubuntu/Windows/macOS, Chromium E2E และ dependency/static security audit
- Branch ทำงานแยก: `feature/phase6-completion`; ห้ามแก้ `main` โดยตรง

## Release checklist
- [x] Local regression 292/292 บน Python 3.11 และ 3.12
- [x] Browser E2E 16/16 บน Chromium
- [x] axe automated accessibility checks ผ่านใน Project Library, Board fit view และ dialogs
- [x] pip-audit, npm audit และ Bandit local audit ผ่าน
- [x] Backup/Restore และ Migration/Rollback lifecycle tests ผ่าน
- [x] Performance baseline small/medium/large-stress พร้อม raw JSON
- [x] Changelog และ installation/recovery guide
- [ ] Push branch และรอ GitHub Actions matrix 6/6 + Browser E2E + Security Audit ของ commit สุดท้าย
- [ ] ตรวจผล CI และแก้ failure ทุกตัวก่อนขอ review
- [ ] Manual VoiceOver/NVDA screen-reader sign-off
- [ ] Human review ถ้อยคำภาษาไทย/ศัพท์ภาพยนตร์ก่อน release
- [ ] ผู้ใช้อนุมัติ release version/tag และการ merge หลังเห็นหลักฐานทั้งหมด

## Release boundaries
- ไม่มี signed native installer/notarization ใน repository นี้; distribution ปัจจุบันเป็น Python local-server source workflow
- ไม่สร้าง GitHub Release หรือ tag อัตโนมัติ; ต้องได้รับอนุมัติจากผู้ใช้
- Real Colab GPU render เป็น Phase 3 gate แยก ไม่ถูกอ้างว่าผ่านใน Phase 6
- ไม่ทำการ migrate หรือเขียนทับ workspace ส่วนตัวของผู้ใช้ระหว่าง release preparation
