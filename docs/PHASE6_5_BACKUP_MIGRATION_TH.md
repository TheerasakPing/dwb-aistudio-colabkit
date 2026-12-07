# Phase 6.5 — Backup, Restore, Migration & Upgrade Safety

Repository: TheerasakPing/dwb-aistudio-colabkit  
Branch: `dev`  
สถานะ: **Browser E2E and cross-platform regression PASS; native migration/upgrade acceptance remains**

## Implemented foundation

### Versioned project backup

`project_backup.py` provides create, inspect/verify and restore operations. The HTTP API and dashboard wizard support creating, listing, verifying, downloading and restoring backups as a new isolated project.

Backup coverage includes canonical project files, history, assets and optional renders. The manifest records per-file size and SHA-256. A pending transaction blocks backup rather than capturing an ambiguous state.

### Restore safety
- Restore now performs a conservative recovery check before starting a new restore. If a process died after moving the old destination aside but before promoting the staging directory, exactly one sibling `.replaced-*` directory is restored to the original destination.
- If multiple previous-destination candidates exist, recovery stops without changing files and requires manual review; it never guesses which copy is authoritative.
- An orphaned staging directory is preserved for inspection rather than silently deleted during recovery.


- Verify archive format, manifest, file sizes and SHA-256 checksums before promotion.
- Reject path traversal, absolute paths, Windows ADS/reserved names, duplicate/case-colliding paths, file/directory collisions, symlinks and special files.
- Restore into a sibling staging directory and promote atomically.
- Never overwrite an existing destination unless an explicit overwrite option is supplied to the service/CLI.
- Preserve the replaced destination as a sibling recovery folder instead of deleting it automatically.
- A failed verification must not modify the existing destination.

### Manifest migration

`project_migration.py` provides a read-only migration plan, backup-first apply, backup verification and guarded rollback.

- Dry-run does not create identifiers or write files.
- Migration backs up and checksum-verifies the project before writing only `project.manifest.json`.
- Canonical project files remain unchanged.
- Symlinks, unsafe project trees and pending transactions block migration.
- Rollback removes only the exact manifest whose SHA-256 matches the migration metadata; modified manifests or backups block rollback.

## Existing automated evidence

- `tests/test_project_backup.py`: backup/restore round-trip, renders policy, pending transaction, symlink rejection, checksum tampering, malicious ZIP paths, duplicate/colliding entries, explicit overwrite and preservation of the previous destination.
- `tests/test_backup_http.py`: create/list/verify/download/restore API, renders policy, identity metadata and dashboard wizard delivery.
- `tests/test_project_migration.py`: dry-run no-write behavior, backup-first migration, canonical-file preservation, rollback and tamper/symlink/pending-transaction rejection.
- `tests/browser/backup_restore_e2e.cjs`: real browser workflow creates a temporary project, backs it up through the UI, verifies SHA-256, restores it as a new project, compares plan/script and checks that the original remains unchanged. The script cleans up only the temporary test project and archive.
- Historical Phase 1.5 acceptance report records service/CLI/API tests and cross-platform CI; historical Phase 1.3 report records migration tests and cross-platform CI.
- The current workflow runs browser accessibility first and backup/restore E2E second in the same job. Because the accessibility step failed on commit `8153bab`, the browser backup/restore step was skipped in that run.

## Latest Chromium browser evidence

- The backup/restore browser test now runs as an independent GitHub Actions job so an unrelated accessibility failure cannot skip it.
- Commit `4dd56c26b25e67f30f04effb1767b38fbc1378f7`, workflow run #128: Chromium backup/restore E2E PASS.
- The browser test created a project, created a versioned ZIP through the UI, verified archive structure and SHA-256, restored into a new isolated project, compared plan and screenplay, and confirmed the original remained unchanged.
- This fixture is a controlled browser-created project; it does not yet replace testing a copied representative user project containing Story, assets, history and renders.

## Latest browser and cross-platform evidence — 5 December 2026

- Workflow #257, commit `8c061016`: Chromium backup/restore E2E PASS, all six OS/Python regression jobs PASS, and portable package builds PASS on all three OSes.
- The browser workflow created a real temporary project through the UI, created a versioned local ZIP backup, verified archive structure and SHA-256, restored into a new isolated project, compared restored plan and screenplay with the source, and confirmed the original project remained unchanged.
- Browser errors: none.
- The cross-platform matrix includes Windows, macOS and Ubuntu with Python 3.11 and 3.12. The promotion-interruption regression test is included in that matrix.

