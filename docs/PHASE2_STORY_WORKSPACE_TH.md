# Phase 2 — Story Workspace & Pre-production Studio
สถานะเริ่มต้น: Design + implementation plan
Branch: `dev`
หลักการ: Local-first · Backward-compatible · No mock data · User approval before AI writes

## 1. เป้าหมาย
ยกระดับ DWB Colab Kit จากกระดานเตรียมช็อตให้เป็น AI Film Studio ที่จัดการงานตั้งแต่ Story Development ไปจนถึง Shot Planning และส่งต่อเข้า pipeline MiniMax H3 / Google Colab โดยใช้ข้อมูลโปรเจกต์ชุดเดียวกัน

Phase 2 จะไม่รื้อ `shots.json`, `SCRIPT.md`, `review.json` ที่มีอยู่ แต่จะต่อยอดให้เชื่อมกันอย่างมีโครงสร้างและย้อนประวัติได้

## 2. Feature Inventory — ฟีเจอร์ที่จะเพิ่ม

### 2.1 Story Workspace
- Logline, Synopsis, Genre, Theme และ Target Audience
- Story premise, central conflict และ stakes
- Three-act / custom act structure
- Story beats และ turning points
- Story notes และ research notes
- Version history ของ Story Bible

### 2.2 Screenplay Editor
- Fountain-compatible screenplay text
- Scene heading (INT./EXT., location, DAY/NIGHT)
- Action, Character Cue, Dialogue, Parenthetical และ Transition
- Page/scene/character statistics
- Scene navigation และ outline view
- Import / export Fountain (.fountain) โดยไม่ทำลาย `SCRIPT.md`
- Autosave ผ่าน project revision guard และ undo/history ที่มีอยู่

### 2.3 Scene Breakdown
- Scene ID, heading, summary, order และ act/beat links
- Location, time of day, cast, props และ wardrobe
- Scene status: planned / ready / shot / reviewed
- เชื่อมหนึ่ง Scene กับหลาย Shots
- สรุป coverage และ shot gaps ต่อ Scene

### 2.4 Character Bible
- Character ID, display name, role, age range, personality
- Motivation, goal, conflict, arc และ backstory
- Appearance, wardrobe baseline, voice และ behavior notes
- Character reference images จาก asset store
- Character relationship map (later sub-phase)

### 2.5 Location Bible
- Location ID, name, interior/exterior, description
- Geography, layout, time-of-day, weather และ lighting notes
- Location reference images และ continuity notes
- เชื่อม Scene ที่ใช้สถานที่นั้น

### 2.6 Prop & Wardrobe Bible
- Prop / wardrobe ID, name, owner/character, description
- Visual reference, color/material, state และ continuity notes
- Track state changes per Scene/Shot
- ป้องกัน prop/wardrobe หายหรือเปลี่ยนโดยไม่มีบันทึก

### 2.7 Shot Planning & Coverage
- Scene → Shot breakdown
- Shot size, angle, movement, lens, duration, aspect ratio
- Camera/action/sound fields ที่เชื่อมกับ H3 prompt
- Coverage checklist: establishing, master, medium, close-up, insert, reaction
- Mark selected take / preferred frame
- Existing graph edges and media library remain compatible

### 2.8 Continuity Assistant
- Rule-based validation ก่อนใช้ AI
- ตรวจ character/location/prop/wardrobe ที่อ้างถึงแต่ไม่มีข้อมูล
- ตรวจ Scene/Shot ที่ไม่มี location หรือ cast mapping
- ตรวจ prop/wardrobe state ที่ขัดกันระหว่าง scenes
- AI ช่วยเสนอข้อขัดแย้งพร้อมหลักฐานอ้างอิง
- ไม่แก้ story หรือ shot อัตโนมัติ ต้องให้ผู้ใช้อนุมัติ

### 2.9 Storyboard & Animatic
- Storyboard frame ต่อ Shot
- Notes, camera blocking, composition และ reference
- Sequence reorder พร้อม revision guard
- Basic animatic จากภาพนิ่ง + duration + audio scratch
- Export storyboard/contact sheet
- Animatic rendering จะทำหลัง export foundation ผ่าน

### 2.10 Export & Handoff
- Fountain screenplay
- PDF screenplay
- Scene breakdown CSV
- Character / Location / Prop bible package
- Storyboard PDF / contact sheet
- Existing H3 inputs ZIP และ reviewed package
- Export manifest พร้อม source revision และ asset checksums

### 2.11 AI Story Assistant
- Logline / synopsis alternatives
- Beat sheet suggestions
- Character arc and motivation review
- Scene objective / conflict analysis
- Dialogue polish และ screenplay coverage
- Scene-to-shot suggestions
- Continuity review
- ทุกผลลัพธ์เป็น proposal/diff; ห้ามเขียนทับต้นฉบับโดยไม่มี approval

## 3. Canonical Data Design

