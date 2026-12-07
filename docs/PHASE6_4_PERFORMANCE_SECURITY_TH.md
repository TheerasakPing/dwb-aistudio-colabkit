# Phase 6.4 — Performance & Security Acceptance

Repository: TheerasakPing/dwb-aistudio-colabkit  
Branch: `dev`  
สถานะ: **IN PROGRESS — implementation and automated checks exist; final acceptance is pending**

## Scope

Phase 6.4 verifies that the local-first application remains responsive on real project data and that the local HTTP, import, workspace and diagnostic boundaries reject unsafe inputs without exposing project secrets.

## Implemented controls found in the current source

### HTTP and browser boundary

- Security headers include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, restrictive `Permissions-Policy`, `Cross-Origin-Resource-Policy: same-origin` and `Cross-Origin-Opener-Policy: same-origin`.
- Content Security Policy restricts default/script/connect sources to same-origin, disables objects and framing, and limits form actions to same-origin.
- Browser POST requests are checked for Origin/Host consistency and JSON content type.
- Diagnostics are read-only and avoid returning absolute workspace paths, environment variables, credentials, provider secrets or request payloads.
- Unexpected server errors are logged locally with bounded metadata and returned to the browser as generic errors rather than stack traces.

### File and image import boundary

- Imported images are validated by content, not extension alone, normalized to PNG and content-addressed by SHA-256.
- EXIF metadata is not retained in normalized output.
- Animated/unsupported formats, malformed data, oversized streams/files and excessive pixel dimensions are rejected.
- Asset directory and content-addressed destination symlinks are rejected.

### Performance measurement

`tools/performance_smoke.py` profiles the checked-in `examples/yuna` and `examples/second-verse` projects without modifying them. It measures HTTP catalog reads, catalog entry generation, cold/warm cover decoding, temporary backup creation/verification and Python traced peak memory.

The report explicitly treats GitHub-hosted timings as comparative smoke measurements, not device-independent end-user SLOs.

## Existing automated evidence

- `tests/test_http_security_headers.py`: CSP/header assertions, cross-origin POST rejection, missing-Origin policy, spoofed Host rejection, non-JSON POST rejection and diagnostics disclosure checks.
- `tests/test_image_import_security.py`: format/content validation, metadata stripping, size limits, dimension limits and symlink escape protection.
- `tests/test_http_integration.py`: diagnostics and server error behavior.
- Workflow `Offline regression checks`, run #111, commit `8153bab495af905ac741f11be5ccc53386d34361`:
  - Ubuntu Python 3.11 and 3.12: PASS
  - Windows Python 3.11 and 3.12: PASS
  - macOS Python 3.11 and 3.12: queued at the time inspected
  - Real-example performance smoke: PASS; report artifact uploaded
  - Chromium accessibility E2E: failed before the board audit because the board canvas was not visible to Chromium. The Project Library axe scan itself reported 41 passes and zero violations.
- Follow-up CSS layout fix: commit `d054899f407a200d0b549e578d8db27ff6ec9bca`. This fix has not yet been verified by a new CI run.

## Extended performance smoke — commit 4dd56c2

The CI performance job now also measures concurrent HTTP catalog reads and a synthetic 1,000-shot metadata catalog. The synthetic project is created only in a temporary directory; checked-in examples remain read-only.

Observed on GitHub-hosted Linux x86_64, Python 3.12.16 (8 repeats unless noted):

| Measurement | Observed |
|---|---:|
| HTTP catalog, 2 projects, p95 | 20.630 ms |
| Concurrent HTTP catalog, 8 workers / 32 requests, p95 (4 runs) | 69.686 ms |
| Synthetic 1,000-shot catalog, p95 | 8.937 ms |
| Second Verse backup, 25,407,873 bytes | 710.338 ms |
| Second Verse backup verification | 43.985 ms |
| Python traced peak memory | 5,091,642 bytes |

These are runner baselines for regression comparison only. They are not user-device SLOs and do not certify multi-GB projects, sustained workloads or native desktop performance.

