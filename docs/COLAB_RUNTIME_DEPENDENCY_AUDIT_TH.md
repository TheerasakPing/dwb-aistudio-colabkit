# Colab Runtime Dependency Supply-Chain Audit (Thai)

วันที่ตรวจ: 6 ธันวาคม 2026
สถานะ: OPEN — ยังไม่ใช่ runtime security certification

## ขอบเขต
ตรวจ source ของ `live_worker.py` เฉพาะ `checkout()` และ `install_comfy()` รวมถึง requirements ของ upstream repositories ที่ pin commit ไว้ ไม่ได้เริ่ม Colab GPU และไม่ได้ติดตั้งโมเดลจริง

## Immutable source references
- ComfyUI H3: `6b747c0428c343e1417219641db93a4fb7cb69ae`
- ComfyUI Relay: `b27006af3d753e4a94cd703d9a2432b68a7e6865`
- VideoHelperSuite: `4ee72c065db22c9d96c2427954dc69e7b908444b`
- KJNodes (T4 recipe): `60cd6bc1870db94c6eeb05fbe455147a8e91c4e9`

## สิ่งที่ตรวจพบ
- Source repository และ custom-node checkout ใช้ commit SHA แบบ immutable
- Model download ตรวจ expected file size และ SHA-256 ก่อนเปลี่ยนชื่อไฟล์ `.part` เป็นไฟล์จริง
- ComfyUI และ custom nodes ติดตั้ง dependency ด้วย `pip install -r requirements.txt` จาก commit ที่ pin ไว้
- ไม่มี per-recipe lockfile, constraints file หรือ `--require-hashes` สำหรับ dependency graph ของ Colab
- Root `requirements.txt` ที่ผ่าน `pip-audit` ไม่ครอบคลุม dependency graph ชุดนี้

## Exact pins ที่พบใน upstream requirements
- H3: frontend 1.53.6, workflow templates 0.11.70, embedded docs 0.5.12, comfy-kitchen 0.2.36, comfy-aimdo 0.5.5
- Relay: frontend 1.59.10, workflow templates 0.11.118, embedded docs 0.5.17, comfy-kitchen 0.2.42, comfy-aimdo 0.6.0

## Floating direct requirements

### ComfyUI H3 / Relay
The following packages have no exact version pin in the checked requirements: `torch`, `torchsde`, `torchvision`, `einops`, `tokenizers`, `sentencepiece`, `pyyaml`, `scipy`, `tqdm`, `psutil`, `alembic`, `filelock`, `requests`, `blake3`, `spandrel`, `comfy-angle`; H3 also lists `Pillow` without a version.
Other entries use lower bounds or compatible-release ranges rather than exact versions (for example `numpy>=1.25.0`, `transformers>=4.50.3`, `aiohttp>=3.11.8`, `SQLAlchemy>=2.0.0`, `pydantic~=2.0`).

### Custom nodes
- VideoHelperSuite: `opencv-python`, `imageio-ffmpeg` — unpinned.
- KJNodes: `color-matcher`, `matplotlib`, `mss`, `opencv-python-headless` — unpinned; `pillow>=10.3.0` is a lower bound.
- Relay ComfyUI uses `Pillow>=10.1.0`; this is not an exact pin.

## Security impact
- The upstream source code is reproducible by commit, but the installed Python dependency graph can change as package indexes publish new versions.
- A clean root `pip-audit` result cannot be interpreted as a clean Colab runtime audit.
- `ffmpeg` and `ffprobe` are currently checked for presence, not pinned to a version or verified by checksum.
- No live Colab runtime or GPU was started during this audit.

## Fresh resolver vulnerability scan — 6 December 2026

Using `pip-audit 2.9.0` against the exact pinned-commit requirement files, with a fresh PyPI resolver snapshot:

- VideoHelperSuite full requirements graph: **no known vulnerabilities found**.
- KJNodes full requirements graph: **no known vulnerabilities found**.
- ComfyUI H3 non-GPU subset (26 direct requirements): **no known vulnerabilities found**.
- ComfyUI Relay non-GPU subset (26 direct requirements): **no known vulnerabilities found**.

