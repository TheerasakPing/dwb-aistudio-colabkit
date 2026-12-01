#!/usr/bin/env python3
"""Read-only HTTP performance baseline against the real bundled example projects."""
import argparse
import json
import math
import os
import platform
import resource
import statistics
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DEFAULT_PROJECT = "examples/second-verse"


def routes_for(project):
    base = f"/api/boards/{project}"
    return {
        "diagnostics": "/api/diagnostics",
        "project_catalog": "/api/boards",
        "board_graph": base,
        "continuity": base + "/continuity",
        "screenplay_outline": base + "/screenplay/outline",
        "asset_registry": base + "/assets",
        "agent_tasks": base + "/agents",
        "history": base + "/history",
    }


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * fraction) - 1)]


def fetch(url):
    started = time.perf_counter()
    # B310 is suppressed: requests target only the ephemeral 127.0.0.1 server.
    with urlopen(url, timeout=30) as response:  # nosec B310
        body = response.read()
        status = response.status
    return (time.perf_counter() - started) * 1000, len(body), status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=7)
    parser.add_argument("--project", default=DEFAULT_PROJECT, help="real project under examples/")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/reports/phase6-performance-baseline.json")
    args = parser.parse_args()
    if not 3 <= args.iterations <= 30:
        parser.error("--iterations must be between 3 and 30")
    project = Path(args.project)
    if project.is_absolute() or len(project.parts) != 2 or project.parts[0] != "examples" or ".." in project.parts:
        parser.error("--project must name a direct child of examples/")
    project_path = ROOT / project
    try:
        resolved_project = project_path.resolve(strict=True)
        resolved_project.relative_to((ROOT / "examples").resolve(strict=True))
    except (OSError, ValueError):
        parser.error("--project must be an existing directory inside examples/")
    if project_path.is_symlink() or not (resolved_project / "shots.json").is_file():
        parser.error("--project must be a non-symlink example with shots.json")
    project_name = project.as_posix()
    routes = routes_for(project_name)
    project_plan = json.loads((resolved_project / "shots.json").read_text(encoding="utf-8"))
    asset_files = [path for path in (resolved_project / "assets").rglob("*") if path.is_file()] if (resolved_project / "assets").is_dir() else []
    project_shape = {
        "shots": len(project_plan.get("shots", [])),
        "assets": len(asset_files),
        "asset_bytes": sum(path.stat().st_size for path in asset_files),
        "history_revisions": len(list((resolved_project / "history").glob("*.json"))) if (resolved_project / "history").is_dir() else 0,
    }

    import app
    started = time.perf_counter()
    server = app.create_server(ROOT, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        first_ms, _, status = fetch(base + routes["diagnostics"])
        if status != 200:
            raise RuntimeError("Diagnostics endpoint did not return HTTP 200")
        startup_ms = (time.perf_counter() - started) * 1000
        results = {}
        for name, route in routes.items():
            samples = []
            sizes = []
            statuses = []
            for _ in range(args.iterations):
                elapsed, size, code = fetch(base + route)
                samples.append(round(elapsed, 3))
                sizes.append(size)
                statuses.append(code)
            if set(statuses) != {200}:
                raise RuntimeError(f"{name} returned unexpected statuses: {statuses}")
            results[name] = {
                "samples_ms": samples,
                "median_ms": round(statistics.median(samples), 3),
                "p95_ms": round(percentile(samples, 0.95), 3),
                "response_bytes": max(sizes),
                "http_status": 200,
            }
        report = {
            "schema_version": 1,
            "measured_at": datetime.now(timezone.utc).isoformat(),
            "source": (
                "synthetic stress fixture expanded from examples/second-verse; read-only GET requests; no user data"
                if project_name == "examples/phase6-large-fixture"
                else "bundled real example project; read-only GET requests; no mock data"
            ),
            "project": project_name,
            "project_shape": project_shape,
            "iterations": args.iterations,
            "environment": {
                "platform": platform.platform(),
                "architecture": platform.machine(),
                "python": sys.version.split()[0],
                "cpu_count": os.cpu_count(),
                "max_rss_bytes": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)),
            },
            "server_startup_ms": round(startup_ms, 3),
            "first_diagnostics_ms": round(first_ms, 3),
            "routes": results,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
