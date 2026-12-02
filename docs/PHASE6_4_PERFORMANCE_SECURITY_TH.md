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

## Acceptance checklist

- [x] Security headers and restrictive CSP are implemented and have focused regression tests.
- [x] Cross-origin / spoofed-host / non-JSON browser POST rejection has focused tests.
- [x] Diagnostics avoid disclosing sensitive local configuration.
- [x] Image import size, format, metadata and symlink protections have focused tests.
- [x] Read-only real-example performance smoke tool and CI artifact are implemented.
- [ ] Latest `dev` HEAD passes the complete 6-job OS/Python matrix.
- [ ] Chromium accessibility audit completes all board, dialog and mobile checks after the canvas layout fix.
- [ ] Review the performance artifact and define measured budgets for representative small/medium/large projects; do not infer budgets from runner timings.
- [x] Add/verify stress tests for a synthetic 1,000-shot catalog and 8-worker / 32-request concurrent local catalog reads (CI artifact on commit `4dd56c2`).
- [ ] Add/verify stress tests for large asset collections and multi-GB render sets.
- [ ] Review local process/port exposure and secret/logging boundaries on the target desktop OSes.
- [ ] Obtain human review of accessibility and security findings before marking the phase complete.

## Residual limitations

- Automated image tests are focused hardening, not a security certification of Pillow or every decoder.
- The performance smoke currently profiles the checked-in examples, not multi-GB user projects or sustained concurrent use.
- GitHub-hosted runners do not replace measurements on the user's actual macOS/Windows hardware.
- A passing axe scan does not replace manual keyboard and screen-reader review.

**Exit rule:** Do not mark Phase 6.4 complete until all unchecked acceptance items are either passed with evidence or explicitly classified as non-blocking by the release reviewer.
