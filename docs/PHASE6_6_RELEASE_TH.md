# Phase 6.6 — Production Packaging & Release Gates

สถานะ: Packaging foundation implemented; production release remains gated.

## Launcher acceptance

- Windows: Open-Board.cmd uses Python 3.10+, creates .venv, installs requirements only when imports are missing, and launches the local server with the selected Workspace.
- macOS: Open-Board.command provides the same flow and adds common Apple Silicon / Intel Homebrew paths.
- Linux: Open-Board.sh provides the same flow without platform-specific assumptions.
- All launchers keep project data in the selected Workspace; dependencies are isolated in .venv.

## Release package acceptance

- [x] Build a versioned source archive from the exact Git commit (CI portable source package smoke passed on commit `8153bab`).
- [x] Generate a SHA-256 manifest for every packaged file and a sidecar checksum (covered by `tests/test_release_package.py` and CI package smoke).
- [ ] Verify the archive on Windows, macOS and Ubuntu.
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
- This hardening still requires a green test run on the exact latest HEAD.

## Current blockers

1. Native macOS Apple Silicon (M-series) clean install and upgrade / rollback have not been physically tested on the user's Mac.
2. Native Windows clean install and upgrade / rollback need a real user-machine acceptance run; GitHub-hosted matrix is not a substitute.
3. Colab GPU production render is a separate Phase 3 gate and remains dependent on an authorized live Colab Runtime.
4. Thai language and screen-reader review still require a human reviewer.

Do not create a public Release or claim Production Ready until all required gates above are closed.
