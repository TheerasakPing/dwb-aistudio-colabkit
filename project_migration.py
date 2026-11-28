"""Safe, backup-first migration of legacy DWB projects to Manifest v1."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import uuid

import dwb
from project_inspector import inspect_project


MANIFEST_NAME = "project.manifest.json"
SOURCE_FORMAT = "legacy-folder-v1"
CANONICAL_STORAGE = {
    "plan": "shots.json",
    "script": "SCRIPT.md",
    "review": "review.json",
    "history": "history/",
    "assets": "assets/",
}
DERIVED_STORAGE = {
    "board_markdown": "BOARD.md",
    "board_html": "BOARD.html",
    "h3_inputs": "h3_inputs.json",
}


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _normalize_timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("History timestamps must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _project_files(root):
    candidate = Path(root)
    if candidate.is_symlink():
        raise ValueError("Project/backup root must not be a symlink")
    root = candidate.resolve()
    files = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symlink is not allowed in migration source: {path.relative_to(root)}")
        if not path.is_file():
            continue
        resolved = path.resolve()
        if not resolved.is_relative_to(root):
            raise ValueError(f"Project file escapes project root: {path.relative_to(root)}")
        relative = path.relative_to(root).as_posix()
        files[relative] = _sha256_file(path)
    return dict(sorted(files.items()))


def _history_times(root):
    history_dir = Path(root) / "history"
    events = []
    for path in sorted(history_dir.glob("[0-9]" * 8 + ".json")):
        event = dwb.read_json(path)
        events.append(event)
    if not events:
        now = _utc_now()
        return now, now, "migration-time"
    first = _normalize_timestamp(events[0]["time"])
    latest = _normalize_timestamp(events[-1]["time"])
    return first, latest, "history-first-event"


def plan_manifest_migration(project_root):
    """Return a no-write migration plan. Never creates UUIDs or directories."""
    candidate = Path(project_root).expanduser()
    report = inspect_project(candidate)
    root = Path(report["project_root"])
    if not report["ok"] or not report["safe_for_migration"]:
        return {
            "status": "blocked",
            "project_root": str(root),
            "reasons": [item["code"] for item in report["issues"] if item["severity"] == "error"]
                       + (["pending_recovery"] if report["history"]["pending_marker"] else []),
        }
    if report["manifest"]["present"]:
        return {
            "status": "already_migrated" if report["manifest"]["valid"] else "blocked",
            "project_root": str(root),
            "reasons": [] if report["manifest"]["valid"] else ["manifest_invalid"],
        }
    try:
        files = _project_files(root)
        created_at, updated_at, created_at_source = _history_times(root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {
            "status": "blocked",
            "project_root": str(root),
            "reasons": ["unsafe_project_tree"],
            "detail": str(exc),
        }
    return {
        "status": "ready",
        "project_root": str(root),
        "manifest_path": str(root / MANIFEST_NAME),
        "manifest_version": 1,
        "project_schema_version": 1,
        "project_id": "generated-on-apply",
        "created_at": created_at,
        "updated_at": updated_at,
        "created_at_source": created_at_source,
        "history_count": report["history"]["count"],
        "asset_count": report["assets"]["count"],
        "file_count": len(files),
        "backup_required": True,
        "writes": [MANIFEST_NAME],
        "canonical_files_modified": False,
    }


def _manifest_bytes(project_id, created_at, updated_at, created_at_source, migrated_at):
    manifest = {
        "manifest_version": 1,
        "project_schema_version": 1,
        "project_id": project_id,
        "created_at": created_at,
        "updated_at": updated_at,
        "application": {"id": "dwb-aistudio-colabkit"},
        "storage": {
            "canonical": CANONICAL_STORAGE,
            "derived": DERIVED_STORAGE,
        },
        "migration": {
            "migrated_at": migrated_at,
            "source_format": SOURCE_FORMAT,
            "created_at_source": created_at_source,
        },
    }
    return (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def apply_manifest_migration(project_root, backup_directory):
    """Back up and verify the full project before atomically writing Manifest v1."""
    plan = plan_manifest_migration(project_root)
    if plan["status"] != "ready":
        raise ValueError("Project is not ready for migration: " + ", ".join(plan.get("reasons", [])))

    root = Path(plan["project_root"]).resolve()
    backup_root = Path(backup_directory).expanduser()
    if backup_root.is_symlink():
        raise ValueError("Backup directory must not be a symlink")
    backup_root = backup_root.resolve()
    if backup_root == root or backup_root.is_relative_to(root):
        raise ValueError("Backup directory must be outside the project root")
    if (root / MANIFEST_NAME).exists() or (root / MANIFEST_NAME).is_symlink():
        raise FileExistsError("Project manifest already exists")

    source_checksums = _project_files(root)
    backup_root.mkdir(parents=True, exist_ok=True)
    backup_id = uuid.uuid4().hex[:10]
    backup_path = backup_root / f"{root.name}-{backup_id}"
    metadata_path = backup_root / f"{root.name}-{backup_id}.migration.json"
    if backup_path.exists() or backup_path.is_symlink() or metadata_path.exists() or metadata_path.is_symlink():
        raise FileExistsError("Migration backup destination already exists")

    try:
        shutil.copytree(root, backup_path, symlinks=False)
        backup_checksums = _project_files(backup_path)
        if backup_checksums != source_checksums:
            raise ValueError("Backup checksum verification failed")
    except Exception:
        if backup_path.exists():
            shutil.rmtree(backup_path)
        raise

    try:
        created_at, updated_at, created_at_source = _history_times(root)
        migrated_at = _utc_now()
        project_id = str(uuid.uuid4())
        manifest_bytes = _manifest_bytes(
            project_id, created_at, updated_at, created_at_source, migrated_at
        )
        metadata = {
            "format": "dwb-migration-backup-v1",
            "project_root": str(root),
            "backup_path": str(backup_path),
            "manifest_path": str(root / MANIFEST_NAME),
            "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
            "project_id": project_id,
            "file_checksums": source_checksums,
        }
        dwb.save(
            metadata_path,
            (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
        if (root / MANIFEST_NAME).exists() or (root / MANIFEST_NAME).is_symlink():
            raise FileExistsError("Project manifest appeared during migration")
        dwb.save(root / MANIFEST_NAME, manifest_bytes)
        verified = inspect_project(root)
        if not verified["ok"] or not verified["manifest"]["valid"]:
            try:
                if hashlib.sha256((root / MANIFEST_NAME).read_bytes()).hexdigest() == metadata["manifest_sha256"]:
                    (root / MANIFEST_NAME).unlink()
            finally:
                raise ValueError("New manifest failed post-write validation")
        return {
            "status": "migrated",
            "project_root": str(root),
            "manifest_path": str(root / MANIFEST_NAME),
            "backup_path": str(backup_path),
            "backup_metadata": str(metadata_path),
            "project_id": project_id,
            "manifest_valid": True,
            "canonical_files_modified": False,
        }
    except Exception:
        # Keep a completed backup for forensic recovery; never delete source project files.
        raise


def verify_migration_backup(metadata_path):
    """Verify every backed-up file against the external migration sidecar."""
    metadata_path = Path(metadata_path).expanduser()
    if metadata_path.is_symlink() or not metadata_path.is_file():
        raise ValueError("Migration backup metadata is missing or unsafe")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("format") != "dwb-migration-backup-v1":
        raise ValueError("Unsupported migration backup metadata")
    backup_candidate = Path(metadata["backup_path"])
    if backup_candidate.is_symlink():
        raise ValueError("Migration backup directory is a symlink")
    backup = backup_candidate.resolve()
    metadata_root = metadata_path.resolve().parent
    if not backup.is_relative_to(metadata_root):
        raise ValueError("Migration backup path must remain inside the metadata directory")
    if not backup.is_dir():
        raise ValueError("Migration backup directory is missing or unsafe")
    actual = _project_files(backup)
    if actual != metadata.get("file_checksums"):
        raise ValueError("Migration backup checksum mismatch")
    return {
        "valid": True,
        "backup_path": str(backup),
        "file_count": len(actual),
        "project_root": metadata["project_root"],
    }


def rollback_manifest_migration(project_root, metadata_path):
    """Remove only the exact manifest created by migration; leave all other files untouched."""
    root_candidate = Path(project_root).expanduser()
    if root_candidate.is_symlink():
        raise ValueError("Project root must not be a symlink")
    root = root_candidate.resolve()
    metadata_path = Path(metadata_path).expanduser()
    verify_migration_backup(metadata_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if Path(metadata["project_root"]).resolve() != root:
        raise ValueError("Backup metadata belongs to a different project")
    manifest_path = root / MANIFEST_NAME
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Migrated manifest is missing or unsafe")
    actual = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    if actual != metadata.get("manifest_sha256"):
        raise ValueError("Manifest changed after migration; refusing automatic rollback")
    manifest_path.unlink()
    return {
        "status": "rolled_back",
        "manifest_removed": True,
        "canonical_files_modified": False,
        "backup_path": metadata["backup_path"],
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan_cmd = sub.add_parser("plan", help="Read-only migration dry-run")
    plan_cmd.add_argument("project", type=Path)
    apply_cmd = sub.add_parser("apply", help="Backup and create Manifest v1")
    apply_cmd.add_argument("project", type=Path)
    apply_cmd.add_argument("--backup-dir", required=True, type=Path)
    verify_cmd = sub.add_parser("verify-backup", help="Verify migration backup checksums")
    verify_cmd.add_argument("metadata", type=Path)
    rollback_cmd = sub.add_parser("rollback", help="Remove only the exact generated manifest")
    rollback_cmd.add_argument("project", type=Path)
    rollback_cmd.add_argument("--metadata", required=True, type=Path)
    args = parser.parse_args()

    if args.command == "plan":
        result = plan_manifest_migration(args.project)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(0 if result["status"] in ("ready", "already_migrated") else 1)
    if args.command == "apply":
        result = apply_manifest_migration(args.project, args.backup_dir)
    elif args.command == "verify-backup":
        result = verify_migration_backup(args.metadata)
    else:
        result = rollback_manifest_migration(args.project, args.metadata)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
