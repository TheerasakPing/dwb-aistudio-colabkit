#!/usr/bin/env python3
"""Opt-in multi-GiB backup/restore smoke test; all generated data is temporary."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import dwb  # noqa: E402
import project_backup  # noqa: E402


MIB = 1024 * 1024
GIB = 1024 * MIB


def file_record(path: Path) -> dict[str, int | str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(MIB):
            size += len(chunk)
            digest.update(chunk)
    return {"size": size, "sha256": digest.hexdigest()}


def create_fixture(root: Path, size_gib: int, file_mib: int) -> tuple[int, int]:
    (root / "history").mkdir(parents=True)
    (root / "assets").mkdir()
    (root / "renders").mkdir()
    (root / "shots.json").write_text(
        json.dumps({
            "version": 1,
            "target": dwb.DEFAULT_TARGET,
            "title": f"{size_gib} GiB offline backup acceptance fixture",
            "shots": [],
        }),
        encoding="utf-8",
    )
    (root / "SCRIPT.md").write_text("# Offline backup acceptance fixture\n", encoding="utf-8")
    (root / "review.json").write_text(json.dumps({"status": "pending"}), encoding="utf-8")

    file_bytes = file_mib * MIB
    count_each = (size_gib * GIB + (2 * file_bytes) - 1) // (2 * file_bytes)
    for kind, folder, suffix in (
        ("asset", root / "assets", ".bin"),
        ("render", root / "renders", ".mp4"),
    ):
        for index in range(count_each):
            payload = hashlib.shake_256(f"{kind}-{index:04d}".encode()).digest(file_bytes)
            (folder / f"{kind}-{index:04d}{suffix}").write_bytes(payload)
    return count_each * 2, count_each * file_bytes * 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size-gib", type=int, default=2, help="total synthetic assets+renders size (default: 2)")
    parser.add_argument("--file-mib", type=int, default=16, help="size of each generated file (default: 16)")
    parser.add_argument("--work-dir", type=Path, help="scratch directory with at least 3x the fixture size free")
    args = parser.parse_args()
    if not 1 <= args.size_gib <= 8 or not 1 <= args.file_mib <= 128:
        parser.error("--size-gib must be 1..8 and --file-mib must be 1..128")

    scratch = args.work_dir or Path(tempfile.gettempdir())
    scratch.mkdir(parents=True, exist_ok=True)
    required_bytes = args.size_gib * GIB * 3 + 512 * MIB
    free_bytes = shutil.disk_usage(scratch).free
    if free_bytes < required_bytes:
        parser.error(
            f"need at least {required_bytes / GIB:.1f} GiB free in {scratch}; "
            f"found {free_bytes / GIB:.1f} GiB"
        )

    tracemalloc.start()
    with tempfile.TemporaryDirectory(dir=scratch, prefix=".dwb-multigb-backup-") as temporary:
        base = Path(temporary)
        source = base / "source-project"
        started = time.perf_counter()
        file_count, source_bytes = create_fixture(source, args.size_gib, args.file_mib)
        generation_seconds = time.perf_counter() - started
        print(f"Generated {source_bytes / GIB:.2f} GiB across {file_count} files", flush=True)

        archive = base / "backup.zip"
        started = time.perf_counter()
        created = project_backup.create_backup(
            source, archive, include_renders=True, project_id=f"stress/{args.size_gib}gib"
        )
        backup_seconds = time.perf_counter() - started

        started = time.perf_counter()
        inspected = project_backup.inspect_backup(archive)
        inspect_seconds = time.perf_counter() - started
        if not inspected.get("valid") or inspected.get("files") != created["files"]:
            raise RuntimeError(f"backup verification failed: {inspected}")

        with ZipFile(archive, "r") as bundle:
            manifest = json.loads(bundle.read(project_backup.BACKUP_MANIFEST).decode("utf-8"))
        if len(manifest["files"]) != created["files"]:
            raise RuntimeError("backup manifest file count does not match the source file count")

        restored = base / "restored-project"
        started = time.perf_counter()
        restored_result = project_backup.restore_backup(archive, restored)
        restore_seconds = time.perf_counter() - started
        if not restored_result.get("project_valid") or restored_result.get("files") != created["files"]:
            raise RuntimeError(f"restored project validation failed: {restored_result}")

        started = time.perf_counter()
        mismatches = [
            relative
            for relative, expected in manifest["files"].items()
            if file_record(restored / relative) != expected
        ]
        hash_seconds = time.perf_counter() - started
        if mismatches:
            raise RuntimeError(f"restored file hash mismatch: {mismatches[:10]}")

        _, peak_bytes = tracemalloc.get_traced_memory()
        report = {
            "status": "PASS",
            "fixture_gib": round(source_bytes / GIB, 2),
            "files": created["files"],
            "archive_bytes": archive.stat().st_size,
            "generation_seconds": round(generation_seconds, 1),
            "backup_seconds": round(backup_seconds, 1),
            "inspect_seconds": round(inspect_seconds, 1),
            "restore_seconds": round(restore_seconds, 1),
            "restored_hash_seconds": round(hash_seconds, 1),
            "restored_sha256_mismatches": len(mismatches),
            "python_tracemalloc_peak_mib": round(peak_bytes / MIB, 1),
        }
        print(json.dumps(report, indent=2), flush=True)

    tracemalloc.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