For the H3/Relay subset scans, GPU/model stack packages were deliberately excluded: `torch`, `torchvision`, `torchsde`, `kornia`, `spandrel`, `comfy-angle`, `comfy-kitchen` and `comfy-aimdo`. The scans used current resolver results and did not produce a committed lockfile or hash-pinned Colab runtime. These are useful partial results, not proof that the live Colab environment is vulnerability-free.

## Required closure before GPU
1. Resolve H3, Relay and T4 dependency sets separately for the intended Colab Python/CUDA/Torch baseline; do not combine incompatible recipes into one lock.
2. Produce exact per-recipe constraints/lock data, including transitive versions and hashes where supported.
3. Run vulnerability audit against the resolved runtime packages and record the resolver output; explicitly preserve the Colab GPU Torch build.
4. Record Python, Torch/CUDA, ComfyUI/custom-node commit SHAs, pip freeze and FFmpeg/ffprobe versions in a runtime provenance manifest.
5. Validate installation in a CPU-only/preflight environment first. The real GPU render remains the final gate after Offline, Security, Native Installation and RC acceptance.

**Decision:** keep Colab runtime supply-chain acceptance OPEN. Do not mark Security complete or Production Ready based only on the root dependency audit.

## Follow-up hardening — 7 December 2026

`live_worker.py` now snapshots the already-installed Colab versions of `torch`, `torchvision`, `torchaudio` and `triton` into a temporary pip constraints file before installing ComfyUI or custom-node requirements. Every upstream requirements install receives that constraint file. If `torch` is absent, setup fails closed instead of allowing pip to choose a new Torch build. The temporary constraints file is removed after installation and does not alter the user's Drive or project files.

Validation:
- Three focused tests cover exact preservation of installed CUDA-tagged Torch versions, fail-closed behavior when Torch is absent, and forwarding the constraints to each upstream pip install.
- Focused worker path/cancellation/runtime tests: **9/9 PASS**.
- Full local regression suite: **326 tests, PASS; one platform-inapplicable Windows launcher test skipped**.
- `compileall` and `git diff --check`: PASS.

Boundary remains OPEN: this prevents ComfyUI/custom-node pip installs from silently replacing the Colab-provided Torch stack, but it does not lock every other transitive dependency or provide wheel hashes. H3, Relay and T4 still require separate complete resolved lock data, vulnerability scans, and runtime provenance before security acceptance. No Colab session, GPU, model download or render was started.

## Follow-up hardening — recipe selection and installer behavior

A second source review confirmed the profile-to-source mapping:
- H3 L4: ComfyUI commit `6b747c0…` + VideoHelperSuite commit `4ee72c0…`.
- T4 preview: the same H3 ComfyUI + VideoHelperSuite, plus KJNodes commit `60cd6bc…`.
- RelayVSR L4: ComfyUI commit `b27006a…` + VideoHelperSuite commit `4ee72c0…`.

The worker now rejects an unknown recipe before cloning repositories or invoking pip. Pip installs are explicitly non-interactive and disable the pip version check, avoiding an unattended Colab setup hanging on an input prompt. These changes do not claim to solve the remaining floating/transitive dependency issue.

Validation: focused worker path/cancellation/runtime tests **11/11 PASS**. Full suite and GitHub Actions are required again for this follow-up commit. No GPU, Colab session or model download was started.

## Follow-up hardening — ComfyUI process lifecycle

The worker previously called `terminate()` during failed setup and shutdown but did not always wait for the child process to exit before unmounting Drive or releasing the Colab runtime. A shared shutdown helper now requests graceful termination, waits, and escalates to `kill()` only if the process exceeds the timeout. It is used for setup failures, recipe switches and worker shutdown. Tests cover graceful exit, timeout escalation and already-exited processes.

Validation: focused worker tests **14/14 PASS**. Full suite and CI are required for this follow-up commit. This is process cleanup hardening; it does not close the remaining dependency lock or GPU runtime acceptance gates.

