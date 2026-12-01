# AI Film Studio — แผนพัฒนาและเกณฑ์ตรวจรับ

> เอกสารตั้งต้นสำหรับพัฒนาต่อยอดจาก DWB Colab Kit โดยคงความสามารถเดิมและรักษา upstream ไว้

- Repository: `TheerasakPing/dwb-aistudio-colabkit`
- Upstream: `sphakanin/dwb-aistudio-colabkit`
- Branch พัฒนา: `dev`
- Baseline: `main` (ต้นฉบับที่ Fork มา)
- สถานะ ณ 2026-11-28: Phase 0 และ Phase 1 ผ่านเกณฑ์ตรวจรับ; Phase 2 implementation ผ่าน local regression 188/188 และ cross-platform CI 6/6 jobs (run `46150433505`); real-browser E2E ผ่าน (Chromium 148 / Playwright 1.60)

## 1. เป้าหมายผลิตภัณฑ์

พัฒนา Kit ให้เป็น AI Film Studio สำหรับสร้างหนังสั้นตั้งแต่แนวคิดจนถึงไฟล์วิดีโอ โดยเน้น workflow ที่ตรวจสอบย้อนกลับได้:

1. พัฒนาแนวคิด เรื่องย่อ บท และโครงสร้างฉาก
2. แตกบทเป็น Scene / Shot พร้อมระยะเวลา มุมกล้อง การเคลื่อนไหว และเสียง
3. จัดการ Character, Location, Prop และ Style reference พร้อมตรวจความต่อเนื่อง
4. สร้างและตรวจ First Frame / ภาพอ้างอิง ก่อนส่งไปสร้างวิดีโอ
5. ส่งงานไปยัง backend ที่รองรับ เช่น Google Colab / ComfyUI / ผู้ให้บริการที่เพิ่มภายหลัง ผ่าน adapter
6. จัดการคิว งานเรนเดอร์ เทค เวอร์ชัน และผลลัพธ์
7. ตรวจทาน เลือกเทค ตัดต่อ รวมเสียง และส่งออก
8. เก็บประวัติ การอนุมัติ และ manifest เพื่อทำซ้ำหรือย้ายเครื่องได้

## 2. หลักการที่ห้ามละเมิด

- **รักษา upstream:** ห้ามแก้ไข `main` โดยตรง การพัฒนาทั้งหมดทำบน branch แยก
- **ไม่ทำ mock data:** UI ต้องแสดงข้อมูลจริงจาก project store / backend หรือระบุ empty state อย่างชัดเจน
- **ไม่ทำลาย workflow เดิม:** ต้องรักษา Board, CLI, history, H3 prompt compiler, Live Queue/Worker, RelayVSR และ review/cut
- **Local-first:** บท ภาพ และข้อมูลโปรเจกต์อยู่ในเครื่องเป็นหลัก การเชื่อมบริการภายนอกต้องระบุชัดและให้ผู้ใช้เป็นผู้อนุมัติ
- **ผู้ใช้เป็นผู้อนุมัติ:** ห้ามกดรับแผน เลือกเทค หรือเริ่ม GPU job แทนผู้ใช้โดยไม่มีคำสั่ง
- **ตรวจสอบได้:** ทุกการเปลี่ยนข้อมูลต้องมี revision/version และบันทึกประวัติ
- **ปลอดภัย:** ห้าม commit API key, token, cookie, credential หรือข้อมูลส่วนบุคคลลง Git
- **ภาษา:** รองรับภาษาไทยและอังกฤษ โดย UI ภาษาไทยต้องอ่านง่ายและไม่ตัดข้อความ

## 3. สถานะฐานโค้ดจากการตรวจ Repository

### โครงสร้างที่พบใน `main`

- Python: `app.py`, `board.py`, `dwb.py`, `graph.py`, `history.py`
- งานเรนเดอร์: `live_queue.py`, `live_recipe.py`, `live_worker.py`, `relay.py`, `review_cut.py`, `ffmpeg_setup.py`
- Frontend: `web/index.html`, JavaScript และ CSS ใน `web/`
- ตัวอย่าง: `examples/second-verse`, `examples/yuna`
- เอกสาร: `README.md`, `README_TH.md`, `AGENTS.md`, `H3_PROMPT_TH.md`
- Dependencies ที่ระบุใน `requirements.txt`: Pillow และ `jsonschema[format]`
- ภาพตัวอย่างและประวัติ revision ถูกเก็บอยู่ใน repository

