# แผนแม่บท AI Film Studio
> เอกสารกำหนดขอบเขตผลิตภัณฑ์ รายการฟีเจอร์ แผนพัฒนา สถาปัตยกรรม และเกณฑ์ตรวจรับ
> Repository: TheerasakPing/dwb-aistudio-colabkit | Branch: dev | สถานะเอกสาร: Draft ที่ใช้เป็นแผนดำเนินงาน
> หลักการ: Local-first, evidence-driven, preserve upstream, no fake product data, human approval at critical steps

## 1. วิสัยทัศน์ผลิตภัณฑ์
พัฒนา DWB Colab Kit ให้เป็น AI Film Studio ที่พาผู้ใช้จากแนวคิดเรื่องไปสู่บทภาพยนตร์
Storyboard การผลิตวิดีโอ การตรวจ continuity การตัดต่อ และการส่งออก โดยเก็บข้อมูลและควบคุม
กระบวนการไว้ในเครื่องผู้ใช้ รองรับ AI backend หลายชนิด และตรวจสอบย้อนกลับได้ทุกขั้นตอน

## 2. ขอบเขตและกติกาการพัฒนา
- พัฒนาใน fork `TheerasakPing/dwb-aistudio-colabkit` บน branch `dev` เท่านั้น
- `main` เป็น baseline ห้ามแก้โดยตรง; ไม่ push หรือแก้ upstream
- รักษาความเข้ากันได้กับข้อมูลโปรเจกต์เดิม และต้องมี migration/backup ก่อนเปลี่ยน schema
- ห้ามสร้าง mock data ในฟีเจอร์ production; test doubles ใช้ได้เฉพาะการทดสอบที่แยกชัดเจน
- ห้ามสั่งใช้ GPU, ส่งงานภายนอก, ลบ/เขียนทับไฟล์ หรือเลือก Take แทนผู้ใช้โดยไม่มีการยืนยัน
- ทุกงานต้องมี checklist, test evidence, reviewer pass และบันทึกผลจริง
- แยกสถานะ: Planned / In Progress / Implemented / Verified / Deferred
- การมี UI หรือโค้ดไม่ถือว่า Verified จนกว่าจะมีหลักฐานทดสอบ

## 3. สถานะเริ่มต้นที่ยืนยันได้
- GitHub compare ล่าสุด: `dev` นำ `main` 26 commits, behind 0; `main` ไม่เปลี่ยน
- Phase 0 เพิ่ม regression tests 6 รายการ และ offline CI matrix 3 OS × Python 3.11/3.12
- Workflow run 46127535709 ผ่าน 6/6 jobs
- แต่ละ job ผ่าน compile, unittest และ JavaScript syntax checks
- ยังไม่มีหลักฐานยืนยัน GPU/Colab end-to-end หรือ full production render
- Audit เป็น static review ไม่ใช่ security certification

## 4. Feature Inventory — ความสามารถเดิมที่ต้องรักษา
สถานะในรายการนี้หมายถึงพบจาก README/Source baseline; ต้องทำ runtime verification แยกต่างหาก

### 4.1 Project & Workspace
- [ ] Project Library, create, rename, edit story, search, sort
- [ ] Archive / restore project และตัวอย่าง
- [ ] Workspace path selection และเปิด workspace เดิม
- [ ] Project data, assets, history และ renders อยู่ในโครงสร้างเดียวกัน
- [ ] Backup/restore โฟลเดอร์โปรเจกต์โดยไม่ทำข้อมูลสูญหาย

### 4.2 Storyboard & Board Editor
- [ ] Infinite/pannable board, zoom, fit-to-board และ drag cards
- [ ] Shot cards, shot order strip และ navigation
- [ ] Scene/shot text, prompt, duration, aspect ratio และ first frame
- [ ] Character/location/reference cards
- [ ] Reference graph: production links และ continuity links
- [ ] Raw prompt/reference preview และ JSON inspection/copy
- [ ] Board revision conflict notification

### 4.3 Story Revision & Approval
- [ ] Revision history และดูเนื้อหาเวอร์ชันเก่า
- [ ] Restore old revision as a new revision
- [ ] Plan review: request changes / approve
- [ ] Revision guard และ project lock
- [ ] History recovery หลัง process interruption

