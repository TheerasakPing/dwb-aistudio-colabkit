"""Verify deterministic release archive contents and integrity."""
import compileall
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


_PACKAGE_SPEC = importlib.util.spec_from_file_location(
    "dwb_package_release", ROOT / "tools" / "package_release.py"
)
_PACKAGE_MODULE = importlib.util.module_from_spec(_PACKAGE_SPEC)
_PACKAGE_SPEC.loader.exec_module(_PACKAGE_MODULE)
should_package_path = _PACKAGE_MODULE.should_package_path


class ReleasePackageTests(unittest.TestCase):
    def test_source_archive_manifest_checksums_and_executable_modes(self):
        with tempfile.TemporaryDirectory(prefix="dwb-release-test-") as temporary:
            archive = Path(temporary) / "DWB-AI-Film-Studio-test-1.zip"
            subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "package_release.py"),
                    "--version", "test-1", "--output", str(archive),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertTrue(archive.is_file())
            checksum_file = archive.with_suffix(archive.suffix + ".sha256")
            expected_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
            self.assertIn(expected_hash, checksum_file.read_text(encoding="ascii"))

            with zipfile.ZipFile(archive) as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertTrue(all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in bundle.infolist()))
                names = bundle.namelist()
                self.assertEqual(len(names), len(set(names)), "archive contains duplicate entries")
                for name in names:
                    member = PurePosixPath(name)
                    self.assertFalse(member.is_absolute() or ".." in member.parts or "\\" in name or re.match(r"^[A-Za-z]:", name),
                                     f"unsafe archive member: {name}")
                prefix = "dwb-aistudio-colabkit-test-1/"
                manifest_name = prefix + "manifest.json"
                self.assertIn(manifest_name, names)
                manifest = json.loads(bundle.read(manifest_name))
                self.assertEqual(manifest["version"], "test-1")
                self.assertEqual(manifest["archive_type"], "portable-source")
                self.assertTrue(manifest["commit"])
                records = {item["path"]: item for item in manifest["files"]}
                self.assertEqual(len(records), len(manifest["files"]), "manifest contains duplicate file paths")
                self.assertEqual(set(names), set(records) | {manifest_name}, "archive contains unmanifested files")
                for path, record in records.items():
                    data = bundle.read(path)
                    self.assertEqual(len(data), record["size"])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
                for launcher in ("Open-Board.command", "Open-Board.sh"):
                    path = prefix + launcher
                    self.assertIn(path, records)
                    mode = bundle.getinfo(path).external_attr >> 16
                    self.assertTrue(mode & 0o111, f"{launcher} lost executable mode")

                with tempfile.TemporaryDirectory(prefix="dwb-release-extract-") as extracted:
                    bundle.extractall(extracted)
                    source_root = Path(extracted) / prefix.rstrip("/")
                    self.assertTrue(source_root.is_dir())
                    self.assertTrue(compileall.compile_dir(source_root, quiet=1),
                                    "packaged Python sources did not compile after extraction")

    def test_archive_is_identical_when_git_autocrlf_differs(self):
        archives = []
        checksums = []
        for autocrlf in ("false", "true"):
            with tempfile.TemporaryDirectory(prefix="dwb-release-autocrlf-") as temporary:
                archive = Path(temporary) / "DWB-AI-Film-Studio-autocrlf.zip"
                environment = os.environ.copy()
                for key in tuple(environment):
                    if key.startswith("GIT_CONFIG_"):
                        environment.pop(key)
                environment.update({
                    "GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": "core.autocrlf",
                    "GIT_CONFIG_VALUE_0": autocrlf,
                })
                subprocess.run(
                    [
                        sys.executable, str(ROOT / "tools" / "package_release.py"),
                        "--version", "autocrlf-test", "--output", str(archive),
                    ],
                    cwd=ROOT,
                    env=environment,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                archives.append(archive.read_bytes())
                checksums.append(archive.with_suffix(archive.suffix + ".sha256").read_text(encoding="ascii"))
                with zipfile.ZipFile(archive) as bundle:
                    self.assertTrue(all(info.compress_type == zipfile.ZIP_STORED for info in bundle.infolist()))
        self.assertEqual(archives[0], archives[1], "package bytes changed with core.autocrlf")
        self.assertEqual(checksums[0], checksums[1], "package checksum changed with core.autocrlf")

    def test_source_bundle_excludes_workspace_runtime_and_secrets(self):
        excluded = (
            "dwb-aistudio-colabkit-dev/projects/demo/shots.json",
            "dwb-aistudio-colabkit-dev/workspaces/active/SCRIPT.md",
            "dwb-aistudio-colabkit-dev/backups/project.zip",
            "dwb-aistudio-colabkit-dev/.venv/bin/python",
            "dwb-aistudio-colabkit-dev/web/__pycache__/app.pyc",
            "dwb-aistudio-colabkit-dev/config/.env.local",
            "dwb-aistudio-colabkit-dev/.env.production",
            "dwb-aistudio-colabkit-dev/logs/server.log",
            "../outside.txt",
            "/absolute/path.txt",
        )
        for path in excluded:
            with self.subTest(path=path):
                self.assertFalse(should_package_path(path))

        included = (
            "dwb-aistudio-colabkit-dev/.env.example",
            "dwb-aistudio-colabkit-dev/examples/yuna/shots.json",
            "dwb-aistudio-colabkit-dev/docs/README.md",
            "dwb-aistudio-colabkit-dev/web/live.js",
            "dwb-aistudio-colabkit-dev/Open-Board.command",
        )
        for path in included:
            with self.subTest(path=path):
                self.assertTrue(should_package_path(path))

    def test_rejects_unsafe_version(self):
        with tempfile.TemporaryDirectory(prefix="dwb-release-test-") as temporary:
            result = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "package_release.py"),
                    "--version", "../bad", "--output", str(Path(temporary) / "bad.zip"),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Invalid version", result.stderr)


if __name__ == "__main__":
    unittest.main()