### ช่องว่างที่ต้องตรวจ/เติม

- ยังไม่พบชุด automated tests ใน tree ที่ตรวจ
- ยังไม่พบ workflow CI ใน `.github/workflows`
- ต้องตรวจ runtime behavior และ dependency ของ Colab แยกจากการอ่าน source
- ต้องทำ threat review ของการเปิด local web server, file path, upload/import และ process execution
- ต้องกำหนด data schema/versioning และ backup/restore contract ก่อนเพิ่มโครงสร้างข้อมูลใหญ่

## 4. Roadmap และเกณฑ์ตรวจรับ

### Phase 0 — Baseline และความปลอดภัย

- [ ] เก็บ baseline commit SHA ของ `main` และยืนยันว่า `dev` แตกจาก `main`
- [ ] ทำ inventory routes, CLI commands, project schema, render pipeline และ external dependencies
- [ ] ตรวจ syntax Python ทุกโมดูล
- [ ] ตรวจ JavaScript syntax และ asset references
- [ ] ตรวจ secrets, path traversal, command injection, unsafe file handling และ local server binding
- [ ] สร้าง smoke tests สำหรับเปิด app, โหลดตัวอย่าง, อ่าน board/graph/history และ CLI
- [ ] บันทึก known issues โดยแนบคำสั่งและผลลัพธ์จริง

**ผ่านเมื่อ:** baseline ทำซ้ำได้, ไม่มีการแก้ `main`, smoke tests มีหลักฐาน และไม่มี secret รั่ว

### Phase 1 — Product foundation

- [ ] กำหนด project manifest และ schema version
- [ ] กำหนด entities: Project, Scene, Shot, Character, Location, Prop, Asset, Generation, Take, Review
- [ ] ออกแบบ migration ที่ย้อนกลับ/สำรองข้อมูลได้
- [ ] กำหนด asset registry และ metadata โดยไม่ย้าย/เขียนทับไฟล์ต้นฉบับโดยพลการ
- [ ] กำหนด event/history model ที่ติดตาม revision ได้
- [ ] เพิ่ม validation และ error messages ภาษาไทย

**ผ่านเมื่อ:** สร้าง/เปิด/สำรอง/กู้คืนโปรเจกต์ตัวอย่างได้ และข้อมูลเดิมไม่สูญหาย

### Phase 2 — Story & Pre-production

แผนละเอียด: [Phase 2 Story Workspace & Pre-production Studio](PHASE2_STORY_WORKSPACE_TH.md)

- [x] P2.0 Story Workspace PRD, data contract และ backward-compatibility design
- [x] P2.1 Story Bible model, Draft 2020-12 schema และ relationship validator
- [x] P2.2 Scene breakdown และ Shot list เชื่อมด้วย stable IDs
- [x] P2.3 Fountain outline parser และ lossless import/export
- [x] P2.4 Character, Location, Prop และ Wardrobe bibles
- [x] P2.5 Read-only rule-based continuity checker
- [x] P2.6 Storyboard/Shot board เชื่อม script ↔ scene ↔ shot พร้อม local Animatic และ optional scratch audio
- [x] P2.7 PDF/CSV/Storyboard export package
- [x] P2.8 AI Story Assistant แบบ proposal/diff และ human approval

**ผ่านเมื่อ:** สร้างเรื่องตัวอย่างภาษาไทย แตกเป็น scene/shot จัดการ character/location/prop/wardrobe ตรวจ continuity สร้าง Animatic และ export จากข้อมูลจริงได้
สถานะ: Implementation ผ่าน Local regression, CI matrix และ real-browser E2E (Chromium / Playwright); การเรียก AI จริงต้องตั้งค่า credentials เอง

### Phase 3 — Asset & Generation workflow

รายละเอียดและหลักฐาน: [Phase 3 Production Engine](PHASE3_PRODUCTION_ENGINE_TH.md)

