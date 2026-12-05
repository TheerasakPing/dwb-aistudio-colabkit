# Phase 6.6 — Production Packaging & Release Gates

สถานะ: Packaging foundation implemented; production release remains gated.

## Launcher acceptance

- Windows: Open-Board.cmd uses Python 3.10+, creates .venv, installs requirements only when imports are missing, and launches the local server with the selected Workspace.
- macOS: Open-Board.command provides the same flow and adds common Apple Silicon / Intel Homebrew paths.
- Linux: Open-Board.sh provides the same flow without platform-specific assumptions.
- All launchers keep project data in the selected Workspace; dependencies are isolated in .venv.

## Release package acceptance

- [x] Build a versioned source archive from the exact Git commit (portable package smoke PASS on commit `84f5672`, Workflow #217 on Ubuntu, Windows and macOS (3/3)).
- [x] Generate a SHA-256 manifest for every packaged file and a sidecar checksum (tests and Workflow #217 PASS on all three OSes).
- [x] Verify archive entries, manifest coverage, file sizes, SHA-256 and sidecar checksum; extract and compile packaged Python sources on Windows, macOS and Ubuntu (Workflow #231, 3/3).
- [ ] Verify launchers and dependency bootstrap on each OS.
- [ ] Verify clean install, existing Workspace open, upgrade and rollback.
- [ ] Verify backup / restore and preserve project revisions, assets and renders.
- [ ] Review README_TH / README, troubleshooting and known limitations.
- [ ] Attach test evidence and obtain final reviewer sign-off.
- [ ] User approves the version and public Release publication.

## Related Phase 6 acceptance reports\n\n- [Phase 6 consolidated status](PHASE6_STATUS_TH.md)\n- [Phase 6.4 Performance & Security](PHASE6_4_PERFORMANCE_SECURITY_TH.md)\n- [Phase 6.5 Backup / Migration](PHASE6_5_BACKUP_MIGRATION_TH.md)\n\n## Source package data-exclusion hardening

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

## Latest exact-HEAD regression evidence — Workflow #257\n\nCommit `8c0610168a33c4fab651231d57a0be481748f491` passed 12/12 jobs: six OS/Python jobs, Chromium accessibility, Chromium backup/restore, performance smoke and three portable package jobs. [Workflow #257](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47536229676).\n\n## Current blockers

1. Native macOS Apple Silicon (M-series) clean install and upgrade / rollback have not been physically tested on the user's Mac.
2. Native Windows clean install and upgrade / rollback need a real user-machine acceptance run; GitHub-hosted matrix is not a substitute.
3. Colab GPU production render is a separate Phase 3 gate and remains dependent on an authorized live Colab Runtime.
4. Thai language and screen-reader review still require a human reviewer.

Do not create a public Release or claim Production Ready until all required gates above are closed.
