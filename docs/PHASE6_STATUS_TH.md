# Phase 6 — Consolidated Status & Exit Gates

Repository: TheerasakPing/dwb-aistudio-colabkit  
Working branch: `dev`  
Latest verified code/CI snapshot: `2f78dd62852a671f8ab1c4b50d49c1f6fec69a76` (workflow #47765925778)

สถานะรวม: **IN PROGRESS — NOT READY FOR PRODUCTION RELEASE**

## Phase status

| Sub-phase | Current status | Evidence / remaining gate |
|---|---|---|
| 6.1 Runtime Diagnostics | Implemented; automated local HTTP tests reported passing | Still needs complete browser/OS release verification |
| 6.2 Accessibility | Automated Chromium acceptance PASS | Workflow #297 includes 36 axe scans with zero violations, skip-link focus/route preservation, reduced motion, Thai/English locale persistence, accessible Board name, keyboard timeline dialog and responsive checks. Manual VoiceOver/NVDA and full keyboard-only review remain. |
| 6.3 Thai / English Localization | 33 audited surfaces PASS; phase remains open | Strict English browser audit reports zero Thai UI text/attribute nodes on 33 surfaces, including nested Story/Bible forms, AI Provider generation, Live Colab, Drive, folder picker, Cut and Backup dialogs. Story Beat edit, proposal validation/detail/save/rejection/approval states are covered; remaining dynamic notifications/tooltips, Thai linguistic review and mobile formatting remain. |
| 6.4 Performance & Security | Offline stress and root dependency checks PASS; phase remains open | Workflow #47765925778: 14/14 jobs PASS on exact HEAD, including H3 / Relay / T4 hash-lock audit, root dependency audit, offline regression matrix, Chromium accessibility and backup/restore E2E, performance smoke and portable packages. Local 2 GiB synthetic backup/restore has 0 hash mismatches and 32 MiB traced peak. On 7 December, the restored Second Verse project also passed a real 30-file selected-data backup/verify/restore round-trip with all SHA-256 hashes matching; 89 focused local tests passed across asset inspection, backup/restore, generation manifests, queue recovery and worker path/cancellation. Runtime `live/<session-id>/session.json` is deliberately excluded from project archives and was verified unchanged in place. Per-recipe hash locks now cover H3 / Relay / T4 on CPython 3.11 and 3.12, and the exact-HEAD CI lock-audit job passes. Actual Colab installation, preinstalled Torch/CUDA compatibility, FFmpeg/FFprobe provenance, node imports, real media/progress and manual native security review remain. See [Phase 6.4 report](PHASE6_4_PERFORMANCE_SECURITY_TH.md). |
| 6.5 Backup / Migration / Upgrade | Backup/restore E2E and 2 GiB synthetic stress PASS; representative Second Verse round-trip PASS; phase remains open | Workflow #311 Chromium backup/restore E2E; Workflow #302 verifies all 643 source/restored hashes; local 2 GiB synthetic fixture verifies 131 files with 0 mismatches; 7 Dec local acceptance verifies 30 selected project files byte-for-byte after restore and passes 89 focused tests. Signed native installer upgrade/rollback, representative user-project acceptance and real-media progress/cancellation remain. See [Phase 6.5 report](PHASE6_5_BACKUP_MIGRATION_TH.md). |
| 6.6 Production Packaging & Release | Reproducible cross-platform source package PASS; release blocked | Workflow #311 builds and verifies packages/checksums on 3 OSes; inner ZIPs byte-identical across platforms (185-file manifest including the multi-GiB smoke tool). macOS exact Workflow #311 package launch/restart, isolated clean install, Workspace reopen, legacy-venv recovery and source-version upgrade/rollback PASS; Windows CMD recovery integration passes on 3.11/3.12. Real Windows 11 install, signed native installer upgrade/rollback, native Linux and final reviews remain. See [Phase 6.6 release gates](PHASE6_6_RELEASE_TH.md). |

## Latest verified CI snapshot

Workflow #47765925778 tested exact commit `2f78dd62852a671f8ab1c4b50d49c1f6fec69a76` on 7 December 2026: **14/14 jobs PASS**. The workflow includes the six OS/Python regression matrix jobs, Chromium accessibility and backup/restore E2E, real-example performance smoke, three portable-package jobs, the Colab H3 / Relay / T4 hash-lock audit, and the root Python dependency audit.

Earlier Workflow #311 tested exact commit `8452e0188cf3a01673c552c8b8ac2133abbddc3a`:

- Windows Python 3.11 / 3.12: PASS, including Windows CMD legacy-venv recovery integration.
- macOS Python 3.11 / 3.12: PASS.
- Ubuntu Python 3.11 / 3.12: PASS.
- 322 tests per matrix job: 321 passed and one platform-inapplicable launcher test skipped.
- Chromium Accessibility E2E and Chromium Backup/Restore E2E: PASS.
- Real-example performance smoke and root Python dependency vulnerability audit: PASS.
- Portable source package and checksum: PASS on all three OSes.
- All three inner source ZIPs are byte-identical; SHA-256 `77c62d48f5dae6b962bba51ad0844e522e0cda5106918aa8737df9480a40e831`; 185 manifest entries verified, including `tools/multigb_backup_smoke.py`.

**13/13 workflow jobs PASS on that historical exact commit. The newer exact-HEAD result is Workflow #47765925778 (14/14).** These verify offline CI and portable source-package integrity; it does not certify a signed native installer, Windows 11 user-machine installation, application-version rollback or Colab GPU production.

Evidence: [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482).

## Changes made during the current continuation

- `d054899f407a200d0b549e578d8db27ff6ec9bca` — explicit non-home grid row sizing so the Board canvas can receive visible layout space.
- `df314a6c8a7efdee9d1ad730adf643ab26e84504` — Phase 6.4 performance/security acceptance report.
- `f682c939f0783f9cdc0e4375ad750fb5fe2c47e4` — Phase 6.5 backup/migration acceptance report.
- `83586ae2ee83f0101e80063640164229ead8ccf7` / `56287c0704cad1ccf07891caf1f27dd0d18e40a2` — exclude local workspace data/secrets from source packages and add path-policy tests.
- `ba01b96fd3efbfffca80b830d3013673a0cf917f` — return the Cut Editor audio-track registry JSON response; `8c0610168a33c4fab651231d57a0be481748f491` — make the route regression assertion portable across Windows path canonicalization.
- `ca523a7c` / `80d03c13` / `c9e199b5` / `53296f99` / `6729d2a8` / `d5f418e9` — conservative interrupted-restore recovery, real subprocess termination tests at extraction and both promotion boundaries, ambiguous-state refusal, and literal path matching; exact-HEAD Workflow #289 PASS.
- `3f75604d` / `b4148f6b` / `8d4830fe` — localize dialog/catalog validation errors, audit Story proposal JSON validation, and fix low-contrast primary-button hover; Workflow #294 12/12 PASS.
- `f554c4ac` — remove duplicate ReportLab dependency; Workflow #295 12/12 PASS.
- `cf466385` / `46c7afa0` — add Story proposal approval feedback audit and stabilize asynchronous save/approval waits; Workflow #297 12/12 PASS.
- `031afc7f` — round-trip checked-in Yuna fixture including Story, screenplay, history, assets and a render file; Workflow #298 12/12 PASS.
- `ec4703d4` / `ded47d6d` / `bee31a9e` / `008fbfcc` — add restore-time benchmark and exact SHA-256 comparison for 512 assets + 128 renders (12 MiB); Workflow #302 12/12 PASS.
- `46b9c498` — add offline Colab Notebook Session/path validation and credential-leak regression tests; Workflow #304 12/12 PASS.
- `e64350c5` / `595c551e` — add pip-audit CI, detect 42 Pillow 12.3.0 advisories, upgrade to Pillow 13.x; pip-audit clean and Workflow #306 13/13 PASS.
- `d65201a` — harden POSIX/Windows launchers, preserve incompatible virtual environments, add recovery documentation and fix the final empty-Animatic English localization string.
- `af93e7a` — scope the POSIX launcher integration test to POSIX runners; add a native Windows CMD launcher recovery integration test.
- `3bad671` — verify Windows CMD legacy-venv preservation on Windows Server 2025 / Python 3.11 and 3.12; exact-HEAD Workflow #309 13/13 PASS.
- `90fadea` — make source ZIPs reproducible across OSes: disable `core.autocrlf` in `git archive`, use stored ZIP entries and fixed manifest timestamps; add a regression test for both autocrlf modes. Workflow #310 13/13 PASS and all three 183-file package manifests/inner ZIP hashes match.
- `8452e01` — add opt-in `tools/multigb_backup_smoke.py` for 1–8 GiB fixtures; the 2 GiB run passed with 131 files, zero SHA-256 mismatches and 32 MiB traced peak. Workflow #311 13/13 PASS; all three 185-file release manifests and inner ZIP hashes match. macOS source-version upgrade/rollback (`d65201a` → `8452e01` → `d65201a`) also preserved the exact 8-file project tree.

The audio-tracks API response fix and Cut Editor initial-load checks are covered by Workflow #283. Crash-safe restore recovery, extraction interruption and both promotion boundaries are covered by Workflow #289. Validation-error localization, primary-button hover contrast, and Story proposal approval feedback are covered by Workflow #297 on the exact code revision.

## Remaining work, ordered — GPU stays last

1. **Offline completion:** 2 GiB synthetic backup/verify/restore passes (131 files, zero SHA-256 mismatches, 32 MiB traced peak); Second Verse real project data backup/verify/restore passes (30 selected files, zero missing/extra/changed hashes), and 89 focused local tests pass. The backup format intentionally excludes the live session coordination folder (`live/<session-id>/`); the original session marker remains in place and its SHA-256 is unchanged. Still validate real MP4 render sets, real-media progress/cancellation, sustained workloads and target-machine performance budgets. Reproducible runner: `tools/multigb_backup_smoke.py`.
2. **Security completion:** per-recipe CPython 3.11/3.12 Linux x86_64 hash locks now exist for H3, Relay and T4; `pip-audit --no-deps --disable-pip` and the dedicated exact-HEAD CI lock-audit job pass. Complete manual macOS/Windows port, process, secrets and logging review, then install the selected lock in the actual Colab runtime and verify Python/Torch/CUDA compatibility, FFmpeg/FFprobe provenance, node imports and runtime provenance. These live checks remain open. See [Colab Runtime Dependency Audit](COLAB_RUNTIME_DEPENDENCY_AUDIT_TH.md).
3. **Native installation:** macOS source launcher clean install/Workspace reopen/legacy-venv recovery and source-version upgrade/rollback pass in isolated workspaces; signed native installer upgrade/rollback remain. Windows CMD recovery passes in CI; perform a real Windows 11 user-machine install/upgrade/rollback. Run a native Linux launcher smoke as well.
4. **Release Candidate:** inspect the exact Workflow #311 source-package artifacts and SHA-256 sidecars (cross-platform inner ZIP identity is now verified), perform install/restore acceptance from the candidate package, finalize release/troubleshooting/known-limitations docs and obtain reviewer sign-off. Do not create a public Release yet.
5. **Human acceptance:** complete Thai linguistic review, mobile overflow/date/number formatting, keyboard-only navigation and VoiceOver/NVDA review.
6. **Only after items 1–5 are closed and the user explicitly approves:** run the final live Colab GPU stage — H3 render first, verify MP4 and Generation Manifest, then RelayVSR 2×. Do not start GPU jobs before that point.
7. Only after the final GPU gate passes, request approval for public Production Release.

## Non-negotiable release rules

- Do not overwrite or mutate the only copy of a user's project during testing.
- Do not treat GitHub-hosted macOS runners as native Apple Silicon acceptance.
- Do not treat static tests or axe scans as a substitute for manual accessibility review.
- Do not claim Phase 6 complete, Production Ready, or publish a release while any required gate remains open.
