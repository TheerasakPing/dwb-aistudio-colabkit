# Changelog

All notable changes to DWB AI Film Studio / Colab Kit are recorded here.
This file follows an Unreleased-first format; no new release tag is created by Phase 6 work.

## [Unreleased] — Phase 6 UX, Reliability & Release Preparation

### Added
- Runtime diagnostics endpoint and safe actionable server errors.
- Thai / English locale controller and application-wide UI translations.
- Keyboard skip links, focus landmarks, reduced-motion support and browser accessibility acceptance tests.
- Browser E2E suite using Chromium, Playwright and axe-core.
- Backup/restore and migration lifecycle acceptance coverage.
- Dependency audit (pip-audit, npm audit) and Bandit static security checks.
- Read-only performance profiling for small, medium and large-stress workloads.

### Changed
- Board graph connection targets and edge hit regions to avoid overlap.
- Board controls disable below 90% zoom and expose an accessible zoom-in instruction.
- CI runs on feature branches and retains all OS/Python matrix legs.
- Pillow upgraded to security-fixed 13.x; minimum Python is now 3.11+; duplicate ReportLab requirement removed.

### Verified
- Unit regression: 291/291 on Python 3.11 and 3.12.
- Browser E2E: 15/15 on macOS ARM64 using Chromium.
- pip-audit: no known vulnerabilities; npm audit: 0 vulnerabilities.
- Bandit: no medium/high findings.

### Not included
- Real Google Colab GPU render certification (Phase 3).
- Native packaged installer/signing/notarization.
- Third-party penetration test or manual VoiceOver/NVDA sign-off.
