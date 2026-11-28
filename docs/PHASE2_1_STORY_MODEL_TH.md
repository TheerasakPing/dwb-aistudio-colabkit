# รายงาน Phase 2.1 — Story Bible Model v1
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.9.6, jsonschema 4.25.1
สถานะ: Local verification passed; cross-platform CI pending

## 1. Implementation
เพิ่ม Story model แบบ optional ภายใน `shots.json` โดยไม่เปลี่ยน plan version เดิม

Files:
- `docs/schemas/story-v1.schema.json` — Draft 2020-12 schema
- `story.py` — default model, schema validator, ID/reference validator, asset path collector
- `dwb.py` — validate Story during every project check; normalize project root before asset validation; reject symlinked image assets
- `project_inspector.py` — include Story image references in asset integrity accounting
- `dwb.pack()` — include Story Bible images in reviewed ZIP package
- `tests/test_story_model.py` — 24 regression/integration tests

## 2. Data contract
Story v1 fields:
- Story metadata: logline, synopsis, genre, themes
- Structure: acts, beats, scenes
- Bibles: characters, locations, props, wardrobe
- Shot linkage: optional `shot.scene_id`
- Scene links: act, location, characters, props and wardrobe
- Beat links: act and optional scene
- Prop owner and wardrobe character references
- Optional entity image references use SHA-256 content-addressed files under `assets/`

## 3. Integrity rules
- Draft 2020-12 schema; unknown fields rejected
- Stable IDs unique across all Story collections
- Act/Scene order unique; Beat order unique within each Act
- All foreign keys must resolve
- Shot scene references must resolve
- Story image must be a safe content-addressed PNG asset with matching SHA-256
- Story assets are included in Project Inspector and reviewed ZIP without polluting the existing shot media graph

## 4. Backward compatibility
- Legacy project without a `story` key remains valid and is not mutated
- `default_story()` returns an empty independent object; no demo records are inserted
- `ensure(plan)` initializes Story only when explicitly called by a future user edit flow
- Existing history snapshots already store the full plan, so Story data is preserved without a new history file
- Backup/restore uses the existing `shots.json` + `assets/` backup contract

## 5. Tests and observed results
Story-specific:
- 24/24 tests passed
- Covers empty defaults, legacy plan compatibility, schema validation, duplicate IDs/orders, dangling references, invalid/missing/hash-mismatched images, reviewed package inclusion, inspector asset accounting, history + backup/restore round-trip

Full local verification:
```bash
.venv/bin/python -m compileall -q app.py asset_registry.py board.py drive_picker.py dwb.py ffmpeg_setup.py graph.py history.py live_queue.py live_recipe.py live_worker.py project_backup.py project_inspector.py project_migration.py relay.py review_cut.py story.py tests
.venv/bin/python -m unittest discover -s tests -v
node --check web/app.js
node --check web/graph.js
node --check web/live.js
node --check web/review-cut.js
node --check web/dashboard.js
git diff --check
```
Observed:
- Full suite: 140/140 passed in 15.031 seconds
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- `git diff --check`: PASS

## 6. Scope boundary
- Story model/backend validation is implemented; no Story UI or CRUD HTTP API yet.
- Fountain parsing/editor is not part of P2.1.
- No project fixture was rewritten; tests use temporary copies of the legacy example.
- No AI generation, network, GPU or Colab required.

## 7. Next
- [ ] Commit and push P2.1 to `dev`
- [ ] Cross-platform CI: Windows/macOS/Ubuntu × Python 3.11/3.12
- [ ] P2.2 Story Workspace API and UI for Story metadata + Character/Location/Prop/Wardrobe CRUD
- [ ] Scene ↔ Shot breakdown UI with revision guard


เพิ่มเติมใน Story Overview: `target_audience`, `premise`, `central_conflict`, `stakes` เป็น optional fields ที่รองรับย้อนหลังและแก้ไขผ่าน UI ได้