### 4.4 H3 Prompt & Production
- [ ] H3 input compiler และ h3_inputs.json
- [ ] Prompt, first frame, ordered references และ dialogue/audio directions
- [ ] Live Colab notebook generation และ session identity
- [ ] Drive folder mapping และ synchronization status
- [ ] L4 generation / T4 preview workflow
- [ ] Live worker, queue, enqueue/dequeue และ one-take execution
- [ ] Result discovery, take metadata, seed/input inspection
- [ ] Upscale 2× ผ่าน RelayVSR และ original/upscaled comparison
- [ ] Take selection per shot

### 4.5 Review, Assembly & Agent Interop
- [ ] Preview video/audio และ review cut
- [ ] FFmpeg/ffprobe availability, install and checksum verification
- [ ] Assemble clips in shot order; store renders and cuts
- [ ] AGENTS.md / CLI workflow for coding agents
- [ ] Localhost web server, local workspace and browser UI

### 4.6 Existing Security / Integrity Controls
- [x] Bind server to 127.0.0.1
- [x] Project path containment and request body limit
- [x] JSON content-type validation
- [x] Revision guard and project lock
- [x] Image metadata stripping and SHA-256 asset addressing
- [ ] Colab input hash / output containment
- [ ] FFmpeg archive checksum validation
- [x] Origin/Host/CSRF policy and direct CLI compatibility verification

## 5. Feature Inventory — ฟีเจอร์ใหม่ที่จะเพิ่ม
รายการนี้เป็นเป้าหมายผลิตภัณฑ์ ไม่ได้อ้างว่ามี implementation แล้ว

### 5.1 Pre-production Studio
- [ ] Story workspace, logline, synopsis, treatment
- [ ] Screenplay editor with screenplay formatting
- [ ] Scene breakdown, shot breakdown, script-to-shot linking
- [ ] Character bible: appearance, wardrobe, voice, traits, reference images
- [ ] Location bible, prop registry, visual style guide
- [ ] Storyboard generation assistance and script import/export
- [ ] Production notes and creative brief

### 5.2 Production Engine
- [ ] Provider adapter interface; retain H3/Colab as first adapter
- [ ] Backend capability registry and model/version tracking
- [ ] Prompt builder with camera, motion, dialogue, sound and negative constraints
- [ ] Queue 2.0: priority, cancel, retry, timeout, concurrency limits
- [ ] Worker health, lease/heartbeat, stale-job detection and crash recovery
- [ ] Generation manifest: provider, model, prompt, references, seed, parameters, timestamps
- [ ] Multi-backend routing with explicit user policy and cost/quality constraints
- [ ] Asset browser and generation-to-source traceability

### 5.3 AI Director & Multi-Agent
- [ ] Director/orchestrator agent with explicit task plan
- [ ] Writer, script supervisor, character designer, art director
- [ ] Storyboard artist, cinematographer, prompt engineer
- [ ] Production manager, continuity supervisor, QC reviewer
- [ ] Editor assistant and sound designer
- [ ] Agent permissions, scoped tools, task receipts and audit trail
- [ ] Human approval gates for external generation, destructive changes and final selection
- [ ] Agent output must cite project assets/revisions; no fabricated project state

### 5.4 Continuity & Quality Control
- [ ] Character identity/appearance and wardrobe consistency checks
- [ ] Location, props, lighting, time-of-day and screen-direction checks
- [ ] Shot-to-shot motion and narrative continuity review
- [ ] Video integrity, resolution, frame rate and audio sync checks
- [ ] Dialogue, subtitle and sound consistency review
- [ ] QC report with severity, frame/time references and reviewer decision
- [ ] Automated checks are advisory; user can accept/reject with recorded rationale

### 5.5 Editing & Post-production
- [ ] Timeline editor with video/audio tracks
- [ ] Shot trim, split, reorder, transition and sequence management
- [ ] Dialogue, ambience, music and SFX tracks
- [ ] Subtitle/caption authoring and timing
- [ ] Color/look metadata and preview render
- [ ] Final render profiles: 16:9, 9:16, 1:1 and custom
- [ ] Audio loudness and stream validation
- [ ] Export manifest, versioned master and archive

### 5.6 Project Intelligence & UX
- [ ] Project manifest, schema versioning and migration tooling
- [ ] Asset registry, deduplication and integrity scanner
- [ ] Backup/restore wizard and recovery diagnostics
- [ ] Event history, revision diff and generation traceability
- [ ] Resource/worker/provider monitoring and diagnostic bundle
- [ ] Thai/English localization, dark/light theme and accessibility
- [ ] Dashboard, queue/agent activity, progress and notification center
- [ ] Keyboard shortcuts, responsive layout and guided workflow
- [ ] Clear empty/error states based on real data only

