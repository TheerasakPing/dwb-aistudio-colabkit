"""Create a versioned, source-only release archive with SHA-256 manifest.

The archive is built from the exact Git commit (git archive), not the working tree.
It is a portable source bundle, not a native installer.
"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import stat
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")

# Exclude local workspaces, credentials, runtime state, caches and logs even
# if one of these paths is accidentally added to Git.
EXCLUDED_DIRS = {
    ".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", "node_modules", "projects", "workspaces", "workspace",
    "backups", "renders", "tmp", "temp", "logs", "live",
}
EXCLUDED_FILES = {".DS_Store", "Thumbs.db"}


def should_package_path(path):
    """Return whether a Git archive member belongs in the portable source bundle."""
    relative = PurePosixPath(path)
    if relative.is_absolute() or ".." in relative.parts:
        return False
    if any(part in EXCLUDED_DIRS for part in relative.parts):
        return False
    name = relative.name
    if name in EXCLUDED_FILES or name in {".env", ".env.local", ".env.production"}:
        return False
    if name.startswith(".env.") and name != ".env.example":
        return False
    if relative.suffix.lower() in {".pyc", ".pyo", ".log"}:
        return False
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not VERSION_RE.fullmatch(args.version):
        raise SystemExit("Invalid version; use 1-64 letters, digits, dot, underscore, plus or hyphen")

    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    prefix = f"dwb-aistudio-colabkit-{args.version}/"
    # Keep Git's raw blob line endings regardless of a Windows checkout's autocrlf setting.
    archive = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "archive", "--format=tar", f"--prefix={prefix}", "HEAD"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    entries = []
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as source:
        members = sorted((item for item in source.getmembers() if item.isfile()), key=lambda item: item.name)
        # Stored entries avoid zlib-version differences changing the package hash across OSes.
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as target:
            for member in members:
                relative = PurePosixPath(member.name)
                if relative.is_absolute() or ".." in relative.parts:
                    raise RuntimeError(f"Unsafe archive path: {member.name}")
                if not should_package_path(relative):
                    continue
                stream = source.extractfile(member)
                if stream is None:
                    raise RuntimeError(f"Unable to read archive member: {member.name}")
                data = stream.read()
                digest = hashlib.sha256(data).hexdigest()
                entries.append({
                    "path": member.name,
                    "size": len(data),
                    "sha256": digest,
                    "mode": oct(member.mode & 0o777),
                })
                info = zipfile.ZipInfo(member.name)
                info.compress_type = zipfile.ZIP_STORED
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | (member.mode & 0o777)) << 16
                target.writestr(info, data)

            manifest = {
                "schema_version": 1,
                "product": "DWB AI Film Studio / Colab Kit",
                "version": args.version,
                "commit": commit,
                "archive_type": "portable-source",
                "files": entries,
            }
            # Passing a filename string to writestr() uses the current time; fix metadata explicitly.
            manifest_info = zipfile.ZipInfo(prefix + "manifest.json")
            manifest_info.compress_type = zipfile.ZIP_STORED
            manifest_info.create_system = 3
            manifest_info.external_attr = (stat.S_IFREG | 0o664) << 16
            target.writestr(
                manifest_info,
                json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            )

    archive_hash = hashlib.sha256(output.read_bytes()).hexdigest()
    checksum = output.with_suffix(output.suffix + ".sha256")
    checksum.write_text(f"{archive_hash}  {output.name}\n", encoding="ascii")
    print(json.dumps({
        "result": "PASS",
        "version": args.version,
        "commit": commit,
        "archive": str(output),
        "files": len(entries),
        "bytes": output.stat().st_size,
        "sha256": archive_hash,
        "checksum": str(checksum),
    }, indent=2))


if __name__ == "__main__":
    main()
