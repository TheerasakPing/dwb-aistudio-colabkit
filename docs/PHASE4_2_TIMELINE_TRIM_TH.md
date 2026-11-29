# Phase 4.2 — Timeline Trim per Shot

## Delivered

- Review Cut displays each take duration from ffprobe when FFmpeg/ffprobe is installed.
- Users can set per-shot In/Out points in seconds.
- Server validates non-negative start, end greater than start, and end within source duration.
- Sequence identity includes generation IDs and trim ranges, preventing reuse of a render made from different edit points.
- Trimmed exports force a precise transcode path rather than keyframe-dependent stream copy.
- Export Manifest records each shot's trim start/end in `timeline[]`.
- Preview POST validates the edit and returns a sequence key; export must submit the same key to prevent stale edits.

## Validation

- `tests/test_review_cut.py`: 4 tests for manifest hashes, missing source, selected-take precedence, trim identity and invalid ranges.
- Full Python suite: 227 tests passed.
- Python compileall, JavaScript syntax check and `git diff --check` passed.
- Local FFmpeg integration and browser E2E remain to be run.

## Remaining

- Drag reorder, split, transitions and keyframe editing.
- Multi-track audio, music/dialogue/ambience/SFX gain and fade automation.
- Export profiles and full QC matrix.
