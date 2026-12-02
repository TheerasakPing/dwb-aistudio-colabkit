"""Read-only performance smoke profile using the repository's real example projects.

This is a measurement artifact, not a hardware-independent performance gate.
It never modifies examples; backup archives are written only to a temporary folder.
"""
import argparse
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
