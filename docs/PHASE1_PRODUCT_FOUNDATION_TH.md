# Phase 1 — Product Foundation
สถานะ: COMPLETE — Phase 1 exit criteria ผ่านการตรวจรับวันที่ 2026-11-28
วันที่เริ่ม: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev

## 1. เป้าหมาย
วางรากฐานข้อมูลโปรเจกต์ที่มีเวอร์ชันชัดเจน ตรวจสอบความถูกต้องได้ สำรอง/กู้คืนได้
และย้ายเวอร์ชันโดยไม่ทำให้โปรเจกต์เดิมเสียหาย โดยไม่เปลี่ยน canonical data เดิมในรอบแรก

## 2. Baseline Data Audit — ตรวจจากตัวอย่างจริง
ตรวจตัวอย่างใน `examples/second-verse` และ `examples/yuna` รวมถึง `dwb.py`,
`history.py`, `app.py` และการสร้าง Board/History

### 2.1 Canonical project data ที่พบ
| Path | หน้าที่ | สถานะ |
|---|---|---|
| `shots.json` | Plan: version, title, target, shots | Canonical |
| `SCRIPT.md` | บทภาพยนตร์ | Canonical |
| `review.json` | revision, status, note | Canonical |
| `history/NNNNNNNN.json` | Full revision snapshot | Canonical / append-only |
| `assets/<sha256>.png` | ภาพที่ normalize เป็น PNG และ content-addressed | Canonical |
| `.pending.json` | transaction recovery marker ระหว่าง commit | Transient |

### 2.2 Derived / regenerable files
| Path | หน้าที่ | หมายเหตุ |
|---|---|---|
| `BOARD.md` | Board view แบบ Markdown | สร้างใหม่จาก plan/script/review ได้ |
| `BOARD.html` | Board view สำหรับ browser | สร้างใหม่ได้ |
| `h3_inputs.json` | H3 compiler output | สร้างใหม่จาก plan ได้; บาง legacy project อาจไม่มี |
| `renders/` | ผลงานเรนเดอร์และ queue state | Optional; ต้องเก็บในการ backup ตาม policy |

### 2.3 Optional / legacy state
- `project.json` ถูกอ่านโดย `app.py` เพื่อดู `archived: true`; ไม่ใช่ project manifest
- `renders/live.json` ใช้เก็บ Live queue/session state เมื่อมีการผลิต
- `examples/yuna` ไม่มี `h3_inputs.json` แต่ยังมี shots, script, review, history และ assets
- `examples/second-verse` มี H3 inputs และ History 10 revisions
- ใน repository ไม่มี `projects/` ที่ถูก commit; โฟลเดอร์นี้ถูกสร้างใน workspace ตอน runtime
- `shots.json.version = 1` เป็น field เดิมของ Plan; ห้ามนำไปใช้แทน project schema version โดยไม่ทำ compatibility study

## 3. Design Decisions
1. เพิ่มไฟล์ใหม่ชื่อ `project.manifest.json`; ห้ามนำ `project.json` เดิมมาใช้แทน เพราะมี archive semantics
2. แยก `manifest_version` ออกจาก `project_schema_version` และ Plan `version`
3. Manifest เป็น metadata/index เท่านั้น; canonical project files เดิมยังคงเป็น source of truth
4. การเปิด legacy project ต้องยังทำงานได้แม้ไม่มี manifest
5. Migration ต้อง idempotent, มี dry-run, backup และ rollback
6. ห้าม rewrite history หรือเปลี่ยน revision number ระหว่างการเพิ่ม manifest
7. ไม่ลบ assets ที่ดูเหมือนไม่ถูกใช้งาน; registry phase แรกเป็น read-only report
8. Backup ต้องกู้คืนทั้ง canonical data, history, assets และ renders ตามตัวเลือกผู้ใช้
9. Restore ต้องป้องกัน Zip Slip, symlink/path escape, duplicate path และ checksum mismatch
10. ห้ามเขียนทับ project ปลายทางที่มีอยู่โดยไม่มี explicit overwrite approval