### Existing canonical files (preserve)
- `shots.json`: project plan, media library, shots and review inputs
- `SCRIPT.md`: screenplay/story text
- `review.json`: review state
- `history/`: append-only revisions
- `assets/`: SHA-256 addressed image assets

### New Story model (backward-compatible)
เพิ่ม optional `story` object ใน `shots.json` เพื่อให้ history, revision hash, backup/restore และ reviewed package ครอบคลุมข้อมูล Story โดยอัตโนมัติ

```json
{
  "story": {
    "version": 1,
    "logline": "",
    "synopsis": "",
    "genre": "",
    "themes": [],
    "acts": [],
    "beats": [],
    "characters": [],
    "locations": [],
    "props": [],
    "wardrobe": [],
    "scenes": []
  }
}
```

### Relationship rules
- Story Bible entities ใช้ stable IDs เช่น `CH01`, `LOC01`, `PROP01`, `WARD01`.
- Scene ใช้ `SC01`; Act/Beat ใช้ `ACT01` / `BEAT01`.
- Scene อ้างอิง `location_id`, `character_ids`, `prop_ids`, `wardrobe_ids`.
- Shot เพิ่ม optional `scene_id`; Scene-to-Shot mapping คำนวณจาก shot.scene_id เพื่อเลี่ยงข้อมูลซ้ำสองทาง.
- Story images อ้างอิงไฟล์ใน `assets/` ผ่าน content hash เดิม.
- ทุก foreign key ต้อง resolve ได้; duplicate IDs และ dangling refs เป็น validation errors.
- ไม่มี story object = legacy project; ห้ามสร้างข้อมูลสมมติหรือเขียน migration โดยอัตโนมัติ.

## 4. Technical Architecture
- Story model + validator: pure Python, no network, no GPU.
- JSON Schema: Draft 2020-12, `additionalProperties: false`, explicit version.
- Story data stays inside plan/history; existing revision guard protects concurrent edits.
- Extend `graph.library()` to expose Story Bible references without changing current shot edge semantics.
- Extend Project Inspector with story integrity checks.
- UI components remain vanilla JS/CSS to match current app architecture.
- Keep app local-only; no account/cloud requirement.
- AI integration must use provider adapters already in the project and require explicit user confirmation.

## 5. Delivery Roadmap

| Sub-phase | Scope | Exit criteria |
|---|---|---|
| P2.0 | Story Workspace PRD + data contract | Approved architecture, backward-compatibility tests |
| P2.1 | Story Bible model + schema + validator | Valid/invalid fixture tests; no legacy regression |
| P2.2 | Scene ↔ Shot mapping + breakdown UI | Scene CRUD, Shot assignment, revision guard, no dangling links, history round-trip |
| P2.3 | Fountain parser + screenplay outline | Import/export fixtures round-trip without content loss |
| P2.4 | Character / Location / Prop / Wardrobe UI | CRUD with revision guard, asset references |
| P2.5 | Continuity rules engine | Actionable findings with source paths; no auto-write |
| P2.6 | Storyboard workflow | Frame order, notes, project history and asset integrity |
| P2.7 | Export package | PDF/CSV/storyboard exports with source revision manifest |
| P2.8 | AI Story Assistant | Proposal/diff + explicit approval + audit trail |

## 6. Test Strategy
- Legacy projects without `story` remain valid and byte-identical until user edits.
- Story schema valid/invalid cases and format validation.
- Duplicate IDs, dangling scene/entity references and shot scene references rejected.
- History commit/recovery preserves Story data.
- Backup/restore round-trip preserves Story data and images.
- Concurrent update returns revision conflict; no lost update.
- Fountain parser fixtures include Thai and English text, blank lines, scene headings and dialogue.
- No live GPU, Colab, Google Drive or paid AI API required for offline tests.
- E2E browser checks before declaring UI complete.

## 7. Phase 2.0 Audit Findings
- Existing screenplay is a single `SCRIPT.md` string, with no structured screenplay AST.
- Existing `shots.json` has shot-level metadata and a media library, but no Act/Beat/Scene entities or character/location/prop bibles.
- Existing graph models media-to-shot and context edges; preserve this behavior.
- Existing history snapshots the full plan and script, making nested `story` data the least disruptive extension point.
- Existing shot validation is in `dwb.check()`; new Story validation should be a separate pure module and called from there.
- Existing board generation reads only known shot fields; extra `story` metadata will not alter the current board until a dedicated Story UI is added.

## 8. Immediate Implementation Checklist
รายงาน P2.1: [Story Bible Model v1](PHASE2_1_STORY_MODEL_TH.md)
- [x] Add `story-v1.schema.json` (Draft 2020-12)
- [x] Add `story.py` defaults, schema validator and relationship validation
- [x] Add optional `plan.story` compatibility contract
- [x] Validate Story in `dwb.check()` and Project Inspector asset accounting
- [x] Include Story image references in reviewed ZIP without polluting the shot media graph
- [x] Add regression tests for IDs, dangling references, images and legacy plans
- [x] Verify history + backup/restore round-trip
- [x] Run macOS local suite: 140/140 passed; compile + five JS checks passed
- [x] Run six cross-platform CI jobs for P2.1: 6/6 passed on commit `cd807ad`