Evidence: [Workflow #257](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47536229676).

## Process-termination recovery regression

- `tests/test_project_backup.py` now launches a real child Python process, waits until the existing destination has been renamed to the recovery sibling, terminates that process, and verifies that recovery restores the original destination data. A process-termination test stops during extraction and verifies that the original destination remains untouched; the orphaned staging folder is preserved for inspection. Another test stops immediately after the new staging directory is promoted and verifies that the new destination remains intact while the previous destination is preserved for review.
- Additional tests create two possible recovery siblings and verify that recovery refuses the ambiguous state without changing either copy, and confirm destination names containing glob metacharacters are matched literally.
- All recovery tests passed on the exact HEAD in Workflow #289 (12/12 jobs PASS, commit `d5f418e9e5b2570e4d693c3fb8eb88f561974101`): extraction-stage termination, termination after moving the previous destination aside, termination after promoting the new destination, ambiguous recovery refusal, and literal destination-name matching. The six OS/Python jobs cover Windows, macOS and Ubuntu with Python 3.11/3.12.

Evidence: [Workflow #298](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47599026695) for the representative fixture round-trip; [Workflow #289](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47597821136) for process-termination recovery.

## Local 2 GiB synthetic backup/restore stress — 6 December 2026

A temporary fixture on `/Volumes/Data` contained 64 pseudo-random asset files and 64 pseudo-random render files (2.00 GiB total), plus project metadata. The temporary source, backup and restored copy were removed automatically; no user Workspace was touched.

| Measurement | Result |
|---|---:|
| Source payload / data files | 2.00 GiB / 128 |
| Total archived files | 131 |
| Archive size | 2,148,161,049 bytes |
| Backup create | 37.3 s |
| Inspect / verify | 1.3 s |
| Restore | 5.1 s |
| Restored file SHA-256 mismatches | 0 (2.3 s comparison) |
| Python traced peak memory | 32.0 MiB |

Reusable opt-in runner: `tools/multigb_backup_smoke.py`. It was also smoke-tested at 1 GiB (67 files, 19.1 s backup, 0.5 s verify, 1.9 s restore, zero hash mismatches). These are synthetic pseudo-random files, not valid MP4 renders; real media, progress/cancellation, sustained load and target-machine measurements remain open.

## Latest exact-HEAD backup/restore evidence — Workflow #311

Commit `8452e0188cf3a01673c552c8b8ac2133abbddc3a`: 13/13 CI jobs PASS. Chromium backup/restore E2E, cross-platform process-recovery tests and all 322-test matrix jobs pass (one platform-inapplicable launcher test skipped per OS). The reusable 2 GiB stress runner is included in the reproducible 185-file source package.

Evidence: [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482).

## Acceptance checklist

- [x] Backup service, CLI, HTTP endpoints and dashboard wizard are implemented.
- [x] Archive integrity and SHA-256 verification are implemented.
- [x] Restore staging and atomic promotion are implemented.
- [x] Existing destinations are protected; explicit overwrite preserves the previous destination.
- [x] Backup-first manifest migration and guarded rollback are implemented.
- [x] Focused backup, HTTP and migration regression tests exist.
- [x] Round-trip the checked-in Yuna representative project fixture with Story, screenplay, review data, history, assets and an included render file; compare source and restored bytes (Workflow #298, 12/12 PASS).
- [x] Chromium backup/restore E2E passes on commit `8c061016` (workflow #257).
- [x] Full 6-job OS/Python regression matrix passes on commit `84f5672` (workflow #217).
- [x] Exercise backup/restore against the checked-in representative Yuna project fixture containing Story, screenplay, assets, history and renders.
- [ ] If target-machine acceptance requires it, repeat against a sanitized copy of a real user project; never use the only copy of user data.
- [x] Inject an exception at the staging-to-destination promotion boundary and verify the previous destination is restored with no orphan staging/replaced folders (cross-platform CI PASS on workflow #217).
- [x] Verify recovery after extraction-stage interruption and real process termination at each promotion boundary (Workflow #289, 12/12 PASS).
- [x] Benchmark a 2 GiB synthetic asset+render collection with backup, inspect, restore and exact SHA-256 comparison (131 files; zero mismatches; 32 MiB traced peak).
- [ ] Benchmark real multi-GB media and record progress/cancellation behavior on target hardware.
- [x] Verify source-version upgrade/rollback on macOS using the same isolated Workspace (`d65201a` → `8452e01` → `d65201a`); exact 8-file project-tree SHA-256 preserved.
- [ ] Verify signed native installer upgrade/rollback on actual macOS Apple Silicon and Windows 11 user machines.
- [ ] Reviewer signs off that project IDs, revisions, assets and selected renders survive the tested migration/restore path.

## Known limitations

- The dashboard restore flow intentionally creates a new project; overwrite remains an explicit CLI/service operation.
- Backup encryption/key management is not implemented.
- Progress reporting and cancel-safe behavior for very large archives remain follow-up work.
- SHA-256 in the archive manifest detects mismatch but is not a digital signature.
- GitHub-hosted tests cannot prove native installer upgrade/rollback behavior on the user's actual machine.

**Exit rule:** Do not mark Phase 6.5 complete until browser E2E, same-commit cross-platform CI, recovery-boundary tests and target-machine upgrade/rollback evidence are reviewed.


## Representative Second Verse project round-trip — 7 December 2026

Using the existing project at `Movies/Test/DWBKit/examples/second-verse` and its existing session ID `7901996365974e0bbe9947b7953d1ac7`, a local isolated backup acceptance was run with `include_renders=True`. The archive was verified, restored to a new temporary destination, and all 30 selected project files compared byte-for-byte by size and SHA-256: no missing files, extras or changed hashes. The restored project passed `inspect_project`; its six shots and 13 assets were present.

The backup implementation deliberately does not include `live/<session-id>/session.json` (runtime session coordination data is outside the selected project backup tree). The original session marker was not modified; its SHA-256 remained `ebdfe3823154e762771235f16d69cff3935d9313446b953b51afa8b4e5cafa10`. This is an explicit scope boundary, not a full live-session snapshot.

Focused local acceptance using the repository `.venv` passed **89/89 tests** across Asset Registry, Project Inspector, project backup/restore, generation manifest, live queue recovery, worker session path security and worker cancellation. The complete local Python suite subsequently passed **337 tests with 1 platform-inapplicable skip**.
