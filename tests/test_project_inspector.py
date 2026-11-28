"""Read-only Project Inspector tests against real legacy examples and damaged fixtures."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid

import dwb
from project_inspector import inspect_project


REPO = Path(__file__).resolve().parents[1]
SECOND_VERSE = REPO / "examples" / "second-verse"
YUNA = REPO / "examples" / "yuna"


def valid_manifest():
    return {
        "manifest_version": 1,
        "project_schema_version": 1,
        "project_id": str(uuid.uuid4()),
        "created_at": "2026-11-28T00:00:00+00:00",
        "updated_at": "2026-11-28T00:00:00+00:00",
        "application": {"id": "dwb-aistudio-colabkit"},
        "storage": {
            "canonical": {
                "plan": "shots.json",
                "script": "SCRIPT.md",
                "review": "review.json",
                "history": "history/",
                "assets": "assets/",
            },
            "derived": {
                "board_markdown": "BOARD.md",
                "board_html": "BOARD.html",
                "h3_inputs": "h3_inputs.json",
            },
        },
    }


class ProjectInspectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "yuna"
        shutil.copytree(YUNA, self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_real_legacy_examples_inspect_cleanly_without_migration(self):
        second = inspect_project(SECOND_VERSE)
        yuna = inspect_project(YUNA)
        self.assertTrue(second["ok"])
        self.assertTrue(second["safe_for_migration"])
        self.assertEqual(second["history"]["count"], 10)
        self.assertEqual(second["assets"]["count"], 13)
        self.assertTrue(yuna["ok"])
        self.assertEqual(yuna["history"]["count"], 1)
        self.assertEqual(yuna["derived_missing"], ["h3_inputs.json"])
        self.assertFalse((SECOND_VERSE / "project.manifest.json").exists())
        self.assertFalse((YUNA / "project.manifest.json").exists())

    def inspect_manifest(self, manifest):
        (self.root / "project.manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        return inspect_project(self.root)

    def test_manifest_rejects_unknown_top_level_properties(self):
        manifest = valid_manifest()
        manifest["unexpected"] = "not allowed"
        report = self.inspect_manifest(manifest)
        self.assertFalse(report["ok"])
        self.assertIn("manifest_additional_properties_invalid", {i["code"] for i in report["issues"]})

    def test_manifest_rejects_missing_required_fields(self):
        manifest = valid_manifest()
        del manifest["storage"]
        report = self.inspect_manifest(manifest)
        self.assertFalse(report["ok"])
        self.assertIn("manifest_required_fields_missing", {i["code"] for i in report["issues"]})

    def test_manifest_rejects_invalid_uuid_format(self):
        manifest = valid_manifest()
        manifest["project_id"] = "not-a-uuid"
        report = self.inspect_manifest(manifest)
        self.assertFalse(report["ok"])
        self.assertIn("manifest_project_id_invalid", {i["code"] for i in report["issues"]})

    def test_migration_manifest_requires_created_at_provenance(self):
        manifest = valid_manifest()
        manifest["migration"] = {
            "migrated_at": "2026-11-28T00:00:00+00:00",
            "source_format": "legacy-folder-v1",
        }
        report = self.inspect_manifest(manifest)
        self.assertFalse(report["ok"])
        self.assertIn("manifest_migration_invalid", {i["code"] for i in report["issues"]})

    def test_valid_manifest_v1_is_accepted(self):
        manifest = {
            "manifest_version": 1,
            "project_schema_version": 1,
            "project_id": str(uuid.uuid4()),
            "created_at": "2026-11-28T00:00:00+00:00",
            "updated_at": "2026-11-28T00:00:00+00:00",
            "application": {"id": "dwb-aistudio-colabkit"},
            "storage": {
                "canonical": {
                    "plan": "shots.json",
                    "script": "SCRIPT.md",
                    "review": "review.json",
                    "history": "history/",
                    "assets": "assets/",
                },
                "derived": {
                    "board_markdown": "BOARD.md",
                    "board_html": "BOARD.html",
                    "h3_inputs": "h3_inputs.json",
                },
            },
        }
        (self.root / "project.manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        report = inspect_project(self.root)
        self.assertTrue(report["ok"])
        self.assertTrue(report["manifest"]["present"])
        self.assertTrue(report["manifest"]["valid"])

    def test_timezone_less_manifest_timestamp_is_rejected(self):
        manifest = {
            "manifest_version": 1,
            "project_schema_version": 1,
            "project_id": str(uuid.uuid4()),
            "created_at": "2026-11-28T00:00:00",
            "updated_at": "2026-11-28T00:00:00+00:00",
            "application": {"id": "dwb-aistudio-colabkit"},
            "storage": {
                "canonical": {
                    "plan": "shots.json", "script": "SCRIPT.md", "review": "review.json",
                    "history": "history/", "assets": "assets/",
                },
                "derived": {
                    "board_markdown": "BOARD.md", "board_html": "BOARD.html",
                    "h3_inputs": "h3_inputs.json",
                },
            },
        }
        (self.root / "project.manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        report = inspect_project(self.root)
        self.assertFalse(report["ok"])
        self.assertIn("manifest_created_at_invalid", {i["code"] for i in report["issues"]})

    def test_asset_hash_mismatch_is_reported(self):
        asset = next((self.root / "assets").glob("*.png"))
        asset.write_bytes(b"tampered asset bytes")
        report = inspect_project(self.root)
        self.assertFalse(report["ok"])
        self.assertIn("assets/" + asset.name, report["assets"]["hash_mismatch"])

    def test_unreferenced_asset_is_reported_without_deleting_it(self):
        content = b"unreferenced fixture"
        name = hashlib.sha256(content).hexdigest() + ".png"
        path = self.root / "assets" / name
        path.write_bytes(content)
        report = inspect_project(self.root)
        self.assertTrue(report["ok"])
        self.assertIn("assets/" + name, report["assets"]["orphaned"])
        self.assertTrue(path.is_file())

    def test_history_gap_is_reported(self):
        first = self.root / "history" / "00000001.json"
        first.rename(self.root / "history" / "00000002.json")
        report = inspect_project(self.root)
        codes = {item["code"] for item in report["issues"]}
        self.assertFalse(report["ok"])
        self.assertIn("history_sequence_gap", codes)
        self.assertIn("history_number_mismatch", codes)

    def test_pending_marker_is_reported_but_never_recovered_or_removed(self):
        marker = self.root / ".pending.json"
        marker.write_text("{}", encoding="utf-8")
        report = inspect_project(self.root)
        self.assertTrue(report["history"]["pending_marker"])
        self.assertFalse(report["safe_for_migration"])
        self.assertTrue(marker.is_file())
        self.assertEqual(marker.read_text(encoding="utf-8"), "{}")

    def test_non_object_review_is_reported_without_crashing(self):
        (self.root / "review.json").write_text("[]", encoding="utf-8")
        report = inspect_project(self.root)
        self.assertFalse(report["ok"])
        self.assertIn("canonical_content_invalid", {i["code"] for i in report["issues"]})

    def test_non_object_history_event_is_reported(self):
        event = self.root / "history" / "00000001.json"
        event.write_text("[]", encoding="utf-8")
        report = inspect_project(self.root)
        self.assertFalse(report["ok"])
        self.assertIn("history_event_not_object", {i["code"] for i in report["issues"]})

    def test_manifest_symlink_is_rejected(self):
        outside = Path(self.temp.name) / "outside-manifest.json"
        outside.write_text("{}", encoding="utf-8")
        link = self.root / "project.manifest.json"
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest("Symlink creation is unavailable on this platform")
        report = inspect_project(self.root)
        self.assertFalse(report["ok"])
        self.assertIn("manifest_symlink", {i["code"] for i in report["issues"]})

    def test_project_root_symlink_is_rejected(self):
        link = Path(self.temp.name) / "project-link"
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink creation is unavailable on this platform")
        report = inspect_project(link)
        self.assertFalse(report["ok"])
        self.assertEqual(report["issues"][0]["code"], "project_root_symlink")


if __name__ == "__main__":
    unittest.main()
