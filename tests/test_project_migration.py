"""Backup-first manifest migration tests; all operations use temporary project copies."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from project_inspector import inspect_project
from project_migration import (
    apply_manifest_migration,
    plan_manifest_migration,
    rollback_manifest_migration,
    verify_migration_backup,
)


YUNA = Path(__file__).resolve().parents[1] / "examples" / "yuna"


class ProjectMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "yuna"
        shutil.copytree(YUNA, self.root)
        self.backups = self.base / "backups"

    def tearDown(self):
        self.temp.cleanup()

    def test_dry_run_is_read_only_and_reports_exact_write_scope(self):
        before = (self.root / "shots.json").read_bytes()
        plan = plan_manifest_migration(self.root)
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(plan["writes"], ["project.manifest.json"])
        self.assertFalse(plan["canonical_files_modified"])
        self.assertTrue(plan["backup_required"])
        self.assertFalse((self.root / "project.manifest.json").exists())
        self.assertFalse(self.backups.exists())
        self.assertEqual((self.root / "shots.json").read_bytes(), before)

    def test_dry_run_uses_history_timestamp_provenance(self):
        plan = plan_manifest_migration(self.root)
        self.assertEqual(plan["created_at_source"], "history-first-event")
        self.assertEqual(plan["history_count"], 1)

    def test_empty_history_uses_migration_time_provenance(self):
        for event in (self.root / "history").glob("*.json"):
            event.unlink()
        plan = plan_manifest_migration(self.root)
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(plan["created_at_source"], "migration-time")

    def test_apply_backs_up_and_writes_valid_manifest_without_changing_canonical_files(self):
        canonical = ["shots.json", "SCRIPT.md", "review.json", "history/00000001.json"]
        before = {name: (self.root / name).read_bytes() for name in canonical}
        before_asset = {p.name: p.read_bytes() for p in (self.root / "assets").glob("*")}

        result = apply_manifest_migration(self.root, self.backups)
        self.assertEqual(result["status"], "migrated")
        self.assertTrue(result["manifest_valid"])
        self.assertFalse(result["canonical_files_modified"])
        self.assertTrue((self.root / "project.manifest.json").is_file())
        self.assertTrue(inspect_project(self.root)["manifest"]["valid"])
        self.assertTrue(verify_migration_backup(result["backup_metadata"])["valid"])

        manifest = json.loads((self.root / "project.manifest.json").read_text())
        self.assertEqual(manifest["migration"]["source_format"], "legacy-folder-v1")
        self.assertEqual(manifest["migration"]["created_at_source"], "history-first-event")
        self.assertEqual(manifest["project_id"], result["project_id"])

        backup = Path(result["backup_path"])
        self.assertFalse((backup / "project.manifest.json").exists())
        for name, data in before.items():
            self.assertEqual((self.root / name).read_bytes(), data)
            self.assertEqual((backup / name).read_bytes(), data)
        for name, data in before_asset.items():
            self.assertEqual((self.root / "assets" / name).read_bytes(), data)
            self.assertEqual((backup / "assets" / name).read_bytes(), data)

    def test_rollback_removes_only_migration_manifest_and_keeps_backup(self):
        result = apply_manifest_migration(self.root, self.backups)
        rollback = rollback_manifest_migration(self.root, result["backup_metadata"])
        self.assertEqual(rollback["status"], "rolled_back")
        self.assertTrue(rollback["manifest_removed"])
        self.assertFalse((self.root / "project.manifest.json").exists())
        self.assertTrue(Path(result["backup_path"]).is_dir())
        self.assertTrue((self.root / "shots.json").is_file())
        self.assertTrue(inspect_project(self.root)["ok"])

    def test_second_migration_reports_already_migrated(self):
        apply_manifest_migration(self.root, self.backups)
        plan = plan_manifest_migration(self.root)
        self.assertEqual(plan["status"], "already_migrated")
        self.assertEqual(plan["reasons"], [])

    def test_migration_refuses_backup_inside_project(self):
        with self.assertRaisesRegex(ValueError, "outside the project root"):
            apply_manifest_migration(self.root, self.root / "backups")
        self.assertFalse((self.root / "project.manifest.json").exists())
        self.assertFalse((self.root / "backups").exists())

    def test_pending_transaction_blocks_migration(self):
        (self.root / ".pending.json").write_text("{}", encoding="utf-8")
        plan = plan_manifest_migration(self.root)
        self.assertEqual(plan["status"], "blocked")
        self.assertIn("pending_recovery", plan["reasons"])
        self.assertFalse((self.root / "project.manifest.json").exists())

    def test_any_symlink_in_project_tree_blocks_migration(self):
        outside = self.base / "outside"
        outside.mkdir()
        (self.root / "renders").symlink_to(outside, target_is_directory=True)
        plan = plan_manifest_migration(self.root)
        self.assertEqual(plan["status"], "blocked")
        self.assertIn("unsafe_project_tree", plan["reasons"])

    def test_modified_backup_prevents_rollback(self):
        result = apply_manifest_migration(self.root, self.backups)
        (Path(result["backup_path"]) / "shots.json").write_text("tampered")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            rollback_manifest_migration(self.root, result["backup_metadata"])
        self.assertTrue((self.root / "project.manifest.json").is_file())

    def test_backup_metadata_cannot_point_outside_its_directory(self):
        result = apply_manifest_migration(self.root, self.backups)
        metadata_path = Path(result["backup_metadata"])
        metadata = json.loads(metadata_path.read_text())
        metadata["backup_path"] = str(self.base / "outside-backup")
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inside the metadata directory"):
            verify_migration_backup(metadata_path)

    def test_modified_manifest_prevents_rollback(self):
        result = apply_manifest_migration(self.root, self.backups)
        (self.root / "project.manifest.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Manifest changed"):
            rollback_manifest_migration(self.root, result["backup_metadata"])
        self.assertTrue((self.root / "project.manifest.json").is_file())


if __name__ == "__main__":
    unittest.main()