## 6. Roadmap และ Exit Criteria

### Phase 0 — Reliability, Security & Test Foundation (ผ่านเกณฑ์ Offline CI · 2026-11-28)
- [x] Static baseline audit
- [x] ComfyUI worker deadline/timeout guard
- [x] FFmpeg/ffprobe subprocess timeout
- [x] Six offline regression tests
- [x] CI matrix: Ubuntu/Windows/macOS × Python 3.11/3.12
- [x] P0.2 Local HTTP integration/security tests
- [x] P0.3 History/project recovery tests
- [x] P0.4 Queue/Drive synchronization race tests
- [x] P0.5 File import security tests — hardened 32 MiB byte limit, still-image validation, metadata stripping and symlink checks (local 12/12; CI run 46137053247 verified 78/78 per job)
- [x] P0.6 Offline E2E smoke test
- [x] Originless POST policy: explicit `X-DWB-Client: local-cli` marker; browser same-origin enforced
- [x] Final offline suite: 40/40 local tests and 6/6 cross-platform CI jobs
Exit: PASS — offline tests, CI evidence and limitations documented. GPU/Colab/render certification remains outside Phase 0.

### Phase 1 — Product Foundation (ผ่านเกณฑ์ Exit Criteria · 2026-11-28)
- [x] P1.0 Baseline data-model audit จาก legacy examples 2 โปรเจกต์
- [x] P1.1 Project Manifest v1 contract และ JSON Schema draft
- [x] P1.2 Read-only Project Inspector และ schema contract checks (CI 6/6 passed)
- [x] P1.3 Safe manifest migration, dry-run, backup และ rollback (CI 6/6 passed; 67 tests)
- [x] P1.4 Asset Registry และ integrity report (CI run 46137816143 verified 100/100 per job)
- [x] P1.5 Backup / Restore service, CLI, HTTP API and dashboard wizard (CI run 46139427940: 6/6 jobs, 110 tests per job)
- [x] P1.6 Manifest JSON Schema validator integration (CI run 46140039001: 6/6 jobs, 116 tests per job)
เอกสาร: [Phase 1 Completion Checklist](PHASE1_COMPLETION_CHECKLIST_TH.md) · [Phase 1 Product Foundation](PHASE1_PRODUCT_FOUNDATION_TH.md) · [Phase 1.5 Backup / Restore](PHASE1_5_BACKUP_RESTORE_TH.md) · [Phase 1.6 JSON Schema Validation](PHASE1_6_JSON_SCHEMA_VALIDATION_TH.md) · [Phase 0.5 Image Import Security](PHASE0_5_IMAGE_IMPORT_SECURITY_TH.md)
Exit: PASS — legacy examples remain compatible; migration dry-run/apply/verify/rollback and backup/restore round trip verified; CI run 46140408856 passed 6/6 jobs (116 tests/job). Visual browser E2E and packaged-app resource validation are deferred follow-ups, not Phase 1 exit blockers.

### Phase 2 — Story & Pre-production
- [x] P2.0 Story Workspace PRD, data contract and backward-compatible architecture
- [x] P2.1 Story Bible model, schema and relationship validator
- [x] P2.2 Scene breakdown and Shot linking
- [x] P2.3 Fountain screenplay parser/editor
- [x] P2.4 Character/Location/Prop/Wardrobe bibles
- [x] P2.5 Continuity rules engine
- [x] P2.6 Storyboard workflow
- [x] P2.7 Export packages
- [x] P2.8 AI Story Assistant with human approval
เอกสาร: [Phase 2 Story Workspace & Pre-production](PHASE2_STORY_WORKSPACE_TH.md) · [Storyboard & Animatic](PHASE2_6_STORYBOARD_TH.md) · [Export Package](PHASE2_7_EXPORT_TH.md) · [AI Story Assistant](PHASE2_8_STORY_ASSISTANT_TH.md)
Exit: Implementation PASS — local integrated suite 188/188 and cross-platform GitHub Actions run `46150433505` passed 6/6 jobs (188 tests/job) on Windows/macOS/Ubuntu with Python 3.11/3.12. Real FFmpeg 9.0.2 Animatic E2E passed with silent and AAC-audio output. Real-browser visual E2E passed (Chromium 148 / Playwright 1.60); real AI calls still require user-supplied credentials.

