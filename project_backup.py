"""Versioned, checksum-verified project backup and safe staged restore."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tempfile
import uuid
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

import dwb
from project_inspector import inspect_project


BACKUP_FORMAT_VERSION = 1
BACKUP_MANIFEST = "backup-manifest.json"
MAX_BACKUP_FILES = 100_000
MAX_BACKUP_BYTES = 20 * 1024 * 1024 * 1024
MAX_BACKUP_MANIFEST_BYTES = 16 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024
TOP_LEVEL_FILES = {
    "shots.json", "SCRIPT.md", "review.json", "project.manifest.json",
    "project.json", "BOARD.md", "BOARD.html", "h3_inputs.json",
}
TREE_DIRECTORIES = {"history", "assets", "renders", "proposals", ".agents"}
WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _safe_relative(value):
    if (not isinstance(value, str) or not value or "\\" in value or "\x00" in value
            or value.startswith("/") or value.endswith("/")):
        raise ValueError("Backup contains an unsafe relative path")
    parts = value.split("/")
    if any(part in ("", ".", "..") or part.endswith((".", " ")) for part in parts):
        raise ValueError("Backup contains an unsafe relative path")
    if any(":" in part for part in parts):
        raise ValueError("Backup contains a drive-qualified or alternate-stream path")
    for part in parts:
        stem = part.split(".", 1)[0].upper()
        if stem in WINDOWS_RESERVED:
            raise ValueError("Backup contains a reserved path component")
    return PurePosixPath(*parts)


def _project_root(value):
    candidate = Path(value).expanduser()
    if candidate.is_symlink():
        raise ValueError("Project root must not be a symlink")
    root = candidate.resolve()
    if not root.is_dir():
        raise ValueError("Project root does not exist or is not a directory")
    return root


def _selected_files(root, include_renders):
    if (root / ".pending.json").exists() or (root / ".pending.json").is_symlink():
        raise ValueError("Project has a pending transaction; recover it before backup")
    for name in ("shots.json", "SCRIPT.md", "review.json"):
        path = root / name
        if path.is_symlink() or not path.is_file() or path.resolve().parent != root:
            raise ValueError(f"Required project file is missing or unsafe: {name}")
    for name in ("history", "assets"):
        path = root / name
        if path.is_symlink() or not path.is_dir() or path.resolve().parent != root:
            raise ValueError(f"Project directory is missing or unsafe: {name}")

    selected = {}
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        first = relative.split("/", 1)[0]
        if path.is_symlink():
            raise ValueError(f"Symlink is not allowed in backup source: {relative}")
        if relative == ".edit.lock":
            continue
        if first == "renders" and not include_renders:
            continue
        parts = relative.split("/")
        allowed = (relative in TOP_LEVEL_FILES if len(parts) == 1
                   else first in TREE_DIRECTORIES)
        if not allowed or not path.is_file():
            continue
        if path.resolve().parent != root and not path.resolve().is_relative_to(root):
            raise ValueError(f"Project file escapes project root: {relative}")
        _safe_relative(relative)
        selected[relative] = path
    if not selected:
        raise ValueError("Project contains no backup data")
    if len(selected) > MAX_BACKUP_FILES:
        raise ValueError("Project contains too many files for a backup")
    return dict(sorted(selected.items()))


def _file_record(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
            size += len(chunk)
    return {"size": size, "sha256": digest.hexdigest()}


def create_backup(project_root, destination, *, include_renders=False, project_id=None):
    """Create a versioned ZIP backup, verify it, then atomically publish it."""
    if type(include_renders) is not bool:
        raise ValueError("include_renders must be true or false")
    if project_id is not None and (not isinstance(project_id, str) or not project_id or len(project_id) > 512):
        raise ValueError("project_id must be a non-empty string of at most 512 characters")
    root = _project_root(project_root)
    candidate = Path(destination).expanduser()
    if candidate.is_symlink():
        raise ValueError("Backup destination must not be a symlink")
    if candidate.suffix.lower() != ".zip" or not candidate.name:
        raise ValueError("Backup destination must use the .zip extension")
    parent = candidate.parent.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    output = parent / candidate.name
    if output == root or output.is_relative_to(root):
        raise ValueError("Backup destination must be outside the project root")
    if output.exists() or output.is_symlink():
        raise FileExistsError("Backup destination already exists")

    temporary = None
    try:
        lock_path = root / ".edit.lock"
        if lock_path.is_symlink() or (lock_path.exists() and not lock_path.is_file()):
            raise ValueError("Project lock file is unsafe")
        with dwb.locked(root):
            files = _selected_files(root, include_renders)
            records = {name: _file_record(path) for name, path in files.items()}
            total_size = sum(item["size"] for item in records.values())
            if total_size > MAX_BACKUP_BYTES:
                raise ValueError("Project exceeds the maximum backup size")
            manifest = {
                "backup_format_version": BACKUP_FORMAT_VERSION,
                "created_at": _utc_now(),
                "project_name": root.name,
                "project_id": project_id,
                "include_renders": include_renders,
                "files": records,
            }
            with tempfile.NamedTemporaryFile(
                dir=parent, prefix=".project-backup-", suffix=".tmp", delete=False
            ) as stream:
                temporary = Path(stream.name)
            with ZipFile(temporary, "w", ZIP_DEFLATED, compresslevel=6) as archive:
                for name, path in files.items():
                    archive.write(path, name)
                archive.writestr(
                    BACKUP_MANIFEST,
                    json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
                )
        verify = inspect_backup(temporary)
        if not verify["valid"]:
            raise ValueError("Backup verification failed")
        if output.exists() or output.is_symlink():
            raise FileExistsError("Backup destination appeared during backup")
        temporary.replace(output)
        return {
            "status": "created",
            "backup_path": str(output),
            "files": verify["files"],
            "bytes": verify["bytes"],
            "include_renders": include_renders,
            "verified": True,
        }
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _check_member(info):
    name = _safe_relative(info.filename)
    if info.is_dir():
        raise ValueError("Backup directory entries are not allowed")
    mode = info.external_attr >> 16
    file_type = stat.S_IFMT(mode)
    if file_type not in (0, stat.S_IFREG):
        raise ValueError("Backup contains a symlink or special file")
    if info.flag_bits & 0x1:
        raise ValueError("Encrypted backup entries are not supported")
    return name


def _verify_archive(archive):
    infos = archive.infolist()
    if len(infos) > MAX_BACKUP_FILES + 1:
        raise ValueError("Backup contains too many entries")
    names = {}
    folded_names = set()
    for info in infos:
        _check_member(info)
        folded = info.filename.casefold()
        if info.filename in names or folded in folded_names:
            raise ValueError("Backup contains duplicate or case-colliding paths")
        folded_names.add(folded)
        names[info.filename] = info
    if BACKUP_MANIFEST not in names:
        raise ValueError("Backup manifest is missing")
    manifest_info = names[BACKUP_MANIFEST]
    if manifest_info.file_size > MAX_BACKUP_MANIFEST_BYTES:
        raise ValueError("Backup manifest is too large")
    try:
        manifest = json.loads(archive.read(manifest_info).decode("utf-8"))
    except (UnicodeDecodeError, ValueError, BadZipFile) as exc:
        raise ValueError("Backup manifest is invalid") from exc
    if (not isinstance(manifest, dict)
            or type(manifest.get("backup_format_version")) is not int
            or manifest.get("backup_format_version") != BACKUP_FORMAT_VERSION):
        raise ValueError("Unsupported backup format version")
    if not isinstance(manifest.get("project_name"), str) or not manifest["project_name"]:
        raise ValueError("Backup project name is invalid")
    if not isinstance(manifest.get("created_at"), str):
        raise ValueError("Backup creation timestamp is invalid")
    try:
        created_at = datetime.fromisoformat(manifest["created_at"].replace("Z", "+00:00"))
        if created_at.tzinfo is None:
            raise ValueError("timezone is required")
    except ValueError as exc:
        raise ValueError("Backup creation timestamp is invalid") from exc
    if type(manifest.get("include_renders")) is not bool:
        raise ValueError("Backup render policy is invalid")
    project_id = manifest.get("project_id")
    if project_id is not None and (not isinstance(project_id, str) or not project_id or len(project_id) > 512):
        raise ValueError("Backup project ID is invalid")
    records = manifest.get("files")
    if not isinstance(records, dict) or len(records) > MAX_BACKUP_FILES:
        raise ValueError("Backup file index is invalid")
    if set(names) != set(records) | {BACKUP_MANIFEST}:
        raise ValueError("Backup entries do not match the checksum manifest")
    record_paths = set(records)
    for name in record_paths:
        parts = PurePosixPath(name).parts
        if len(parts) == 1 and name not in TOP_LEVEL_FILES:
            raise ValueError(f"Backup contains an unrecognized top-level file: {name}")
        if len(parts) > 1 and parts[0] not in TREE_DIRECTORIES:
            raise ValueError(f"Backup contains an unrecognized project path: {name}")
        for index in range(1, len(parts)):
            if "/".join(parts[:index]) in record_paths:
                raise ValueError("Backup contains a file/directory path collision")

    total = 0
    for name, record in records.items():
        _safe_relative(name)
        if name.casefold() == BACKUP_MANIFEST.casefold():
            raise ValueError("Backup file index uses a reserved path")
        if not isinstance(record, dict) or type(record.get("size")) is not int or record["size"] < 0:
            raise ValueError("Backup file record is invalid")
        if not isinstance(record.get("sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", record["sha256"]):
            raise ValueError("Backup checksum record is invalid")
        info = names[name]
        if info.file_size != record["size"]:
            raise ValueError(f"Backup file size mismatch: {name}")
        total += info.file_size
        if total > MAX_BACKUP_BYTES:
            raise ValueError("Backup expands beyond the maximum allowed size")
        digest = hashlib.sha256()
        size = 0
        with archive.open(info, "r") as stream:
            for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
                digest.update(chunk)
                size += len(chunk)
        if size != record["size"] or digest.hexdigest() != record["sha256"]:
            raise ValueError(f"Backup checksum mismatch: {name}")
    required = {"shots.json", "SCRIPT.md", "review.json"}
    if not required.issubset(records):
        raise ValueError("Backup is missing required project files")
    return manifest, total


def inspect_backup(backup_path):
    """Verify archive structure, version, paths, sizes and every SHA-256 checksum."""
    candidate = Path(backup_path).expanduser()
    if candidate.is_symlink() or not candidate.is_file():
        raise ValueError("Backup file is missing or unsafe")
    try:
        with ZipFile(candidate, "r") as archive:
            manifest, total = _verify_archive(archive)
    except BadZipFile as exc:
        raise ValueError("Backup is not a valid ZIP archive") from exc
    return {
        "valid": True,
        "backup_format_version": BACKUP_FORMAT_VERSION,
        "project_name": manifest["project_name"],
        "project_id": manifest.get("project_id"),
        "files": len(manifest["files"]),
        "bytes": total,
        "include_renders": manifest["include_renders"],
    }


def recover_interrupted_restore(destination):
    """Restore the previous destination if a process died during overwrite promotion.

    A crash after moving the existing target aside but before promoting staging
    leaves the target missing and one sibling .replaced-* directory. Recover
    only that unambiguous state; never guess when multiple candidates exist.
    """
    candidate = Path(destination).expanduser()
    if candidate.is_symlink() or not candidate.name or candidate.name in (".", ".."):
        raise ValueError("Restore destination is invalid or a symlink")
    parent = candidate.parent.resolve()
    target = parent / candidate.name
    if target.exists():
        return None

    prefix = f".{target.name}.replaced-"
    candidates = sorted(path for path in parent.iterdir() if path.name.startswith(prefix))
    if any(path.is_symlink() or not path.is_dir() for path in candidates):
        raise RuntimeError(
            "Unsafe previous restore candidate needs manual recovery; "
            "no files were changed"
        )
    if len(candidates) > 1:
        raise RuntimeError(
            "Multiple previous restore destinations need manual recovery; "
            "no files were changed"
        )
    if not candidates:
        return None
    if target.exists():
        raise FileExistsError("Restore destination appeared during recovery")
    candidates[0].rename(target)
    return {
        "status": "previous_destination_recovered",
        "destination": str(target),
    }


def restore_backup(backup_path, destination, *, overwrite=False):
    """Verify first, extract to sibling staging, then atomically promote."""
    if type(overwrite) is not bool:
        raise ValueError("overwrite must be true or false")
    backup = Path(backup_path).expanduser()
    if backup.is_symlink() or not backup.is_file():
        raise ValueError("Backup file is missing or unsafe")
    candidate = Path(destination).expanduser()
    if candidate.is_symlink() or not candidate.name or candidate.name in (".", ".."):
        raise ValueError("Restore destination is invalid or a symlink")
    parent = candidate.parent.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / candidate.name
    recover_interrupted_restore(target)
    if target.exists() and not overwrite:
        raise FileExistsError("Restore destination already exists; explicit overwrite is required")
    if target.exists() and (target.is_symlink() or not target.is_dir()):
        raise ValueError("Existing restore destination must be a real directory")

    staging = Path(tempfile.mkdtemp(prefix=f".{target.name}.restore-", dir=parent))
    replaced = None
    try:
        with ZipFile(backup, "r") as archive:
            manifest, _ = _verify_archive(archive)
            for name in manifest["files"]:
                relative = _safe_relative(name)
                output = staging.joinpath(*relative.parts)
                output.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name, "r") as source, output.open("xb") as sink:
                    shutil.copyfileobj(source, sink, CHUNK_SIZE)
        (staging / "history").mkdir(exist_ok=True)
        (staging / "assets").mkdir(exist_ok=True)
        if manifest["include_renders"]:
            (staging / "renders").mkdir(exist_ok=True)
        if target.exists():
            replaced = parent / f".{target.name}.replaced-{uuid.uuid4().hex[:10]}"
            target.rename(replaced)
        try:
            staging.rename(target)
        except Exception:
            if replaced is not None and replaced.exists() and not target.exists():
                replaced.rename(target)
                replaced = None
            raise
        report = inspect_project(target)
        return {
            "status": "restored",
            "destination": str(target),
            "files": len(manifest["files"]),
            "include_renders": manifest["include_renders"],
            "project_valid": report["ok"],
            "previous_destination": str(replaced) if replaced else None,
        }
    finally:
        if staging.exists():
            shutil.rmtree(staging)

def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create", help="Create and verify a project backup")
    create.add_argument("project", type=Path)
    create.add_argument("destination", type=Path)
    create.add_argument("--include-renders", action="store_true")

    verify = commands.add_parser("verify", help="Verify archive paths and SHA-256 checksums")
    verify.add_argument("backup", type=Path)

    restore = commands.add_parser("restore", help="Restore into a new project directory")
    restore.add_argument("backup", type=Path)
    restore.add_argument("destination", type=Path)
    restore.add_argument("--overwrite", action="store_true",
                         help="Replace an existing destination; the previous directory is preserved")

    args = parser.parse_args(argv)
    if args.command == "create":
        result = create_backup(args.project, args.destination, include_renders=args.include_renders)
    elif args.command == "verify":
        result = inspect_backup(args.backup)
    else:
        result = restore_backup(args.backup, args.destination, overwrite=args.overwrite)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0



def read_backup_metadata(backup_path):
    """Read only the small manifest for fast workspace listing; does not verify payload hashes."""
    candidate = Path(backup_path).expanduser()
    if candidate.is_symlink() or not candidate.is_file():
        raise ValueError("Backup file is missing or unsafe")
    try:
        with ZipFile(candidate, "r") as archive:
            if len(archive.infolist()) > MAX_BACKUP_FILES + 1:
                raise ValueError("Backup contains too many entries")
            manifests = [item for item in archive.infolist() if item.filename == BACKUP_MANIFEST]
            if len(manifests) != 1 or manifests[0].file_size > MAX_BACKUP_MANIFEST_BYTES:
                raise ValueError("Backup manifest is missing or too large")
            manifest = json.loads(archive.read(manifests[0]).decode("utf-8"))
    except (BadZipFile, UnicodeDecodeError, json.JSONDecodeError, RuntimeError) as exc:
        raise ValueError("Backup manifest cannot be read") from exc
    if (not isinstance(manifest, dict)
            or type(manifest.get("backup_format_version")) is not int
            or manifest.get("backup_format_version") != BACKUP_FORMAT_VERSION):
        raise ValueError("Unsupported backup format version")
    project_id = manifest.get("project_id")
    if project_id is not None and (not isinstance(project_id, str) or not project_id or len(project_id) > 512):
        raise ValueError("Backup project ID is invalid")
    return {"project_id": project_id, "project_name": manifest.get("project_name")}


if __name__ == "__main__":
    raise SystemExit(main())
