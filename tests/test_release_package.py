"""Verify deterministic release archive contents and integrity."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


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
                names = bundle.namelist()
                prefix = "dwb-aistudio-colabkit-test-1/"
                manifest_name = prefix + "manifest.json"
                self.assertIn(manifest_name, names)
                manifest = json.loads(bundle.read(manifest_name))
                self.assertEqual(manifest["version"], "test-1")
                self.assertEqual(manifest["archive_type"], "portable-source")
                self.assertTrue(manifest["commit"])
                records = {item["path"]: item for item in manifest["files"]}
                for path, record in records.items():
                    data = bundle.read(path)
                    self.assertEqual(len(data), record["size"])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
                for launcher in ("Open-Board.command", "Open-Board.sh"):
                    path = prefix + launcher
                    self.assertIn(path, records)
                    mode = bundle.getinfo(path).external_attr >> 16
                    self.assertTrue(mode & 0o111, f"{launcher} lost executable mode")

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
