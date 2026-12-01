"""Backup, restore, migration and rollback against bundled real project examples."""
import hashlib
import json
import shutil
import zipfile
import tempfile
import unittest
from pathlib import Path

from project_backup import create_backup, inspect_backup, restore_backup
from project_inspector import inspect_project
from project_migration import (
    apply_manifest_migration,
    plan_manifest_migration,
    rollback_manifest_migration,
    verify_migration_backup,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("yuna", "second-verse")


def snapshot_files(root):
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*") if path.is_file() and not path.is_symlink()
        and path.name != ".edit.lock"
    }


class RealProjectLifecycleTests(unittest.TestCase):
    def test_real_examples_backup_restore_preserves_every_archived_file(self):
        for name in EXAMPLES:
            with self.subTest(project=name), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)
                source = base / name
                shutil.copytree(ROOT / "examples" / name, source)
                self.assertTrue(inspect_project(source)["ok"])
                before = snapshot_files(source)

                backup = base / f"{name}.zip"
                created = create_backup(source, backup, project_id=f"phase6-{name}")
                self.assertTrue(created["verified"])
                verified = inspect_backup(backup)
                self.assertTrue(verified["valid"])

                restored = restore_backup(backup, base / f"{name}-restored")
                self.assertTrue(restored["project_valid"])
                target = Path(restored["destination"])
                with zipfile.ZipFile(backup) as archive:
                    manifest = json.loads(archive.read("backup-manifest.json"))
                self.assertEqual(set(manifest["files"]), set(before))
                after = snapshot_files(target)
                self.assertEqual(before, after)

    def test_real_second_verse_manifest_upgrade_and_rollback_are_non_destructive(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            project = base / "second-verse"
            shutil.copytree(ROOT / "examples" / "second-verse", project)
            before = snapshot_files(project)

            plan = plan_manifest_migration(project)
            self.assertEqual(plan["status"], "ready")
            self.assertEqual(plan["writes"], ["project.manifest.json"])
            self.assertFalse(plan["canonical_files_modified"])
            self.assertEqual(snapshot_files(project), before)

            result = apply_manifest_migration(project, base / "migration-backups")
            self.assertEqual(result["status"], "migrated")
            self.assertTrue(result["manifest_valid"])
            self.assertTrue(verify_migration_backup(result["backup_metadata"])["valid"])
            self.assertTrue(inspect_project(project)["manifest"]["valid"])
            after_migration = snapshot_files(project)
            self.assertIn("project.manifest.json", after_migration)
            self.assertEqual({key:value for key,value in after_migration.items() if key!="project.manifest.json"}, before)

            rollback = rollback_manifest_migration(project, result["backup_metadata"])
            self.assertEqual(rollback["status"], "rolled_back")
            self.assertTrue(rollback["manifest_removed"])
            self.assertFalse((project / "project.manifest.json").exists())
            self.assertEqual(snapshot_files(project), before)
            self.assertTrue(inspect_project(project)["ok"])


if __name__ == "__main__":
    unittest.main()