- [x] Asset browser พร้อมค้นหา/กรอง/preview และ metadata จาก Asset Registry จริง (รวม orphan/missing/hash mismatch)
- [x] Prompt builder แยก positive, negative, camera, motion, dialogue และ sound
- [x] Reference graph แยกภาพที่ส่งเข้าโมเดลกับภาพที่ใช้เป็น continuity context
- [x] Provider adapter interface เพื่อแยก UI ออกจาก backend (offline contract tests)
- [x] คง H3/Colab pipeline เดิมเป็น adapter แรก (legacy request compatibility; live GPU run pending)
- [ ] เพิ่ม adapter อื่นเฉพาะเมื่อมี integration test และเอกสารข้อจำกัด
- [x] Queue: manual retry สำหรับ failed job โดยตรวจ input hash และเก็บ retry lineage
- [x] Queue: cooperative running cancellation handshake, safe pre-publication dispatch lease และ concurrency limit แบบกำหนดค่าได้
- [x] Queue: render timeout 3,600 วินาที และ restart recovery แบบไม่ dispatch ซ้ำเมื่อผลลัพธ์เดิมยังไม่แน่ชัด
- [x] บันทึก generation parameters, model/version, seed (ถ้ามี), input asset hashes และ output (immutable manifest)
- [x] เปิดดู Generation Manifest และ Take Lineage จากหน้าประวัติเทค (แสดงเฉพาะ manifest ที่มีอยู่จริง)

**ผ่านเมื่อ:** รันงานทดสอบจริงผ่าน adapter อย่างน้อยหนึ่งตัว มีสถานะคิวและผลลัพธ์ตรงกับไฟล์จริง

### Phase 4 — Review, Edit & Delivery

- [x] Take comparison และเลือก take ต่อ shot (เทียบต้นฉบับ/2× และเลือก Generation ต่อ Shot)
- [x] Review notes และสถานะตรวจต่อเทค (pending/approved/rejected) พร้อม Approval Gate บังคับก่อน Final Export
- [x] Timeline trim รายช็อต: กำหนด In/Out point, ตรวจช่วงเวลา, ปรับ sequence identity และบันทึกใน Export Manifest
- [x] Timeline Editor: drag reorder, ปุ่มขึ้น/ลง, Split, per-segment trim, Undo/Redo และ Browser E2E
- [x] Timeline Editor: Split Clip และ Cut/Crossfade transition; รักษาคู่ Transition เดิมเมื่อ reorder
- [x] Audio multi-track: Dialogue/Ambience/Music, Gain/Offset/Trim และ asset library
- [x] Audio track, dialogue, ambience, music และระดับเสียง
- [x] FFmpeg export presets: preview, social vertical, landscape master
- [x] ตรวจ missing media, duration, frame rate, resolution และ audio sync ก่อน export
- [x] Export manifest สำหรับ Review Cut พร้อมรายการ source take/generation, SHA-256, ขนาดไฟล์ และ media metadata
- [x] Export manifest ระบุ profile และ encoding settings สำหรับ Preview/Social Vertical/Landscape Master
- [x] Export manifest สำหรับ audio tracks พร้อม SHA-256 และ mix settings

**ผ่านเมื่อ:** รวมคลิปจริงได้ตรงลำดับ เสียง sync และ manifest สอดคล้องกับไฟล์ส่งออก

### Phase 6 — UX, Reliability & Release

- [x] 6.1 Runtime Diagnostics & Actionable Errors — diagnostics and safe logs; full suite now 292/292
- [x] 6.2 Accessibility — keyboard, reduced motion, axe/Chromium E2E; manual VoiceOver/NVDA remains a human sign-off
- [x] 6.3 Thai / English Localization — static/runtime keys, dynamic Story/Scene/Animatic/Proposal labels and bilingual browser E2E
- [x] 6.4 Performance & Security — pip-audit, npm audit, Bandit and small/medium/large-stress profiling
- [x] 6.5 Backup / Migration — local real-example lifecycle tests; cross-platform CI still pending
- [~] 6.6 Production Release — docs/changelog/recovery guide prepared; final CI and human sign-offs pending

**Phase 6.1 — Runtime Diagnostics & Actionable Errors**
- [x] Read-only `/api/diagnostics` ตรวจ runtime/workspace/FFmpeg/loopback โดยไม่เปิดเผย path หรือ secrets
- [x] Server-side request/error logging ไม่บันทึก payload และ generic HTTP 500 ไม่เผย internal details
- [x] Full regression 292/292 บน Python 3.11 และ 3.12; diagnostics performance profile 7 iterations
- รายละเอียด: [Phase 6.1 Diagnostics](PHASE6_1_DIAGNOSTICS_TH.md)

**Phase 6.2 — Accessibility**
- [x] Skip links, focus targets, accessible landmarks และ global reduced-motion
- [x] axe-core WCAG 2.2 AA/best-practice scan ผ่าน Project Library, Board fit view และ dialogs
- [x] Browser E2E 16/16; visible Board targets ≥24 CSS px ที่ normal zoom; mobile overflow ผ่าน
- [ ] Manual VoiceOver/NVDA screen-reader review ก่อน release
- รายละเอียด: [Phase 6.2 Accessibility](PHASE6_2_ACCESSIBILITY_TH.md)

