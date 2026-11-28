# Phase 1.4 — Read-only Asset Registry
วันที่: 2026-11-28
Repository: TheerasakPing/dwb-aistudio-colabkit
Branch: dev
Environment: macOS ARM64, Python 3.12.16, Pillow 12.3.0
สถานะ: Implemented and locally verified; cross-platform CI pending

## 1. Implementation
- เพิ่ม `asset_registry.py` CLI
- ขยาย `project_inspector.py` ให้คืน per-asset entries
- ไม่สร้างไฟล์ registry ใน project และไม่แก้ไข/ลบ Asset
- แยกการอ้างอิงจาก current plan และ history

Per-asset fields:
- path, SHA-256, size_bytes, exists
- referenced_current, referenced_history
- status: referenced / orphaned / missing / hash_mismatch / invalid_name / symlink / unreadable

## 2. CLI
```bash
python asset_registry.py <project-path> --pretty
```
Output เป็น JSON ทาง stdout; exit code 0 เมื่อ Project Inspector ไม่มี error

## 3. Legacy example results
| Project | Files | Referenced | Current refs | History refs | Missing | Orphan | Hash mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|
| examples/yuna | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| examples/second-verse | 13 | 13 | 10 | 13 | 0 | 0 | 0 |

ทั้งสองตัวอย่างยังไม่มี Manifest และยังคงเป็น legacy project; Registry ไม่ได้สร้าง Manifest หรือแก้ไขไฟล์

## 4. Tests
6 tests:
- Per-asset current/history reference details
- All 13 second-verse assets listed
- Orphan asset reported without deletion
- Missing asset represented as missing entry
- Hash mismatch represented per asset
- Read-only behavior; no manifest created

## 5. Commands / Results
```bash
../.venv/bin/python -m unittest discover -s tests -p 'test_asset_registry.py' -v
../.venv/bin/python asset_registry.py examples/yuna --pretty
../.venv/bin/python asset_registry.py examples/second-verse --pretty
../.venv/bin/python -m compileall -q asset_registry.py project_inspector.py tests
../.venv/bin/python -m unittest discover -s tests -v
```

Observed:
- Asset Registry tests: 6 passed
- Full suite: 73 passed in 10.708 seconds
- Python compile: PASS
- Five JavaScript syntax checks: PASS
- Exit code: 0

## 6. Limitations
- Cross-platform CI for this Asset Registry change is pending.
- Registry is a read-only report, not a persistent database/index.
- No automatic cleanup, deduplication or deletion is provided.
- Hash verification reads the actual file content; large asset libraries may take time.

## 7. Next
- [ ] Cross-platform CI for the Asset Registry change
- [ ] General Backup / Restore format with checksum manifest
- [ ] Restore staging, path traversal protection and round-trip tests