### Phase 3 — Production Engine
- [x] Provider adapter contract (offline contract tests)
- [x] H3 adapter compatibility (legacy request contract; live GPU run pending)
- [ ] Queue 2.0, cancellation, retry and recovery
- [x] Generation manifest and take lineage (hash-pinned, idempotent)
เอกสาร: [Phase 3 Production Engine](PHASE3_PRODUCTION_ENGINE_TH.md)
Exit: jobs survive restart, results map to exact inputs, and existing H3 workflow remains usable.

### Phase 4 — Review, Edit & Delivery
- [x] Take review, take selection, comparison and Review Cut timeline
- [x] Trim, reorder, split, Cut/Crossfade, Undo/Redo and Export Approval Gate
- [x] Audio/multitrack, export profiles, media validation and profile manifests
Exit: project produces a validated final master with approved source takes and reproducible manifests.

### Phase 5 — AI Director & Multi-Agent
- [x] Agent Task Contract v1: role/task allow-list, revision + input SHA-256 pinning, scoped evidence and read-only capabilities (Phase 5.1)
- [x] Scoped permissions and human-review requirement for reports; no autonomous mutation/render/provider execution in Phase 5.1
- [x] Orchestrator, persistent task store, bounded task lifecycle and revision-pinned dispatch
- [x] Continuity Reviewer and Media QC Reviewer using real project data
- [x] Agent Report Viewer, human-review acknowledgement and hash-chained audit trail
Exit: local bounded agent tasks complete with revision-pinned evidence, human review and no unauthorized side effects. See [Phase 5 acceptance report](PHASE5_AI_DIRECTOR_MULTI_AGENT_TH.md).

### Phase 6 — Production Release
- [x] UX/localization implementation and automated Thai/English browser coverage
- [x] Performance profiling for small/medium/large-stress workloads on macOS ARM64
- [x] Dependency/static security audits and documented local threat model
- [x] Backup/restore and migration/rollback lifecycle tests on real bundled examples
- [x] Release notes, changelog, installation and recovery guide
- [ ] Final GitHub Actions matrix on pushed candidate (Ubuntu/Windows/macOS × Python 3.11/3.12; 6 jobs)
- [ ] Manual VoiceOver/NVDA and Thai terminology sign-off
- [ ] User approval before merge/tag/release
Exit: final CI matrix passes, human accessibility/language sign-offs are recorded, and the user approves release. Real Colab GPU render remains a separate Phase 3 gate.

## 7. Architecture Principles
- Local-first application; local project files are the source of truth.
- Keep UI, domain logic, provider adapters, queue/worker and persistence separated.
- Treat generated media as immutable assets; revisions point to assets by stable IDs/hashes.
- Every generation is reproducible to the extent supported by provider metadata.
- External providers are adapters, not hard-coded assumptions in core domain logic.
- Jobs use explicit states, idempotency keys, leases and recoverable transitions.
- Never store secrets in project files, logs, notebooks or Git.
- Migrations are versioned, backed up, tested and reversible where practical.
- Preserve existing user data and legacy workflows until migration is proven.

## 8. Quality Gates & Evidence
For every task:
1. Read the actual implementation and map callers/routes/data contracts.
2. Write a checklist and define expected behavior before changing code.
3. Add focused regression tests; tests must not require GPU/network unless explicitly marked.
4. Run unit, integration, compile and frontend syntax checks.
5. Run relevant E2E smoke test and inspect logs/artifacts.
6. Perform independent review for security, compatibility and unintended scope.
7. Record exact commit, command, environment, result and known limitations.
8. Commit only on `dev`; inspect diff and working tree before push.

## 9. Immediate Execution Backlog
- [x] Verify clone and branch state on Mac Data drive
- [x] Inspect `app.py` request handler, routing, origin/host and body parsing
- [x] Inspect `board.py`, `history.py`, `dwb.py`, `live_queue.py`, `drive_picker.py`
- [x] Build ephemeral localhost integration test harness
- [x] Test missing/allowed/denied Origin without breaking direct CLI clients
- [x] Test Host validation, content type, malformed JSON and body-size boundary
- [x] Test path containment and revision conflict behavior
- [x] Verify bind address is loopback only
- [x] Add project/history recovery tests using temporary directories
- [x] Add queue race/idempotency tests with controlled fakes
- [x] P0.5 Harden image import byte/pixel limits, animation rejection and target symlink checks
- [x] Run local tests and inspect CI logs for Phases 0.2–0.6, including Origin marker hardening
- [x] Add workspace-scoped backup HTTP API and dashboard wizard (9 HTTP/static UI tests; CI run 46139427940 passed 6/6)
- [x] Integrate Draft 2020-12 Manifest validator + FormatChecker (local 116/116; CI pending)
- [x] Update this document with evidence and status