## 4. Proposed Manifest v1
JSON Schema draft อยู่ที่ `docs/schemas/project-manifest-v1.schema.json`.

ตัวอย่างโครงสร้าง:
```json
{
  "manifest_version": 1,
  "project_schema_version": 1,
  "project_id": "UUID-v4",
  "created_at": "UTC RFC3339 timestamp",
  "updated_at": "UTC RFC3339 timestamp",
  "application": {
    "id": "dwb-aistudio-colabkit"
  },
  "storage": {
    "canonical": {
      "plan": "shots.json",
      "script": "SCRIPT.md",
      "review": "review.json",
      "history": "history/",
      "assets": "assets/"
    },
    "derived": {
      "board_markdown": "BOARD.md",
      "board_html": "BOARD.html",
      "h3_inputs": "h3_inputs.json"
    }
  }
}
```

- UUID จะคงเดิมเมื่อย้าย/เปลี่ยนชื่อโฟลเดอร์
- Legacy project: สร้าง UUID ครั้งแรกใน migration; บันทึก source path และ migration time ใน migration report ไม่แต่ง timestamp เดิม
- `created_at`: ใช้ event เวลาแรกใน history หากเชื่อถือได้; หากไม่มีให้บันทึกเวลา migration และระบุ provenance
- `updated_at`: ใช้เวลาของ history event ล่าสุด ไม่ใช้ mtime เป็นหลักฐานเวลาแก้ไขเนื้อหา
- ไม่เก็บ secret, Drive credentials, API key หรือข้อมูลบัญชีใน manifest
- ไม่เก็บ asset hash ทั้งหมดใน manifest; Asset Registry เป็นส่วนแยกและสร้างใหม่ได้

## 5. Migration Plan
### P1.0 — Audit (ทำแล้ว)
- [x] อ่านโครงสร้างตัวอย่างจริง 2 โปรเจกต์
- [x] แยก canonical / derived / transient / optional files
- [x] ตรวจ archive state และ history event schema
- [x] ยืนยัน legacy project ที่ไม่มี manifest และ H3 input

### P1.1 — Manifest Contract
- [x] กำหนด manifest filename และ version fields
- [x] สร้าง JSON Schema draft v1
- [x] Review schema กับ legacy edge cases
- [x] เพิ่ม schema contract tests และ Draft 2020-12 meta-schema validation

### P1.2 — Read-only Project Inspector
- [x] ตรวจ project root และ required files
- [x] ตรวจ JSON parse และ basic contract ของ plan/review/history; Manifest ใช้ Draft 2020-12 validator + FormatChecker
- [x] ตรวจ sequence/continuity ของ history numbers
- [x] ตรวจ pending marker แบบ read-only; migration ถูก block จนกว่าจะ recover แยกต่างหาก
- [x] ตรวจ asset references, SHA-256 และ missing/orphan files
- [x] สร้าง report โดยไม่แก้ไข project

### P1.3 — Safe Manifest Migration
รายงาน: [Phase 1.3 Safe Migration](PHASE1_3_SAFE_MIGRATION_TH.md)
- [x] `plan` CLI แสดง dry-run ก่อน apply
- [x] Backup manifest-less project ก่อน apply และ verify checksum
- [x] สร้าง UUID และ Manifest v1
- [x] ไม่เปลี่ยน shots/script/review/history/assets
- [x] Migration idempotency test
- [x] Rollback เฉพาะไฟล์ manifest ที่ migration สร้าง

### P1.4 — Asset Registry
รายงาน: [Phase 1.4 Asset Registry](PHASE1_4_ASSET_REGISTRY_TH.md)
- [x] สร้าง registry จากการ scan assets และ references
- [x] แยก referenced / unreferenced / missing / hash-mismatch
- [x] Read-only report; ไม่มี cleanup action
- [x] ห้ามลบไฟล์อัตโนมัติ (cross-platform CI verified in run 46137816143)

