# Phase 6.6 — Production Packaging & Release Gates

สถานะ: Packaging foundation implemented; production release remains gated.

## Launcher acceptance

- Windows: Open-Board.cmd uses Python 3.10+, creates .venv, installs requirements only when imports are missing, and launches the local server with the selected Workspace.
- macOS: Open-Board.command provides the same flow and adds common Apple Silicon / Intel Homebrew paths.
- Linux: Open-Board.sh provides the same flow without platform-specific assumptions.
- All launchers keep project data in the selected Workspace; dependencies are isolated in .venv.

## Release package acceptance

- [x] Build a versioned source archive from exact Git commit `8452e01` on Windows, macOS and Ubuntu (Workflow #311, 3/3).
- [x] Generate a SHA-256 manifest for every packaged file and a sidecar checksum (Workflow #311, 3/3).
- [x] Verify archive entries, manifest coverage, file sizes, SHA-256 and sidecar checksum; extract and compile packaged Python sources on Windows, macOS and Ubuntu (Workflow #311 package jobs, 3/3).
- [x] Verify deterministic cross-platform package bytes: all three inner source ZIPs share SHA-256 `77c62d48f5dae6b962bba51ad0844e522e0cda5106918aa8737df9480a40e831`; all 185 manifest entries match size, SHA-256 and mode.
- [x] macOS source launcher clean install, local server startup, Workspace reopen and exact project file-hash preservation in an isolated temporary copy.
- [x] Run `Open-Board.command` from the exact Workflow #311 package; locally rebuilt inner ZIP hash matches CI, fresh `.venv` starts healthy and project SHA-256 remains unchanged after restart.
- [x] Windows CMD launcher legacy-venv recovery integration on Windows Server 2025 / Python 3.11 and 3.12 (Workflow #311).
- [ ] Native Linux launcher install/startup on a Linux desktop.
- [x] Verify source-version upgrade/rollback on macOS using the same isolated Workspace (`d65201a` → `8452e01` → `d65201a`); exact 8-file project-tree SHA-256 preserved.
- [ ] Verify signed native macOS installer upgrade/rollback and a real Windows 11 user-machine install/upgrade/rollback; native installers are not yet built/verified.
- [x] Verify backup / restore and preserve project revisions, assets and renders (Chromium E2E and exact SHA-256 tests pass in Workflow #311).
- [x] Update README_TH / README and installation recovery / known-limitations guidance; human linguistic review remains.
- [ ] Attach final evidence and obtain reviewer sign-off.
- [ ] User approves the version and public Release publication.

## Related Phase 6 acceptance reports

- [Phase 6 consolidated status](PHASE6_STATUS_TH.md)
- [Phase 6.4 Performance & Security](PHASE6_4_PERFORMANCE_SECURITY_TH.md)
- [Phase 6.5 Backup / Migration](PHASE6_5_BACKUP_MIGRATION_TH.md)

## Source package data-exclusion hardening

- `tools/package_release.py` now excludes local workspace/project data, backups, renders, runtime state, caches, logs and environment-secret files even if such paths are accidentally tracked.
- `.env.example` remains eligible for packaging.
- `tests/test_release_package.py` now checks excluded and allowed path classes.
- Commits: `83586ae` (implementation), `56287c0` (regression tests).
- This hardening is covered by the Python OS matrix and portable package matrix in Workflow #217; native installation and rollback remain open.

## Latest CI evidence — 5 December 2026

- Workflow #217, commit `84f5672e04eb5ff9854b1183bb674156b1a41e8e`: portable source package and checksum jobs PASS on Ubuntu, Windows and macOS (3/3).
- The same workflow passed all six Python OS/version jobs, Chromium Accessibility E2E, Chromium Backup/Restore E2E and performance smoke.
- This proves the source package build and checksum tests pass in CI; it does not prove that the archive launches cleanly on a physical macOS Apple Silicon or Windows desktop.

Evidence: [Workflow #217](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47523561079).

## Extracted package acceptance — Workflow #231

Commit `91e43d025d5017547a1d19b7d6efe81bcb031fcd`, Workflow #231 completed 12/12 jobs PASS.

The release-package test now:
- Builds a real versioned ZIP from the repository commit on Windows, macOS and Ubuntu.
- Rejects duplicate ZIP entries, absolute/traversal paths, backslashes and Windows drive-root members.
- Requires the manifest to cover every archive member exactly once.
- Verifies per-file sizes and SHA-256 values plus the archive sidecar checksum.
- Extracts the archive into a temporary directory on each OS and compiles all packaged Python sources with `compileall`.
- Confirms launcher executable mode metadata is retained.

Evidence: [Workflow #231](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47524357570).

This verifies source-package integrity and extractability. It does not replace native macOS app launch, Windows launcher execution, dependency bootstrap, or upgrade/rollback acceptance.

## Latest exact-HEAD regression evidence — Workflow #257

Commit `8c0610168a33c4fab651231d57a0be481748f491` passed 12/12 jobs: six OS/Python jobs, Chromium accessibility, Chromium backup/restore, performance smoke and three portable package jobs. [Workflow #257](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47536229676).

## Local macOS launcher acceptance — 6 December 2026

Manual smoke test on the local macOS environment, using an isolated temporary copy of the repository (no production Workspace was touched):

- Fresh `.venv` creation using Python 3.15.2 and installation of the declared requirements: PASS.
- `Open-Board.command` starts the app on `127.0.0.1`: PASS.
- Create a test project, stop/restart the app, reopen the same project and compare its complete file-tree SHA-256: PASS; no file changed.
- Simulate an incompatible existing `.venv`; the launcher preserves it as `.venv-legacy-1`, leaves a pre-existing `.venv-legacy` backup untouched, installs a fresh environment and starts the local server: PASS.
- Source-version upgrade/rollback using the same isolated Workspace: `d65201a` → `8452e01` → `d65201a`: PASS. The same project remained listed on all three starts; its 8-file project tree SHA-256 stayed `cd6c857562b737d5af1b53fd50a40224d64195cebf0d5bf57ae10c78a606e15f` before, after upgrade and after rollback.
- Rebuilt the exact Workflow #311 source artifact (`dev-8452e01`) locally; its 185-file ZIP SHA-256 exactly matches the CI inner archive: `77c62d48f5dae6b962bba51ad0844e522e0cda5106918aa8737df9480a40e831`.
- Executed `Open-Board.command` from that exact extracted package with its preserved executable mode (775); fresh `.venv` bootstrap completed, `/api/diagnostics` returned `healthy`, and project creation succeeded.
- Stopped and restarted the exact packaged launcher; the same project remained listed and its 8-file tree SHA-256 stayed `3c968a4c97bf55ec0f48a6846c38291d4ef90e6f15d4a51d96007750b6809a3d` with zero changes.

This verifies the portable source-package launcher and source-version data preservation. It is not a signed `.app`/DMG installer test and does not verify native installer upgrade or rollback.

## Latest exact-HEAD CI and artifact evidence — 6 December 2026

Commit `8452e0188cf3a01673c552c8b8ac2133abbddc3a`, Workflow #311: **13/13 jobs PASS**.

- Python 3.11 and 3.12 on Windows, macOS and Ubuntu: PASS; each matrix job ran 322 tests with 321 passing and one platform-inapplicable launcher integration test skipped (POSIX on Windows; CMD on macOS/Ubuntu).
- Windows CMD launcher recovery integration: PASS on both Windows/Python 3.11 and 3.12.
- Chromium accessibility E2E and backup/restore E2E: PASS.
- Root Python dependency vulnerability audit: PASS; no known vulnerabilities found in the resolved root requirements.
- Portable source package and SHA-256 sidecar: PASS on Windows, macOS and Ubuntu (3/3).
- Cross-platform package reproducibility: all three inner ZIPs are byte-identical with SHA-256 `77c62d48f5dae6b962bba51ad0844e522e0cda5106918aa8737df9480a40e831`; all 185 manifest entries match size, SHA-256 and mode, including `tools/multigb_backup_smoke.py`.
- Real-example performance smoke: PASS.

Evidence: [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482).

## Current blockers

1. macOS local source-launcher clean install, Workspace reopen, incompatible-venv preservation and source-version upgrade/rollback passed in isolated temporary copies; signed native installer upgrade/rollback remains unverified.
2. Windows CMD launcher recovery passed on GitHub Windows Server 2025 with Python 3.11/3.12, but clean install/upgrade/rollback on a real Windows 11 user workstation remains required.
3. Linux source package builds in CI, but native Linux launcher installation/startup has not been manually accepted.
4. Root `requirements.txt` audit is clean; transitive requirements installed dynamically by pinned ComfyUI/custom-node repositories are not yet locked or audited. See [Phase 6.4 report](PHASE6_4_PERFORMANCE_SECURITY_TH.md).
5. Thai linguistic review, manual keyboard/screen-reader review and final reviewer sign-off remain.
6. Colab GPU production render is a separate Phase 3 gate and remains the final test stage after all offline, security, native-installation and RC gates are closed and the user approves it.

Do not create a public Release or claim Production Ready until all required gates above are closed.


## Latest offline CI verification — 7 December 2026

Exact HEAD `2f78dd62852a671f8ab1c4b50d49c1f6fec69a76`, Workflow #47765925778: **14/14 jobs PASS**. This includes the cross-platform Python 3.11/3.12 regression matrix, Chromium accessibility and backup/restore E2E, performance smoke, portable package jobs, root dependency audit, and the dedicated H3 / Relay / T4 hash-lock audit.

Evidence: [Workflow #47765925778](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47765925778).

This newer CI run does not change the native release blockers above: a signed Developer ID macOS installer and upgrade/rollback, real Windows 11 install/upgrade/rollback, native Linux acceptance, manual accessibility/linguistic review and reviewer sign-off remain outstanding.