## 10. Current Evidence Log
| Date | Evidence | Result | Scope |
|---|---|---|---|
| 2026-11-28 | GitHub Actions run 46127535709 | 6/6 jobs success | Compile, 6 regression tests, JS syntax |
| 2026-11-28 | main...dev compare | ahead 17, behind 0 | `main` unchanged; `dev` only |
| 2026-11-28 | CI run 46129751758 | 6/6 jobs success; 20 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; compile + JS syntax |
| 2026-11-28 | CI run 46129955999 | 6/6 jobs success; 25 tests passed in every job | History recovery added; Python 3.11/3.12 × three OS |
| 2026-11-28 | CI run 46130394916 | 6/6 jobs success; 31 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; compile + JS syntax |
| 2026-11-28 | CI run 46130687884 | 6/6 jobs success; 38 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; image import security |
| 2026-11-28 | CI run 46130913961 | 6/6 jobs success; 39 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; offline E2E |
| 2026-11-28 | CI run 46131231741 | 6/6 jobs success; 40 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; Origin marker + E2E |
| 2026-11-28 | Local Mac M4 run | 40/40 tests passed; compile + JS syntax passed | Python 3.12.16 + Pillow 12.3.0; Origin marker + offline E2E |
| 2026-11-28 | CI run 46132107950 | 6/6 jobs success; 54 tests passed in every job | Project Inspector + manifest schema; Python 3.11/3.12 × three OS |
| 2026-11-28 | Phase 1 local inspector | 54/54 tests passed; compile + JS syntax passed | Python 3.12.16; project inspector + manifest contract tests |
| 2026-11-28 | CI run 46132818175 | 6/6 jobs success; 66 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; migration backup/rollback |
| 2026-11-28 | CI run 46132972254 | 6/6 jobs success; 67 tests passed in every job | Python 3.11/3.12 × macOS/Windows/Ubuntu; migration security |
| 2026-11-28 | Phase 1.3 migration local | 67/67 tests passed; compile + JS syntax passed | Python 3.12.16; backup metadata path containment |
| 2026-11-28 | Phase 1.4 local | 73/73 tests passed; compile + JS syntax passed | Python 3.12.16; read-only asset registry |
| 2026-11-28 | Phase 0.5 local hardening | 78/78 tests passed; compile + JS syntax passed | macOS ARM64, Python 3.9.6 + Pillow 11.3.0 |
| 2026-11-28 | CI run 46137053247 | 6/6 jobs success; 78 tests passed in every job | commit 96f10ec; Windows/macOS/Ubuntu × Python 3.11/3.12 |
| 2026-11-28 | Phase 1.5 service/CLI CI run 46137816143 | 6/6 jobs success; 100 tests passed in every job | commit 4c7e063; Windows/macOS/Ubuntu × Python 3.11/3.12 |
| 2026-11-28 | Phase 1.5 API/UI CI run 46139427940 | 6/6 jobs success; 110 tests passed in every job | commit 0de3929; Windows/macOS/Ubuntu × Python 3.11/3.12 |
| 2026-11-28 | Phase 1.6 schema CI run 46140039001 | 6/6 jobs success; 116 tests passed in every job | commit a63cf67; Windows/macOS/Ubuntu × Python 3.11/3.12 |

## 11. Explicitly Deferred
- GPU/Colab full render certification until dedicated environment test.
- Automatic cloud sync or mandatory login; local-first remains default.
- Fully autonomous agents performing destructive or billable actions.
- Full nonlinear editor replacement until production engine and media model stabilize.
- Claims of model/provider support without a working adapter and integration evidence.

## 12. Definition of Done
A feature is Done only when its behavior is implemented, tests pass, security and compatibility review pass,
documentation is updated, evidence is recorded, and the change is committed on `dev`.
A feature marked Verified must include the exact test command/run and observed result.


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

### Phase 4.10 — Audio Multi-track — ตรวจรับผ่าน
- เพิ่ม Audio Asset Registry แบบ SHA-256, Dialogue/Ambience/Music, Gain/Offset/Trim, FFmpeg mix และ Manifest
- หลักฐาน: Python regression 247/247, FFmpeg integration PASS, Chromium Browser E2E 11 assertions PASS, GitHub Actions Run #63 completed/success (commit `9658a735`)
- ข้อจำกัด: Upload จำกัด 20 MiB ต่อไฟล์; การทดสอบนี้ไม่ใช่ Colab GPU render