### P1.5 — Backup / Restore
รายงาน: [Phase 1.5 Backup / Restore](PHASE1_5_BACKUP_RESTORE_TH.md) · [Phase 1.6 JSON Schema Validation](PHASE1_6_JSON_SCHEMA_VALIDATION_TH.md)
- [x] Backup format versioned (ZIP format v1)
- [x] SHA-256 checksum manifest พร้อม file size
- [x] Include canonical, history, assets และ renders ตาม policy
- [x] Verify archive ก่อน restore
- [x] Zip Slip / symlink / path traversal / duplicate / case-collision protection
- [x] Restore ลง staging directory แล้ว atomic promote
- [x] Conflict detection และ explicit overwrite confirmation; preserve previous destination
- [x] Round-trip backup/restore E2E ด้วย legacy fixture
- [x] Python API + CLI: create / verify / restore
- [x] Core service/CLI cross-platform CI: run 46137816143, 6/6 jobs, 100 tests per job
- [x] HTTP API + graphical Backup / Restore wizard; CI run 46139427940, 6/6 jobs, 110 tests per job
- [x] Cross-platform CI for latest API/UI revision: run 46139427940, 6/6 jobs, 110 tests per job
- [~] Visual browser E2E และ progress/cancel-safe UI: เลื่อนเป็น follow-up; API integration และ static UI smoke tests ผ่านแล้ว

### P1.6 — Manifest JSON Schema Validation Integration
รายงาน: [Phase 1.6 JSON Schema Validation](PHASE1_6_JSON_SCHEMA_VALIDATION_TH.md)
- [x] ใช้ Draft 2020-12 Validator ใน Project Inspector
- [x] เปิด FormatChecker สำหรับ UUID และ RFC3339 date-time
- [x] ตรวจ required fields, additionalProperties และ migration provenance
- [x] เพิ่ม dependency ลง requirements และให้ CI ติดตั้งจาก manifest เดียวกัน
- [x] เพิ่ม regression tests; local suite 116/116 ผ่าน
- [x] Cross-platform CI for this phase: run 46140039001, 6/6 jobs, 116 tests per job
- [~] Packaged-app schema resource test: เลื่อนไป Phase 6 เนื่องจาก repository นี้ยังไม่มี packaging pipeline ของ desktop app

## 6. Test Matrix / Acceptance Criteria
| Case | Expected |
|---|---|
| Legacy project without manifest | Open normally; inspector reports manifest missing |
| New project with manifest | Valid schema and stable project_id |
| Manifest migration repeated | No duplicate or changed metadata |
| History has pending marker | Inspector reports; migration blocks until explicit recovery |
| Missing asset | Report exact reference; no silent deletion |
| Hash mismatch | Fail integrity verification |
| Unreferenced asset | Report only; never auto-delete |
| Backup/restore round trip | Canonical files and hashes match |
| Malicious ZIP path | Restore rejects before writing outside staging |
| Existing destination | Restore refuses unless explicit approval |

Phase 1 exit criteria:
- Legacy sample projects remain byte-identical in canonical files after manifest migration.
- Manifest validator rejects malformed/unsupported versions with actionable errors.
- Migration dry-run and rollback are tested.
- Backup/restore round trip preserves history and assets.
- Cross-platform CI passes before release.

## 7. Immediate Next Implementation
1. [x] Read-only `project_inspector.py` and legacy fixture tests.
2. [x] Manifest v1 contract/schema draft and migration dry-run/apply/rollback.
3. [x] Build Asset Registry read-only report.
4. [x] Implement versioned backup/restore service, CLI and round-trip security tests.
5. [x] Add graphical Backup / Restore wizard (cross-platform CI verified).
6. [x] Integrate full JSON Schema validator for Manifest v1 (local 116/116; CI pending).
7. [ ] Verify visual browser E2E and packaged-app schema resource.

## 8. Non-goals for Phase 1
- No rewrite of the existing project data model.
- No migration of all example projects in-place.
- No automatic deletion or deduplication of assets.
- No cloud sync or login dependency.
- No UI redesign or AI Agent implementation in this phase.