**Phase 6.3 — Thai / English Localization**
- [x] Static HTML/runtime translation keys ครบทั้งสองภาษา รวม dynamic Story/Scene/Animatic/Proposal/Asset Registry labels และ keys ที่เพิ่มผ่าน Object.assign()
- [x] Story, Bible, Continuity, Screenplay, Storyboard, Assistant, Export, Agent Review, Asset Browser, Cut, Backup และ Live UI
- [x] Locale persistence, document title, dynamic labels, UTF-8/mojibake scan และ desktop/mobile E2E
- รายละเอียด: [Phase 6.3 Localization](PHASE6_3_LOCALIZATION_TH.md)

**Phase 6.4 — Performance & Security**
- [x] pip-audit: 0 known vulnerabilities; npm audit: 0 vulnerabilities; Bandit: 0 medium/high findings
- [x] Security contract tests 8/8; no secrets/payload logging; loopback/path/archive/process safeguards
- [x] Performance profiles: 1-shot small, 6-shot medium, 120-shot synthetic large stress workload
- รายละเอียด: [Phase 6.4 Performance & Security](PHASE6_4_PERFORMANCE_SECURITY_TH.md)

**Phase 6.5 — Backup / Migration / Upgrade**
- [x] Backup verify/restore and manifest migration plan/apply/rollback lifecycle tests
- [x] Full regression 292/292 on Python 3.11 and 3.12; clean virtualenv installs verified
- [ ] Final GitHub Actions OS/Python matrix on pushed commit
- รายละเอียด: [Phase 6.5 Backup & Migration](PHASE6_5_BACKUP_MIGRATION_TH.md)

**Phase 6.6 — Production Release**
- [x] Changelog, installation/recovery guide, evidence reports and release checklist
- [ ] Final CI matrix, manual screen-reader and Thai proofread sign-off
- [ ] User approval before merge/tag/release; no release tag has been created
- รายละเอียด: [Phase 6.6 Production Release](PHASE6_6_PRODUCTION_RELEASE_TH.md)

**ผ่านเมื่อ:** final CI matrix passes, human accessibility/language sign-offs are recorded, and the user approves the release. Real Colab GPU acceptance remains a separate Phase 3 gate.

## Phase 5 — AI Director & Multi-Agent

- [x] Agent Task Contract v1: role/task allow-list, revision + input SHA-256, scoped evidence และ read-only capability
- [x] Persistent SQLite Task Store, bounded lifecycle, stale revision guard และ explicit dispatch
- [x] Continuity Reviewer เชื่อม continuity engine จริง
- [x] Media QC ตรวจ Generation Manifest, file path, SHA-256 และ byte size
- [x] Agent Report Viewer, human-review acknowledgement และ hash-chained Audit Trail
- [x] HTTP API + UI integration + regression/security tests

รายละเอียด: [Phase 5 AI Director & Multi-Agent](PHASE5_AI_DIRECTOR_MULTI_AGENT_TH.md) และ [Phase 5.1 Contract](PHASE5_1_AGENT_TASK_CONTRACT_TH.md)

## 5. ลำดับงานที่แนะนำ

1. ปิด Phase 0 ก่อน ห้ามรีบเพิ่มฟีเจอร์โดยยังไม่รู้ baseline
2. ทำ Phase 1 แบบ backward-compatible
3. ทำ Story/Pre-production โดย reuse Board และ CLI ที่มี
4. ทำ provider adapter โดยคง H3/Colab เป็นเส้นทางเดิม
5. จึงเพิ่ม timeline/export และ polish UX
6. ทุก Phase ต้องมี test evidence และ reviewer sign-off

## 6. Definition of Done

งานหนึ่งจะถือว่าเสร็จเมื่อครบทุกข้อ:

- [ ] ระบุ requirement และ acceptance criteria
- [ ] แก้บน branch ที่ถูกต้อง ไม่แตะ `main`
- [ ] ไม่มี mock data หรือ placeholder ที่แสดงเป็นข้อมูลจริง
- [ ] มี automated test หรือขั้นตอน manual test ที่ทำซ้ำได้
- [ ] แนบผลคำสั่งทดสอบ/ภาพหน้าจอ/ไฟล์ผลลัพธ์ตามชนิดงาน
- [ ] ตรวจ regression ของ Board, CLI, history และ render pipeline ที่เกี่ยวข้อง
- [ ] อัปเดตเอกสารไทยและอังกฤษเมื่อพฤติกรรมผู้ใช้เปลี่ยน
- [ ] สรุปไฟล์ที่เปลี่ยน ความเสี่ยง และ known limitations
- [ ] Commit พร้อมข้อความที่สื่อความหมาย และไม่ push จนกว่าจะตรวจ diff

