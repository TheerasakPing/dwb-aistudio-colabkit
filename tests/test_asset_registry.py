"""Read-only Asset Registry tests."""
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

from asset_registry import build_asset_registry


REPO = Path(__file__).resolve().parents[1]
YUNA = REPO / "examples" / "yuna"
SECOND_VERSE = REPO / "examples" / "second-verse"


class AssetRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "yuna"
        shutil.copytree(YUNA, self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_real_legacy_project_has_per_asset_reference_details(self):
        registry = build_asset_registry(YUNA)
        self.assertTrue(registry["ok"])
        self.assertEqual(registry["summary"]["files"], 1)
        self.assertEqual(registry["summary"]["referenced"], 1)
        self.assertEqual(len(registry["entries"]), 1)
        entry = registry["entries"][0]
        self.assertEqual(entry["status"], "referenced")
        self.assertTrue(entry["referenced_current"])
        self.assertTrue(entry["referenced_history"])

    def test_second_verse_registry_lists_all_thirteen_assets(self):
        registry = build_asset_registry(SECOND_VERSE)
        self.assertTrue(registry["ok"])
        self.assertEqual(registry["summary"]["files"], 13)
        self.assertEqual(len(registry["entries"]), 13)
        self.assertEqual(registry["summary"]["missing"], 0)
        self.assertEqual(registry["summary"]["hash_mismatch"], 0)

    def test_registry_enriches_assets_with_current_shot_usage_and_role(self):
        registry = build_asset_registry(YUNA)
        entry = next(item for item in registry["entries"] if item["status"] == "referenced")
        self.assertIn("labels", entry)
        self.assertIn("roles", entry)
        self.assertTrue(entry["roles"])
        self.assertTrue(entry["uses"])
        self.assertEqual(entry["uses"][0]["kind"], "input")
        self.assertEqual(entry["extension"], "png")

    def test_orphan_asset_is_reported_without_deletion(self):
        content = b"orphan registry fixture"
        name = hashlib.sha256(content).hexdigest() + ".png"
        asset = self.root / "assets" / name
        asset.write_bytes(content)
        registry = build_asset_registry(self.root)
        entry = next(item for item in registry["entries"] if item["path"] == "assets/" + name)
        self.assertEqual(entry["status"], "orphaned")
        self.assertTrue(asset.is_file())

    def test_missing_asset_is_listed_as_missing_entry(self):
        asset = next((self.root / "assets").glob("*.png"))
        relative = "assets/" + asset.name
        asset.unlink()
        registry = build_asset_registry(self.root)
        entry = next(item for item in registry["entries"] if item["path"] == relative)
        self.assertEqual(entry["status"], "missing")
        self.assertFalse(entry["exists"])
        self.assertEqual(registry["summary"]["missing"], 1)

    def test_hash_mismatch_is_listed_per_asset(self):
        asset = next((self.root / "assets").glob("*.png"))
        asset.write_bytes(b"changed")
        registry = build_asset_registry(self.root)
        entry = next(item for item in registry["entries"] if item["path"] == "assets/" + asset.name)
        self.assertEqual(entry["status"], "hash_mismatch")
        self.assertEqual(registry["summary"]["hash_mismatch"], 1)

    def test_registry_is_read_only_and_does_not_create_manifest(self):
        registry = build_asset_registry(self.root)
        self.assertTrue(registry["ok"])
        self.assertFalse((self.root / "project.manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
