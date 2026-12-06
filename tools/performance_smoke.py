"""Read-only performance smoke profile using the repository's real example projects.

This is a measurement artifact, not a hardware-independent performance gate.
It never modifies examples; backup archives are written only to a temporary folder.
"""
import argparse
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import math
import platform
import statistics
import tempfile
import threading
import time
import tracemalloc
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path.cwd().resolve()
if not (ROOT / "app.py").is_file():
    ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "app.py").is_file():
    raise SystemExit(f"Repository root does not contain app.py: {ROOT}")
sys.path.insert(0, str(ROOT))

import app
import dwb
import project_backup
EXAMPLES = ("yuna", "second-verse")


def measure(function, repeats=8):
    samples = []
    result = None
    for _ in range(repeats):
        started = time.perf_counter()
        result = function()
        samples.append((time.perf_counter() - started) * 1000)
    ordered = sorted(samples)
    p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]
    return {
        "runs": repeats,
        "p50_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(p95, 3),
        "min_ms": round(ordered[0], 3),
        "max_ms": round(ordered[-1], 3),
        "last_result": result,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("performance-smoke.json"))
    parser.add_argument("--repeats", type=int, default=8)
    args = parser.parse_args()
    if not 3 <= args.repeats <= 50:
        raise SystemExit("--repeats must be between 3 and 50")

    projects = {}
    for slug in EXAMPLES:
        root = ROOT / "examples" / slug
        if not (root / "shots.json").is_file():
            raise SystemExit(f"Required real example is missing: {root}")
        projects[slug] = root

    report = {
        "schema_version": 1,
        "profile": "read-only-real-example-smoke",
        "platform": platform.platform(),
        "python": platform.python_version(),
        "architecture": platform.machine(),
        "repeats": args.repeats,
        "projects": {},
        "notes": [
            "Uses the checked-in examples/yuna and examples/second-verse projects.",
            "No example project files are changed.",
            "Backup archives are created only inside a temporary directory.",
            "Runtime .edit.lock files are intentionally excluded from backup and restore hash comparisons.",
            "GitHub-hosted runner timings are comparative smoke measurements, not end-user SLOs.",
        ],
    }

    server = app.create_server(ROOT, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        def read_catalog():
            with urlopen(base + "/api/boards", timeout=10) as response:
                if response.status != 200:
                    raise RuntimeError(f"Catalog returned HTTP {response.status}")
                return json.loads(response.read().decode("utf-8"))

        http_catalog = measure(read_catalog, args.repeats)
        report["http_catalog"] = {
            key: value for key, value in http_catalog.items() if key != "last_result"
        }
        report["http_catalog"]["project_count"] = len(http_catalog["last_result"])

        def concurrent_catalog():
            with ThreadPoolExecutor(max_workers=8) as executor:
                results = list(executor.map(lambda _: read_catalog(), range(32)))
            counts = {len(result) for result in results}
            if len(counts) != 1 or counts.pop() != report["http_catalog"]["project_count"]:
                raise RuntimeError("Concurrent catalog reads returned inconsistent project counts")
            return {"requests": len(results), "workers": 8}

        concurrent = measure(concurrent_catalog, max(3, args.repeats // 2))
        report["concurrent_http_catalog"] = {
            key: value for key, value in concurrent.items() if key != "last_result"
        }
        report["concurrent_http_catalog"].update(concurrent["last_result"])

        tracemalloc.start()
        for slug, project_root in projects.items():
            catalog = measure(
                lambda: app.catalog_entry(project_root, f"examples/{slug}"),
                args.repeats,
            )
            first_cover = catalog["last_result"]["covers"][0] if catalog["last_result"]["covers"] else None
            cover_metrics = None
            if first_cover:
                image_path = project_root / first_cover
                app.cover_jpeg.cache_clear()
                cold = measure(lambda: len(app.cover_jpeg(image_path)), 1)
                warm = measure(lambda: len(app.cover_jpeg(image_path)), args.repeats)
                cover_metrics = {
                    "cold_decode_ms": cold["max_ms"],
                    "warm_cache": {k: v for k, v in warm.items() if k != "last_result"},
                    "jpeg_bytes": warm["last_result"],
                }

            with tempfile.TemporaryDirectory(prefix="dwb-perf-") as temporary:
                archive = Path(temporary) / f"{slug}.zip"
                backup = measure(
                    lambda: project_backup.create_backup(
                        project_root, archive, include_renders=False,
                        project_id=f"examples/{slug}",
                    ),
                    1,
                )
                verification = measure(lambda: project_backup.inspect_backup(archive), 1)
                backup_metrics = {
                    "create_ms": backup["max_ms"],
                    "verify_ms": verification["max_ms"],
                    "archive_bytes": archive.stat().st_size,
                    "files": backup["last_result"].get("files"),
                    "verified": backup["last_result"].get("verified"),
                }

            report["projects"][slug] = {
                "catalog_entry": {k: v for k, v in catalog.items() if k != "last_result"},
                "shot_count": catalog["last_result"]["shots"],
                "cover": cover_metrics,
                "backup": backup_metrics,
            }

        # Exercise the catalog path with a larger metadata-only project without
        # touching checked-in examples or requiring synthetic image/media files.
        with tempfile.TemporaryDirectory(prefix="dwb-large-catalog-") as temporary:
            large_root = Path(temporary)
            large_plan = {
                "version": 1,
                "title": "Synthetic 1000-shot performance fixture",
                "shots": [
                    {"id": f"STRESS-{index:04d}", "title": f"Stress shot {index:04d}",
                     "seconds": 4, "references": [], "context": []}
                    for index in range(1000)
                ],
            }
            (large_root / "shots.json").write_text(
                json.dumps(large_plan, ensure_ascii=False), encoding="utf-8"
            )
            (large_root / "review.json").write_text(
                json.dumps({"status": "pending"}), encoding="utf-8"
            )
            large_catalog = measure(
                lambda: app.catalog_entry(large_root, "stress/1000-shots"),
                args.repeats,
            )
            if large_catalog["last_result"]["shots"] != 1000:
                raise RuntimeError("Large-project catalog did not account for all 1000 shots")
            report["large_project_catalog"] = {
                key: value for key, value in large_catalog.items() if key != "last_result"
            }
            report["large_project_catalog"]["shot_count"] = large_catalog["last_result"]["shots"]

        # Exercise backup with a sizeable synthetic asset/render tree. All files
        # are generated under a temporary directory and never touch example data.
        with tempfile.TemporaryDirectory(prefix="dwb-asset-stress-") as temporary:
            stress_root = Path(temporary) / "project"
            (stress_root / "history").mkdir(parents=True)
            assets_dir = stress_root / "assets"
            renders_dir = stress_root / "renders"
            assets_dir.mkdir()
            renders_dir.mkdir()
            (stress_root / "shots.json").write_text(
                json.dumps({
                    "version": 1, "target": dwb.DEFAULT_TARGET,
                    "title": "Synthetic asset stress fixture", "shots": [],
                }),
                encoding="utf-8",
            )
            (stress_root / "SCRIPT.md").write_text("# Synthetic asset stress fixture\n", encoding="utf-8")
            (stress_root / "review.json").write_text(
                json.dumps({"status": "pending"}), encoding="utf-8"
            )
            asset_count, render_count = 512, 128
            asset_bytes, render_bytes = 8192, 65536
            for index in range(asset_count):
                payload = hashlib.shake_256(f"asset-{index}".encode()).digest(asset_bytes)
                (assets_dir / f"reference-{index:04d}.bin").write_bytes(payload)
            for index in range(render_count):
                payload = hashlib.shake_256(f"render-{index}".encode()).digest(render_bytes)
                (renders_dir / f"take-{index:04d}.mp4").write_bytes(payload)
            source_bytes = asset_count * asset_bytes + render_count * render_bytes
            stress_archive = Path(temporary) / "asset-stress.zip"
            created = measure(
                lambda: project_backup.create_backup(
                    stress_root, stress_archive, include_renders=True,
                    project_id="stress/synthetic-assets",
                ),
                1,
            )
            checked = measure(lambda: project_backup.inspect_backup(stress_archive), 1)
            restored_root = Path(temporary) / "asset-stress-restored"
            restored = measure(
                lambda: project_backup.restore_backup(stress_archive, restored_root),
                1,
            )

            def file_hashes(root):
                return {
                    path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in root.rglob("*")
                    if path.is_file() and path.relative_to(root).as_posix() != ".edit.lock"
                }

            source_hashes = file_hashes(stress_root)
            restored_hashes = file_hashes(restored_root)
            source_only = sorted(set(source_hashes) - set(restored_hashes))
            restored_only = sorted(set(restored_hashes) - set(source_hashes))
            hash_mismatches = sorted(
                name for name in set(source_hashes) & set(restored_hashes)
                if source_hashes[name] != restored_hashes[name]
            )
            restore_verified = (
                restored["last_result"]["project_valid"]
                and not source_only and not restored_only and not hash_mismatches
            )
            report["synthetic_asset_render_backup"] = {
                "asset_count": asset_count,
                "render_count": render_count,
                "source_bytes": source_bytes,
                "archive_bytes": stress_archive.stat().st_size,
                "create_ms": created["max_ms"],
                "verify_ms": checked["max_ms"],
                "restore_ms": restored["max_ms"],
                "files": created["last_result"].get("files"),
                "restore_files": restored["last_result"].get("files"),
                "verified": checked["last_result"].get("valid"),
                "restore_verified": restore_verified,
                "project_valid": restored["last_result"]["project_valid"],
                "source_only": source_only,
                "restored_only": restored_only,
                "hash_mismatches": hash_mismatches,
            }
            if not report["synthetic_asset_render_backup"]["verified"]:
                raise RuntimeError("Synthetic asset/render backup verification failed")
            if not restore_verified:
                raise RuntimeError("Synthetic asset/render restore mismatch: " + json.dumps(report["synthetic_asset_render_backup"], ensure_ascii=False))

        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        report["python_peak_traced_bytes"] = peak
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