## Runtime provenance capture

After a recipe's pinned repositories and requirements have been installed, the worker now writes `/content/dwbkit/runtime-provenance.json`. The manifest records the selected recipe, Python version, installed distribution names/versions, Colab GPU stack versions, exact Git HEADs for ComfyUI/custom nodes, and FFmpeg/ffprobe version strings. This creates auditable evidence from the actual Colab environment without starting a render. It is a provenance snapshot, not a hash-locked requirements file; dependency lock and hash verification remain open.

Validation: a focused test verifies the manifest structure, package versions, GPU versions and source revisions. No Colab runtime was started locally and no GPU work was performed.


## Hash-locked per-recipe dependency sets — 7 December 2026

Pinned source requirement inputs were cloned and inspected at the exact immutable commits above. New resolver outputs and their source inputs are committed under `requirements/colab/runtime-cp311-linux-x86_64/` and `requirements/colab/runtime-cp312-linux-x86_64/`:

| Recipe | CPython 3.11 packages / hashes | CPython 3.12 packages / hashes |
|---|---:|---:|
| h3 | 104 / 2,226 | 104 / 2,220 |
| relay | 105 / 2,228 | 105 / 2,222 |
| t4 | 117 / 2,575 | 117 / 2,567 |

The locks target CPython 3.11 and 3.12 / Linux x86_64 (`manylinux_2_28`), with a separate resolved output for each Python minor version. Every emitted distribution is pinned exactly and has SHA-256 hashes. Source requirement inputs are stored beside the generated locks to make resolution reviewable. H3 and Relay include ComfyUI plus VideoHelperSuite; T4 includes those sources plus KJNodes. T4 uses `opencv-python-headless` instead of the GUI OpenCV distribution to avoid installing two distributions that populate the same `cv2` namespace in the headless Colab runtime.

`torch`, `torchvision`, `torchaudio` and `triton` are deliberately supplied by the Colab GPU runtime and are not emitted into the hash locks. Before applying a lock, the worker snapshots their installed versions, fails closed if Torch is missing, and passes those versions as pip constraints. The worker now clones the exact source revisions without invoking their floating `pip install -r requirements.txt` commands, then installs the single selected recipe lock with `pip --require-hashes`. The generated notebook carries the three recipe locks for the matching Python minor version into `/content/dwbkit`; runtime setup rejects anything other than CPython 3.11 and 3.12 / Linux x86_64.

Vulnerability scan of the emitted lock entries using `pip-audit --no-deps --disable-pip`: H3, Relay and T4 each report **no known vulnerabilities found**. `--no-deps` is used because the lock is already the resolver's flattened transitive closure and includes Linux-only distributions which cannot be installed on the macOS authoring host. A dedicated Ubuntu / Python 3.11 GitHub Actions job repeats these audits. This scan does not audit the preinstalled Colab Torch/CUDA distributions; those are captured by runtime provenance and still require review against the actual Colab runtime.

**Acceptance boundary:** this materially closes the previous floating Python transitive-dependency gap for the pinned source inputs, but is not yet full runtime security acceptance. The lock has not yet been installed in an actual Colab runtime; Colab's actual Python/Torch/CUDA compatibility, system FFmpeg/FFprobe provenance, native library compatibility, model/node import and real render remain unverified. The T4 OpenCV headless substitution also requires live node smoke validation. Keep Security acceptance OPEN until those checks and the remaining desktop security review are accepted.


### Notebook bootstrap integrity — 7 December 2026

The generated Colab setup cell no longer embeds the multi-megabyte source/lock payload. It fetches the nine runtime files (three Python modules and six recipe/Python locks) from the immutable Git commit `6ac6ace01e9a3abb72e70990f27902b1ff9fc197`, enforces a 16 MiB per-file bound, verifies each file against a locally generated SHA-256 manifest, and only then writes it under `/content/dwbkit`. This keeps the notebook cell small while preserving commit pinning and content integrity. When runtime files or locks change, the pinned revision must be updated with the reviewed source commit and the generated manifest regenerated.