## Latest offline performance and security review — 5 December 2026

### Synthetic asset/render backup stress

Commit `8e308c9927ab1c5574e24cfa94a3517c66eafbb8`, workflow #160, performance job PASS:

| Measurement | Result |
|---|---:|
| Synthetic assets | 512 files |
| Synthetic renders | 128 files |
| Source payload | 12,582,912 bytes (12 MiB) |
| Archive | 12,696,591 bytes |
| Files in verified archive | 643 |
| Backup create | 914.232 ms |
| Backup verify | 132.600 ms |
| SHA-256 manifest verification | PASS |

Additional same-run metrics: HTTP catalog p95 9.463 ms (2 projects), 8-worker/32-request concurrent catalog p95 64.946 ms, synthetic 1,000-shot catalog p95 6.926 ms, Python traced peak 5,092,446 bytes.

Artifact: [performance-smoke-8e308c9](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47519777226/artifacts/15932093498)

This is a 12 MiB synthetic fixture, not a multi-GB test and not an end-user SLO. The run is useful as a reproducible backup/verification regression baseline.

### Python dependency vulnerability audit — Workflow #306

The new `pip-audit -r requirements.txt` CI job initially found 42 advisories affecting Pillow 12.3.0. The reported fixed release was 13.0.0. The application uses only `Image.open`, `thumbnail`, `convert`, `save` and `Image.Exif` in the audited paths; no removed legacy resampling constants were found.

- Updated `requirements.txt` from `Pillow>=10,<13` to `Pillow>=13,<14`.
- Re-ran `pip-audit`: **No known vulnerabilities found** for the resolved root project requirements.
- Exact commit: `595c551e3a560a12517b591a678eb8109353179d`.
- Workflow #306: 13/13 jobs PASS, including the dependency audit and Windows/macOS/Ubuntu × Python 3.11/3.12 matrix.