รายงาน P2.2: [Scene Breakdown & Shot Mapping](PHASE2_2_SCENE_BREAKDOWN_TH.md)
- [x] Scene create/update/delete through revision-guarded project history
- [x] Shot ↔ Scene assignment and safe unassignment
- [x] Preserve `scene_id` when older clients update a Shot without that field
- [x] Prevent deleting Scenes referenced by Shots or Beats
- [x] Add Scene workspace UI and Shot editor selector
- [x] Run full local regression suite for P2.2: 141/141 passed; Python compile, five JS checks and diff check passed
- [x] Run six cross-platform CI jobs for P2.2: 6/6 passed, 141 tests per job (run `46143850408`)
- [ ] Browser visual E2E for Scene workspace


รายงาน P2.3: [Fountain Screenplay](PHASE2_3_FOUNTAIN_TH.md)
- [x] Lossless Fountain import/export with revision guard and original line endings
- [x] Thai/English scene outline extraction and parser fixtures
- [x] Run full local suite: 150/150 passed; cross-platform CI 6/6, 150 tests/job (run `46144529129`)
- [ ] Browser visual E2E for Fountain workspace

รายงาน P2.4: [Story Bible Entity Workspace](PHASE2_4_STORY_BIBLE_TH.md)
- [x] Character / Location / Prop / Wardrobe CRUD and content-addressed image upload
- [x] Story Overview: Logline, Synopsis, Genre, Target Audience, Premise, Central Conflict, Stakes, Themes
- [x] Act/Beat CRUD and safe reference-aware deletion
- [x] Run full local suite: 151/151 passed; cross-platform CI 6/6, 151 tests/job (run `46145038988`)
- [ ] Browser visual E2E for Story Bible workspace

รายงาน P2.5: [Continuity Rules Engine](PHASE2_5_CONTINUITY_TH.md)
- [x] Read-only findings with severity, evidence paths and actionable recommendations
- [x] No automatic mutation; API verified not to create History revisions
- [x] Run full local suite: 156/156 passed; cross-platform CI 6/6, 156 tests/job (run `46145414606`)
- [ ] Browser visual E2E for Continuity workspace

รายงาน P2.6: [Storyboard Workflow & Animatic](PHASE2_6_STORYBOARD_TH.md)
- [x] Storyboard frame order, scene grouping, notes and revision history
- [x] Add revision-pinned Animatic render, optional scratch audio and SHA-256 manifest
- [x] Generate local H.264 Animatic from actual First Frames and per-shot durations
- [x] Support optional Scratch audio with ffprobe validation
- [x] Pin Animatic to Story revision and SHA-256 manifest
- [x] Real FFmpeg 9.0.2 E2E passed on temporary legacy example: silent 16:9 and AAC-audio 9:16 MP4, each 4.0 seconds and ffprobe-verified
- [x] Mocked FFmpeg unit tests: 6/6 passed
- [x] Run six cross-platform CI jobs for the combined Phase 2 implementation: 6/6 passed, 188 tests/job (run `46150433505`)
- [ ] Browser visual E2E for Storyboard/Animatic workspace

รายงาน P2.7: [Production Export Package](PHASE2_7_EXPORT_TH.md)
- [x] Generate Thai-capable Screenplay PDF and Storyboard PDF with bundled Anuphan font
- [x] Export Scene Breakdown CSV and Storyboard CSV
- [x] Package Story Bible, Fountain, H3 inputs, BOARD, continuity, PDFs, CSV and media assets
- [x] Pin exports to current project revision and include per-file SHA-256 manifest
- [x] Verify PDF signatures, ZIP contents, asset bytes and manifest hashes locally
- [x] Run full local suite for P2.7: 158/158 passed; compile, five JS syntax checks and diff check passed
- [x] Run six cross-platform CI jobs for P2.7: 6/6 passed, 158 tests per job (run `46146688626`)
- [ ] Browser visual E2E for Export workspace


รายงาน P2.8: [Human-approved Story Assistant](PHASE2_8_STORY_ASSISTANT_TH.md)
- [x] Add Story Overview and Act/Beat CRUD with revision guard and safe delete rules
- [x] Import structured AI/manual proposals as non-mutating patches
- [x] Show before/after diff and rationale for review
- [x] Require explicit approval before committing to Story / SCRIPT
- [x] Reject stale proposals when project revision changes
- [x] Validate Story schema, foreign keys, asset hashes and project invariants before approval
- [x] Append immutable audit events for created / approved / rejected proposals
- [x] Include proposal records and audit events in project Backup/Restore
- [x] Provide prompt helper and optional OpenAI-compatible provider adapter; generation requires explicit user action and creates pending proposal only
- [x] Run six cross-platform CI jobs for P2.8: 6/6 passed, 188 tests/job (run `46150433505`)
- [ ] Browser visual E2E for Assistant review/approval UI
