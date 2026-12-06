# Phase 3 — Production Engine

วันที่เริ่มดำเนินงาน: 2026-11-28  
Repository: `TheerasakPing/dwb-aistudio-colabkit`  
Branch: `dev`  
สถานะ: **พร้อมเข้าสู่ Real Colab GPU Integration — offline implementation, regression และ CI ผ่านแล้ว; รอผู้ใช้เปิด Google Colab Runtime จริงและอนุมัติ GPU**

## 1. ขอบเขตและข้อห้าม

- พัฒนาบน `dev` เท่านั้น ห้ามแก้ `main` และต้องรักษา upstream `sphakanin/dwb-aistudio-colabkit`
- รักษา `dwb.py`, Board, `graph.py`, H3 prompt compiler, Colab notebook, `live_queue.py`, `live_worker.py`, RelayVSR และโครงสร้างโปรเจกต์เดิม
- ไม่สร้าง mock provider หรืออ้างว่ารัน GPU/Colab จริงเมื่อทดสอบเพียง local fixture
- ผู้ใช้เป็นผู้เปิด Notebook, อนุญาต Drive/GPU และกด Run เอง ระบบห้ามเริ่ม GPU job โดยอัตโนมัติ
- API key / token / cookie ห้ามอยู่ใน manifest, project files, logs หรือ Git
- Input assets เป็น content-addressed files; manifest ต้อง pin hash ของ input และ output

## 2. Architecture contract

`GenerationProvider` คือขอบเขตระหว่าง Production Engine กับ backend โดย provider ต้องเปิดเผย:

- `provider_id`, `version`, `display_name`
- `capabilities` ที่ไม่เป็นความลับ
- `prepare(project_root, shot, job_id, seed, gpu_profile)` ซึ่งคืน immutable request snapshot
- `public_descriptor()` สำหรับ UI/API โดยไม่มี credentials

Provider แรกคือ `h3-colab` ซึ่งต้องใช้ `graph.compile_shot()` และสูตร `live_recipe.py` เดิม ไม่เปลี่ยน prompt semantics, recipe identifiers, reference order หรือ Colab notebook protocol

`generation_manifest.py` สร้าง manifest หลังรับผลสำเร็จ โดยเก็บ generation ID, provider/version, project revision, shot/take, parent generation, recipe/GPU/seed, input asset hashes และ output SHA-256/ขนาดไฟล์ Manifest เป็น immutable; การ replay receipt หลัง crash ต้อง idempotent และไม่เปลี่ยน lineage

## 3. งานที่ทำแล้วใน slice แรก

- [x] เพิ่ม provider protocol และ registry (`providers/base.py`, `providers/__init__.py`)
- [x] เพิ่ม H3 + Colab adapter ที่คง raw prompt/recipe เดิม พร้อมตรวจ asset path, symlink และ SHA-256
- [x] ผูก `live_queue` เข้ากับ adapter โดยยังคง request format ที่ Colab worker เดิมอ่านได้
- [x] เพิ่ม generation manifest และ parent lineage สำหรับงาน upscale
- [x] เพิ่ม tests สำหรับ provider contract, L4/T4 recipe selection, input hash, manifest immutability และ replay recovery
- [x] เพิ่ม queue integration test จำลอง receipt/file จาก worker โดยไม่อ้างว่าเป็น GPU execution จริง
- [x] เพิ่ม Retry สำหรับงาน H3 ที่ failed โดยใช้ request snapshot/seed/input hashes เดิม แต่สร้าง generation ID ใหม่และบันทึก retry lineage
- [x] Retry idempotent ต่อการกดซ้ำ, นับ attempt ต่อเนื่อง และรองรับ legacy queue records ที่ยังไม่มี provider metadata โดยตรวจ content hash ก่อน
- [x] แสดง Retry action ในหน้าประวัติเทค โดยเปิดใช้เมื่อ Notebook พร้อมและเป็น session ปัจจุบัน

## 3.4.1 Queue priority scheduling — 5 December 2026

Live Colab now supports bounded, stable render priorities:

- `High` = 1, `Normal` = 0 (default), `Low` = -1; all other API values are rejected.
- Queued jobs are dispatched by priority descending, then FIFO by creation time. Already-sending/running jobs are never preempted.
- The UI displays the same queued order and shows High/Low labels; Thai and English labels are covered by Chromium E2E.
- Jobs from older queue state without a priority field are treated as Normal. Retry and chained 2× jobs preserve the source priority.
- Regression coverage: `test_enqueue_persists_valid_priority_and_rejects_invalid_values`, `test_scheduler_dispatches_priority_then_preserves_fifo_within_level`, and `test_duplicate_request_id_is_idempotent`.