## 7. บันทึกการตัดสินใจ

- เริ่มจากการต่อยอด repository เดิม ไม่ rewrite ใหม่โดยไม่มีผลวิเคราะห์รองรับ
- `main` ใช้เป็น upstream snapshot; `dev` เป็น integration branch
- ไม่กำหนดผู้ให้บริการ AI เพิ่มโดยไม่มีหลักฐานเรื่อง API, license, cost และ runtime
- ไม่อ้างว่าทดสอบ Colab/GPU ผ่านจากการตรวจ source เพียงอย่างเดียว

## 8. Checklist รอบถัดไป

- [ ] ตรวจ source ของ app/server และ frontend เพื่อทำ data-flow map
- [ ] อ่าน CLI command surface และ schema จริง
- [ ] สร้าง baseline test plan และรัน static checks
- [ ] สรุปความเสี่ยง/บั๊กที่พบ พร้อม severity และวิธีทำซ้ำ
- [ ] เสนอ Phase 0 implementation เป็น PR แยกจาก roadmap


## Phase 4.5 — Split Clip
- [x] Non-destructive split เป็น Timeline segments ที่อ้างอิง Generation เดิม
- [x] Segment-aware sequence identity และ Export Manifest v2
- [ ] Browser E2E interaction และการจัดการ Segment แบบเต็มรูปแบบ
- [ ] Transition / multi-track / undo-redo


## Phase 4.6 — Transition Engine
- [x] Cut / Crossfade-Dissolve พร้อมภาพและเสียง
- [x] Transition-aware Sequence Key และ Export Manifest
- [ ] Browser E2E และ real-time transition preview
- [ ] Transition presets เพิ่มเติม


## Phase 4.7 — Timeline Editor Improvements (Increment 1)
- [x] Split Clip ณ ตำแหน่งเวลา In/Out ที่ผู้ใช้ระบุ (ไม่แก้ไฟล์ต้นฉบับ)
- [x] ปรับ In/Out แยกแต่ละ Segment หลัง Split
- [x] ลากและเลื่อน Segment หลัง Split; เปลี่ยนลำดับแล้วเริ่ม Transition ใหม่เป็น Cut เพื่อป้องกันรอยต่อผิดคู่
- [x] Undo/Redo สำหรับ Split, Segment Trim และ Segment Reorder (จำกัดประวัติ 100 ขั้น)
- [ ] Browser E2E บนการโต้ตอบจริง และ preview ระหว่างลาก
- [ ] Transition remapping แบบรักษาคู่เดิมเมื่อ reorder


## Phase 4.8 — Export Approval Gate & Timeline Pair Safety
- [x] Final Export ต้องได้รับ Review approved จากทุก Source Generation
- [x] Preview ยังทำได้ก่อนอนุมัติ เพื่อรองรับการตรวจแก้
- [x] Reorder รักษา Transition เฉพาะคู่ Segment เดิมที่ยังติดกัน
- [x] Unit + Chromium E2E สำหรับ Approval/Timeline behavior
- [x] Audio Multi-track implementation, FFmpeg integration, Chromium E2E และ CI (Phase 4.10)

## Phase 4.9 — Export Profiles
- [x] Preview 720p/24, Social Vertical 1080×1920/30, Landscape Master 1080p/24
- [x] Profile-specific Sequence Key และ Export Manifest
- [x] FFmpeg + ffprobe integration test ครบทั้ง 3 profiles
- [x] Export Profiles และ Media Validation

## Phase 4.10 — Audio Multi-track — ตรวจรับผ่าน
- [x] Audio Asset Registry, ตรวจไฟล์ด้วย ffprobe และ SHA-256 content-addressed
- [x] Dialogue / Ambience / Music พร้อม Gain, Offset และ Trim
- [x] FFmpeg Audio Mix และ Export Manifest สำหรับทุก Audio Track
- [x] Local FFmpeg integration + Python regression tests
- [x] Chromium Browser E2E (11 assertions) และ GitHub Actions Run #63 (completed/success)