Evidence: [Workflow #306](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47600186972).

Scope note: this audit covers the repository's root `requirements.txt`. It does not yet audit the transitive dependency sets installed dynamically by the pinned ComfyUI/custom-node repositories inside Colab; those remain part of the live-runtime supply-chain review.

### Source-level security review

Reviewed `app.py`, `review_cut.py`, `animatic.py`, and `ffmpeg_setup.py`:

- Local HTTP server binds explicitly to `127.0.0.1`; `tests/test_http_security_headers.py::test_server_binds_only_to_loopback_interface` asserts the bind address.
- FFmpeg/ffprobe calls use argument arrays with no `shell=True`; render/animatic subprocesses have bounded timeouts (600s and 900s; probe calls use 60s) and non-interactive `-nostdin`.
- Windows FFmpeg installer pins the 9.1 release URL, expected archive size (119,467,219 bytes) and SHA-256; it downloads to a temporary directory, verifies before publishing, and extracts only the two expected executable members rather than calling `extractall`.
- Existing HTTP tests cover CSP/security headers, cross-origin POST rejection, spoofed Host, missing Origin, non-JSON POST and diagnostics path disclosure.
- Colab worker session storage now requires a 32-hex session token, rejects traversal/absolute/Windows-reserved path components, and resolves the destination under the mounted Drive root to block symlink escapes; `tests/test_live_worker_paths.py` passes on Windows/macOS/Ubuntu × Python 3.11/3.12.
- AI Provider security tests now cover secret redaction from public status/errors, redirect refusal, HTTPS/loopback endpoint policy and a bounded 2 MiB response body; generation remains proposal-only until a user reviews and approves it. The browser audit opens the generation form using a test-only loopback endpoint and does not submit it.

Dependabot is configured for weekly Python dependency and GitHub Actions update checks via `.github/dependabot.yml`. This provides update visibility but does not replace vulnerability triage or a dependency/supply-chain review.

This is a source review plus automated regression evidence, not a third-party penetration test. Native macOS/Windows review and dependency/supply-chain review remain release tasks. macOS/Linux do not use the Windows auto-installer; they require a system FFmpeg/ffprobe installation.

## Latest verified performance baseline — workflow #217

Commit `84f5672e04eb5ff9854b1183bb674156b1a41e8e`, GitHub-hosted Ubuntu / Python 3.12, performance job PASS:

| Measurement | Result |
|---|---:|
| HTTP catalog (2 projects), p95 | 9.845 ms |
| Concurrent catalog (8 workers / 32 requests), p95 | 60.409 ms |
| Synthetic 1,000-shot catalog, p95 | 6.984 ms |
| Synthetic assets / renders | 512 / 128 |
| Synthetic source payload | 12,582,912 bytes (12 MiB) |
| Verified archive files | 643 |
| Backup create / verify | 755.889 / 131.679 ms |
| Archive size | 12,696,591 bytes |
| SHA-256 verification | PASS |
| Python traced peak memory | 5,091,765 bytes |

Artifact: [performance-smoke-84f5672](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47523561079/artifacts/15934675227).

This is a repeatable 12 MiB synthetic fixture. It does not certify multi-GB projects, sustained workloads or end-user SLOs.

## Backup + restore performance acceptance — Workflow #302

Exact commit: `008fbfccd9e678dae0cd257b51292725b9528805`; Real-example Performance Smoke job PASS.

The synthetic fixture contains 512 assets and 128 render files (12,582,912 source bytes / 12 MiB), with 643 archived files. The smoke now measures create, manifest verification and actual restore into a temporary destination, then compares SHA-256 for every source/restored file while excluding the intentionally transient `.edit.lock`.

| Measurement | Result |
|---|---:|
| Archive size | 12,696,673 bytes |
| Backup create | 1,049.835 ms |
| Manifest verification | 176.123 ms |
| Restore | 424.846 ms |
| Restored files | 643 / 643 |
| Project Inspector | PASS |
| Exact source/restored SHA-256 comparison | PASS; no missing, extra or mismatched files |

Additional runner metrics: HTTP catalog p95 22.716 ms, 8-worker/32-request concurrent catalog p95 1,062.023 ms, synthetic 1,000-shot catalog p95 10.020 ms, Python traced peak 5,092,390 bytes. The concurrent p95 is a noisy hosted-runner measurement and must not be treated as an end-user SLO.

Evidence: [Workflow #302](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47599449372).

This closes the repeatable 12 MiB backup/verify/restore regression gate. Multi-GB data, sustained workloads, cancellation/progress and target-machine performance remain open.

## Local 2 GiB synthetic backup/restore stress — 6 December 2026

A temporary fixture was created on `/Volumes/Data` and removed automatically after the run. It contained 64 pseudo-random asset files and 64 pseudo-random render files (2.00 GiB total), plus the three project metadata files. No user Workspace or project was touched.

| Measurement | Result |
|---|---:|
| Source payload | 2.00 GiB / 128 data files |
| Total archived files | 131 |
| Backup archive | 2,148,161,049 bytes |
| Backup create | 37.3 s |
| Archive inspect/verification | 1.3 s |
| Restore | 5.1 s |
| Restored file SHA-256 comparison | PASS; 0 mismatches (2.3 s) |
| Python traced peak memory | 32.0 MiB |

A reusable opt-in runner, `tools/multigb_backup_smoke.py`, was added and smoke-tested with a 1 GiB fixture: 67 files, 19.1 s backup, 0.5 s inspect, 1.9 s restore, 0 hash mismatches and 32 MiB traced peak.

This closes a synthetic 2 GiB streaming/archive stress check, not a real MP4 render workload. Real media, cancellation/progress, sustained operation and target-machine SLOs remain open.

## Latest cross-platform evidence

Workflow #257 on commit `8c061016`: all six OS/Python regression jobs PASS; Chromium accessibility and backup/restore E2E PASS; performance smoke PASS; portable package build PASS on Windows, macOS and Ubuntu (3/3).

## Acceptance checklist

- [x] Security headers and restrictive CSP are implemented and have focused regression tests.
- [x] Cross-origin / spoofed-host / non-JSON browser POST rejection has focused tests.
- [x] Diagnostics avoid disclosing sensitive local configuration.
- [x] Image import size, format, metadata and symlink protections have focused tests.
- [x] Read-only real-example performance smoke tool and CI artifact are implemented.
- [x] Commit `84f5672` passes the complete 6-job OS/Python matrix (workflow #217).
- [x] Chromium accessibility audit completes Board, dialog, responsive/mobile and localization checks on workflow #217.
- [ ] Review the performance artifact and define measured budgets for representative small/medium/large projects; do not infer budgets from runner timings.
- [x] Add/verify stress tests for a synthetic 1,000-shot catalog and 8-worker / 32-request concurrent local catalog reads (CI artifact on commit `4dd56c2`).
- [x] Add/verify a synthetic 512-asset + 128-render backup/verification stress fixture (12 MiB; commit `8e308c9`, workflow #160).
- [x] Measure restore of the same fixture and compare exact source/restored SHA-256 across all 643 files; Project Inspector PASS (Workflow #302, 12/12 jobs).
- [x] Run a 2 GiB synthetic assets+renders backup/verify/restore stress on the local macOS environment: 131 files, 0 restored SHA-256 mismatches, 32 MiB traced peak; reusable tool `tools/multigb_backup_smoke.py` also passed a 1 GiB smoke.
- [ ] Validate real multi-GB render files, cancellation/progress, sustained load and target-machine performance on actual desktop hardware.
- [x] Review local process/port exposure and secret/logging boundaries in source; loopback binding and bounded no-shell FFmpeg invocation verified.
- [ ] Complete native macOS/Windows security review and review Colab ComfyUI/custom-node transitive dependencies; root requirements pip-audit is PASS on Workflow #311.
- [ ] Obtain human review of accessibility and security findings before marking the phase complete.

## Residual limitations

- Automated image tests are focused hardening, not a security certification of Pillow or every decoder.
- Performance evidence now includes a 12 MiB CI fixture and a 2 GiB synthetic local assets+renders backup/restore fixture; neither certifies real MP4 media projects, sustained concurrent use, progress/cancellation or target-machine SLOs.
- GitHub-hosted runners do not replace measurements on the user's actual macOS/Windows hardware.
- A passing axe scan does not replace manual keyboard and screen-reader review.

## Latest exact-HEAD security and offline evidence — 6 December 2026

Commit `8452e0188cf3a01673c552c8b8ac2133abbddc3a`, Workflow #311: **13/13 jobs PASS**.

- Windows, macOS and Ubuntu × Python 3.11/3.12: PASS; 322 tests per matrix job, 321 passed and one platform-inapplicable launcher integration test was skipped (POSIX test on Windows; CMD test on macOS/Ubuntu).
- Windows CMD launcher recovery integration passed on both Windows/Python 3.11 and 3.12.
- Root `requirements.txt` pip-audit: PASS, no known vulnerabilities in the resolved root dependency set.
- Chromium accessibility E2E and backup/restore E2E: PASS.
- Portable source package and SHA-256 sidecar on Windows/macOS/Ubuntu: PASS (3/3); cross-platform package bytes are identical.
- Exact artifact verification: outer GitHub digests and inner sidecars match; all three inner ZIPs have SHA-256 `77c62d48f5dae6b962bba51ad0844e522e0cda5106918aa8737df9480a40e831`, and all 185 manifest entries have matching size/SHA-256/mode metadata.
- Local 2 GiB synthetic backup/restore stress: 131 files, zero restored SHA-256 mismatches and 32 MiB traced peak; reusable tool `tools/multigb_backup_smoke.py` is packaged.
- Local offline E2E rerun with non-loopback socket connections blocked: PASS; the complete local workflow stayed on loopback.
- Local Chromium acceptance: 33 audited UI/dialog/error surfaces, zero axe violations, zero browser errors and zero HTTP failures.

Evidence: [Workflow #311](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47606339482).


### Follow-up verification — 7 December 2026

Commit `bdb429f3aa29c08e3bbb74dbe8ebeb91c63afa0a`, Workflow #47754409318: **13/13 jobs PASS**.

- The preceding exact-HEAD run `fe5ba1d` exposed a real browser-audit failure in the Story proposal JSON-validation path: the Thai validation error was not routed through the English error dictionary. The error handler now calls the existing `localizeError` mapping and includes the JSON/required-value messages.
- The full Chromium accessibility E2E now passes locally and in CI. The audit covers 33 workspace/dialog/toast/error surfaces; zero axe violations, zero browser errors, zero HTTP failures and zero untranslated Thai UI text on audited English surfaces.
- Full local Python regression suite: 323 tests, zero failures (one platform-inapplicable test skipped on this macOS run). CI matrix and dependency audit: 13/13 jobs PASS on the exact pushed commit.
- Local macOS arm64 performance smoke (8 repeats): HTTP catalog p50/p95 0.680/4.565 ms; 8-worker/32-request concurrent catalog p50/p95 32.198/65.488 ms; 1,000-shot catalog p50/p95 2.688/6.738 ms. Synthetic 512-asset/128-render (12 MiB) backup/verify/restore passed across all 643 files with zero missing/hash mismatches; create/verify/restore 426.653/76.822/178.366 ms; traced Python peak 5,042,243 bytes.
- These measurements are recorded as a local comparison baseline only. They do not define cross-device performance budgets or replace real multi-GB media, cancellation/progress, sustained-load and target-machine acceptance.
- Portable source archive built from exact commit `fe5ba1d` was independently checked: ZIP integrity PASS, all 186 manifest file hashes PASS, SHA-256 sidecar PASS. It is a source archive, not a signed native installer.
- Native signing identity is present locally, but no signed `.pkg`/`.dmg`/Windows installer artifacts are present in the repository. macOS notarization and Windows signing/install-recovery on target hardware remain open; do not treat a local signing identity as Developer ID/notarization evidence.

Evidence: [Workflow #47754409318](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47754409318).

### Remaining supply-chain boundary

`live_worker.py` checks out ComfyUI and custom-node repositories at immutable commit SHAs and verifies model downloads by expected size and SHA-256. However, it installs each repository's `requirements.txt` dynamically; transitive package versions are not yet frozen with a lock/constraints file and hashes. The root `pip-audit` job does not cover those Colab runtime dependency sets. A separate fresh-resolver `pip-audit 2.9.0` scan found no known vulnerabilities in VideoHelperSuite/KJNodes full graphs and the H3/Relay non-GPU subsets, but the GPU/model stack was excluded and no lockfile was produced. Keep this item open for a dedicated dependency review before the final GPU stage; do not claim the Colab runtime supply chain is fully audited. See [Colab Runtime Dependency Audit](COLAB_RUNTIME_DEPENDENCY_AUDIT_TH.md) for exact commits, floating requirements and partial scan results.

**Exit rule:** Do not mark Phase 6.4 complete until all unchecked acceptance items are either passed with evidence or explicitly classified as non-blocking by the release reviewer.

### Colab GPU dependency guard follow-up — 7 December 2026

The Colab worker now captures the preinstalled `torch`, `torchvision`, `torchaudio` and `triton` versions and passes them as pip constraints to the pinned ComfyUI and custom-node requirements installs. Missing PyTorch causes setup to stop rather than resolving a replacement GPU build. Focused worker tests pass 9/9; the complete local suite passes 326 tests (one Windows-only launcher test skipped on macOS). This is a targeted compatibility/supply-chain guard, not a complete lockfile: non-GPU transitive dependencies and hashes remain unresolved, so Colab runtime security acceptance stays OPEN. No GPU workload was started.

The subsequent worker hardening also rejects unknown runtime recipes before any repository checkout, and runs upstream pip installs non-interactively. H3, T4 and Relay source/Custom Node commit mappings were rechecked against their actual `requirements.txt` files. Focused worker tests pass 11/11; full regression and CI are being rerun. Complete transitive lock data remains an open security gate.

A further lifecycle review found that ComfyUI could be terminated without consistently waiting for process exit before Colab runtime release. A shared graceful-stop/wait/kill-on-timeout helper now covers setup failure, recipe switching and shutdown. Three process-lifecycle tests pass; full regression and CI are pending.

The Colab worker now records a runtime provenance manifest after dependency setup: Python, installed package versions, preserved Torch/CUDA package versions, pinned ComfyUI/custom-node Git revisions, and FFmpeg/ffprobe versions. This prepares verifiable runtime evidence for the eventual Colab preflight, but is not represented as a complete lockfile or security certification.

Native-installation preservation coverage now includes an in-place launcher smoke test with pre-existing project/session data, SQLite state, and `.nexo` workspace metadata. The test confirms the launcher leaves those files byte-for-byte unchanged. Signed installer upgrade/rollback and macOS notarization remain outside this source-launcher acceptance and are still open.

### Fresh dependency audit recheck — 7 December 2026

A fresh `pip-audit` run was executed against the repository's current dependency inputs using the project's Python 3.11 environment:

| Input | Result |
|---|---|
| Root `requirements.txt` | PASS — no known vulnerabilities found |
| `requirements/colab/preflight-cp311-linux-x86_64/h3-non-gpu.txt` | PASS — no known vulnerabilities found |
| `requirements/colab/preflight-cp311-linux-x86_64/relay-non-gpu.txt` | PASS — no known vulnerabilities found |
| `requirements/colab/preflight-cp311-linux-x86_64/t4-non-gpu.txt` | PASS — no known vulnerabilities found |

This is a fresh vulnerability-database recheck of the exact listed requirement inputs, not a closure of the Colab runtime supply-chain gate. The three Colab files are explicitly preflight **non-GPU** candidates; they do not include the complete GPU/runtime dependency graph, every transitive package installed by ComfyUI/custom nodes, system FFmpeg/FFprobe, or the actual Colab-resolved environment. They must not be used as a production install lock. Full runtime resolution, preservation of Colab's Torch/CUDA stack, complete transitive pinning/hash coverage, and an audit of the resulting environment remain required before Security acceptance.

The local regression suite was also rerun on the current source HEAD `c4caaf75609dd40dbf1c50e53bd5e117366c06ea`: **333 tests passed, 1 platform-inapplicable test skipped, 0 failures**. GitHub Actions Offline regression run `47758934760` attempt 2 passed 13/13 jobs. Neither result certifies native signed installers or a live Colab render.


### Per-recipe Colab runtime hash locks — 7 December 2026

Resolved and committed separate CPython 3.11 and 3.12 / Linux x86_64 hash locks from the pinned upstream requirements: H3 (104 distributions / 2,226 hashes on CPython 3.11; 104 / 2,220 on 3.12), Relay (105 / 2,228; 105 / 2,222), and T4 (117 / 2,575; 117 / 2,567). The lock inputs are stored alongside the outputs. The worker now skips upstream floating pip installs, installs only the selected lock with `--require-hashes`, and retains Colab's preinstalled Torch/vision/audio/Triton versions as pip constraints. The generated notebook transfers the lock files into the Colab worker directory. T4 intentionally selects headless OpenCV to avoid overlapping `cv2` distributions.

`pip-audit --no-deps --disable-pip` reports no known vulnerabilities in the emitted H3, Relay and T4 lock entries; a dedicated Ubuntu/Python 3.11 CI job repeats scans across both Python-version lock sets. This closes the previous unpinned Python transitive requirement input for the selected source commits at lock-generation time. It does **not** yet prove actual Colab installation, compatibility with its current Python/Torch/CUDA versions, FFmpeg/FFprobe binary provenance, node imports, or render success. Keep Security OPEN pending live runtime and manual desktop review.