Workflow #272 Chromium accessibility E2E and the Windows/Ubuntu Python matrix passed this priority slice. The final UI queue-order refinement is covered by Workflow #273 Chromium E2E; macOS matrix jobs are still queued, so full cross-platform acceptance remains open.

## 3.5 Offline worker path hardening — 5 December 2026

The Colab worker now validates its session and Drive destination before creating any directory:

- Session IDs must be exactly 32 lowercase hexadecimal characters.
- Relative Drive folders are normalized to `/` separators and reject empty, `.`, `..`, absolute, control-character, Windows-reserved and trailing-dot/space components.
- The resolved session directory must remain under the resolved mounted My Drive root; symlink escapes are rejected.
- Added `tests/test_live_worker_paths.py` for valid Windows-style separators, invalid session tokens, traversal/absolute/reserved paths and symlink escape.
- The six Python OS/version jobs passed these tests on Windows, macOS and Ubuntu with Python 3.11/3.12 in Workflow #257.

This is an offline path-validation test only. It does not mount Google Drive, connect to Colab, launch a notebook or start a GPU job.

Evidence: [Workflow #257](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47536229676).

## 4. งานคงเหลือก่อน Phase 3 จะผ่าน

- [x] Asset browser: search/filter/preview/metadata จาก Asset Registry จริง พร้อมสถานะ orphan/missing/hash mismatch และข้อมูล role/shot usage
- [x] Prompt Builder แยก Positive / Negative / Camera / Motion / Dialogue / Sound; เก็บ `prompt_format=structured_v1` แยกจาก legacy fields และ compile ผ่าน H3-compatible prompt path โดยไม่เปลี่ยน output ของ legacy shot
  - มี unit tests ตรวจ legacy output, structured fields และ fallback fields; เพิ่ม real-browser E2E ตรวจบันทึกข้อมูลและ H3 compiled prompt
- [x] Reference graph UI แสดง `input` กับ `context` แยกชนิดชัดเจน: เส้นทึบ/ป้าย H3 สำหรับอินพุต และเส้นประ/ป้าย Context สำหรับบริบทที่ไม่ส่งเข้า H3; เพิ่มคำอธิบายบนกระดานและ tests ตรวจการแยก semantics/backward compatibility
- [x] Queue 2.0: manual retry policy, render timeout และ restart recovery ผ่าน offline regression tests; รอหลักฐาน runtime จริง
  - Retry แบบ manual สำหรับ H3 failed job ผ่านแล้ว; ตรวจ input hash ก่อน enqueue ใหม่, กัน duplicate retry และนับ attempt ต่อเนื่อง
  - [x] Running cancellation handshake: แอป publish `cancel.json`; Worker ตรวจ marker ก่อนเริ่มและระหว่าง polling ComfyUI, ส่ง `/interrupt` แบบ cooperative และคืน `result.json` สถานะ `cancelled`; แอปรอ receipt ก่อนปิดสถานะ
  - ขอบเขต: ComfyUI อาจหยุด GPU node ปัจจุบันไม่ทันที; handshake นี้ตรวจการรับคำสั่งและผลลัพธ์จาก Worker ไม่ใช่ hard kill ที่รับประกันเวลาหยุด
  - [x] Configurable concurrency: `DWBKIT_MAX_CONCURRENT` จำกัด 1–8 งาน โดยค่าเริ่มต้นยังเป็น serial
  - [x] Dispatch lease ใช้เฉพาะช่วงก่อน publish request; ไม่ใช่ render timeout และไม่ reclaim งานที่ Colab อาจได้รับแล้ว
  - [x] Restart recovery: ค้นหา heartbeat ของ Worker ใหม่; งานที่ยังไม่ publish ย้ายไป Worker ใหม่ได้; งานที่ publish/claim แล้วแต่ไม่มี receipt จะถูกทำเครื่องหมาย failed พร้อมเตือนผลลัพธ์ไม่แน่นอนและห้าม dispatch ซ้ำอัตโนมัติ
  - [x] Render timeout: ComfyUI polling จำกัดเวลา 3,600 วินาที; เมื่อหมดเวลาส่ง failed receipt และ retire Worker เพื่อไม่ให้ GPU state ที่ไม่แน่นอนรับงานถัดไป
- [x] UI แสดง Generation Manifest ของเทคที่มี manifest จริง พร้อม provider/version, revision, recipe/GPU/seed, parent lineage และ input/output hash
- [x] UI แสดง error/recovery guidance สำหรับ cancellation, restart unknown outcome และ retry safety
- [x] Browser E2E บน Chromium จริง ครอบคลุม Story Assistant และ Asset Browser: upload asset → registry → search → preview
- [ ] ทดสอบ H3/Colab กับ session จริงโดยผู้ใช้เป็นผู้อนุมัติ GPU และบันทึกหลักฐานผลลัพธ์ — ขั้นตอน: `COLAB_GPU_INTEGRATION_RUNBOOK_TH.md` (BLOCKED: ต้องมี Google Colab session/GPU จริงจากผู้ใช้)
- [x] Cross-platform CI หลัง implementation slice นี้ (Python 3.11/3.12 × Windows/macOS/Ubuntu)

## 5. เกณฑ์ตรวจรับ Phase 3

1. H3/Colab workflow เดิมยังใช้ได้โดยไม่เปลี่ยน protocol ที่ worker คาดหวัง
2. Queue jobs มี identity, idempotency, retry/cancel/timeout/concurrency และ recovery ที่ทดสอบได้
3. Generation manifest ระบุ input/output hashes และ lineage ตรงกับไฟล์จริง
4. อย่างน้อยหนึ่ง adapter ผ่าน integration test กับ backend จริง (ไม่ใช่ mock)
5. ไม่มี secret ใน repository และไม่มี GPU execution ที่เริ่มโดยไม่ได้รับอนุญาต
6. Local tests, CI matrix, browser E2E และ evidence report ผ่านก่อนเสนอผู้ใช้ตรวจรับ

## 6. หลักฐานตรวจสอบ

- Local ล่าสุด: `.venv/bin/python -m unittest discover -s tests -q` — 223/223 PASS (23.956s) หลังแก้ fixture ให้ timestamp ของ Worker ใหม่ชัดเจน
- Prompt Builder unit tests: 4/4 PASS; Reference Graph tests: 4/4 PASS; Browser E2E สำหรับ Story Assistant / Prompt Builder / Asset Browser / Manifest ผ่านใน implementation slices ก่อนหน้า
- Python: `.venv/bin/python -m compileall -q .` — PASS (ตรวจในรอบนี้)
- JavaScript: `node --check web/live.js` — PASS (ตรวจในรอบนี้)
- `git diff --check` — PASS (ตรวจในรอบนี้)
- GitHub Actions: run `46226681697` พบ Windows Python 3.11/3.12 fail ที่ test fixture timestamp; แก้แล้วใน commit `c718a8cd8f4179f109d39295d7d97aff2e311ba7`; run `46227027250` กำลังตรวจใหม่ (ห้ามนับว่าผ่านจนกว่าจะ completed/success)
- Real-browser E2E: Chromium / Playwright — Story create/approve/reject, Asset upload/registry/search/preview และ Generation Manifest view จาก fixture ที่ระบุชัดว่าไม่ใช่ GPU run PASS, zero browser errors

## Offline Colab notebook preflight — Workflow #304

Exact commit: `46b9c4988ca30b85b24e073b3b367cd354409b43`; Workflow #304 completed 12/12 jobs PASS across Windows, macOS and Ubuntu with Python 3.11/3.12.

New `tests/test_live_notebook.py` coverage verifies:
- Generated notebook metadata is scoped to the project and current 32-hex Session ID.
- Drive folder paths reject traversal and unsafe components.
- Notebook explicitly mounts Drive and passes the current Session ID / configured relative folder to the Worker.
- No Google API keys, access tokens, refresh tokens or Cookie headers are embedded in generated notebook source.

Evidence: [Workflow #304](https://github.com/TheerasakPing/dwb-aistudio-colabkit/actions/runs/47599750590).

This remains offline generation/security validation only. It does not mount Google Drive, connect to Colab, detect a real GPU, download H3/RelayVSR weights or execute a render. The user-approved live GPU run remains the final Phase 3 gate.

## 7. ขั้นตอนทดสอบ Colab จริง

- Runbook: [`COLAB_GPU_INTEGRATION_RUNBOOK_TH.md`](COLAB_GPU_INTEGRATION_RUNBOOK_TH.md)
- Notebook ถูกสร้างแบบ dynamic ต่อ Session ผ่าน API ไม่ได้เก็บเป็น `.ipynb` คงที่ใน repository
- Playwright ไม่ได้ติดตั้งใน runtime ที่ใช้ตรวจรอบล่าสุด จึงยังไม่ได้รัน Browser E2E ซ้ำในรอบนี้; ผล Browser E2E ก่อนหน้าคงเป็นหลักฐานของ implementation slices ก่อนหน้าเท่านั้น

## 8. ข้อจำกัดของหลักฐานในปัจจุบัน

การทดสอบ H3 ในรอบนี้เป็น offline adapter/queue contract test และจำลอง worker receipt เพื่อยืนยันการ map ไฟล์กับ manifest เท่านั้น ยังไม่ได้เชื่อม Google Colab หรือ GPU จริง จึงยังไม่ถือว่า Phase 3 ผ่าน
