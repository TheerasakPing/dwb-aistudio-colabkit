"""Versioned project backup and safe restore tests."""
from contextlib import redirect_stdout
import os
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import stat
import tempfile
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from project_backup import (
    BACKUP_MANIFEST,
    create_backup,
    inspect_backup,
    restore_backup,
    recover_interrupted_restore,
    read_backup_metadata,
    main as backup_main,
)


REPO = Path(__file__).resolve().parents[1]
YUNA = REPO / "examples" / "yuna"


class ProjectBackupTests(unittest.TestCase):
    def test_agent_task_store_is_included_in_project_backup(self):
        root = self.project
        store = root / ".agents"
        store.mkdir(exist_ok=True)
        database = store / "tasks.sqlite3"
        database.write_bytes(b"sqlite-agent-task-store")
        self.create()
        with ZipFile(self.backup) as archive:
            self.assertIn(".agents/tasks.sqlite3", archive.namelist())
            self.assertEqual(archive.read(".agents/tasks.sqlite3"), b"sqlite-agent-task-store")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.project = self.base / "yuna"
        shutil.copytree(YUNA, self.project)
        (self.project / ".edit.lock").unlink(missing_ok=True)
        self.backup = self.base / "yuna-backup.zip"

    def tearDown(self):
        self.temp.cleanup()

    def create(self, include_renders=False):
        return create_backup(self.project, self.backup, include_renders=include_renders)

    def malicious_archive(self, name, data=b"escape", *, symlink=False):
        path = self.base / "malicious.zip"
        manifest = {
            "backup_format_version": 1,
            "created_at": "2026-11-28T00:00:00Z",
            "project_name": "malicious",
            "include_renders": False,
            "files": {name: {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}},
        }
        with ZipFile(path, "w", ZIP_DEFLATED) as archive:
            info = ZipInfo(name)
            if symlink:
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, data)
            archive.writestr(BACKUP_MANIFEST, json.dumps(manifest))
        return path

    def test_manifest_preserves_exact_project_identity_for_backup_catalog(self):
        create_backup(self.project, self.backup, project_id="projects/board-alpha")
        self.assertEqual(inspect_backup(self.backup)["project_id"], "projects/board-alpha")
        self.assertEqual(read_backup_metadata(self.backup)["project_id"], "projects/board-alpha")

    def test_cli_verify_command_reports_valid_backup(self):
        self.create()
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(backup_main(["verify", str(self.backup)]), 0)
        self.assertTrue(json.loads(output.getvalue())["valid"])

    def test_backup_preserves_story_assistant_proposals_and_audit_trail(self):
        import history
        import story_assistant
        current = history.current(self.project)
        proposal = story_assistant.create(self.project, current, {
            "version": current["number"], "title": "Backup proposal",
            "rationale": "Verify proposal audit is backed up",
            "patches": [{"target": "story.logline", "value": "A line survives backup."}],
        })
        self.create()
        verified = inspect_backup(self.backup)
        self.assertTrue(verified["valid"])
        restored = restore_backup(self.backup, self.base / "restored-proposals")
        self.assertTrue(restored["project_valid"])
        detail = story_assistant.detail(self.base / "restored-proposals", proposal["id"])
        self.assertEqual(detail["proposal"]["title"], "Backup proposal")
        self.assertEqual(detail["audit"][0]["action"], "created")

    def test_backup_verify_and_restore_round_trip(self):
        renders = self.project / "renders"
        renders.mkdir(exist_ok=True)
        (renders / "representative-preview.mp4").write_bytes(b"representative render fixture")
        result = self.create(include_renders=True)
        self.assertEqual(result["status"], "created")
        self.assertTrue(result["verified"])
        self.assertTrue(result["include_renders"])
        verified = inspect_backup(self.backup)
        self.assertTrue(verified["valid"])
        restored = restore_backup(self.backup, self.base / "restored")
        self.assertEqual(restored["status"], "restored")
        self.assertTrue(restored["project_valid"])
        destination = Path(restored["destination"])
        for relative in ("shots.json", "SCRIPT.md", "review.json", "history/00000001.json", "renders/representative-preview.mp4"):
            self.assertEqual((self.project / relative).read_bytes(),
                             (destination / relative).read_bytes())
        source_assets = sorted((self.project / "assets").glob("*"))
        restored_assets = sorted((destination / "assets").glob("*"))
        self.assertEqual([p.name for p in source_assets], [p.name for p in restored_assets])
        self.assertEqual([p.read_bytes() for p in source_assets],
                         [p.read_bytes() for p in restored_assets])

    def test_renders_are_excluded_by_default(self):
        renders = self.project / "renders"
        renders.mkdir()
        (renders / "take.mp4").write_bytes(b"rendered movie")
        self.create()
        with ZipFile(self.backup) as archive:
            self.assertFalse(any(name.startswith("renders/") for name in archive.namelist()))

    def test_renders_are_included_when_requested(self):
        renders = self.project / "renders"
        renders.mkdir()
        (renders / "take.mp4").write_bytes(b"rendered movie")
        result = self.create(include_renders=True)
        self.assertTrue(result["include_renders"])
        with ZipFile(self.backup) as archive:
            self.assertEqual(archive.read("renders/take.mp4"), b"rendered movie")
        restored = restore_backup(self.backup, self.base / "with-renders")
        self.assertEqual((Path(restored["destination"]) / "renders/take.mp4").read_bytes(),
                         b"rendered movie")

    def test_pending_transaction_blocks_backup(self):
        (self.project / ".pending.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "pending transaction"):
            self.create()
        self.assertFalse(self.backup.exists())

    def test_symlink_anywhere_in_project_blocks_backup(self):
        outside = self.base / "outside"
        outside.write_text("private")
        (self.project / "assets" / "escape").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            self.create()

    def test_symlink_lock_file_is_rejected_before_lock_open(self):
        outside = self.base / "outside-lock"
        outside.write_text("")
        (self.project / ".edit.lock").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "lock file"):
            self.create()

    def test_backup_destination_inside_project_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside the project root"):
            create_backup(self.project, self.project / "inside.zip")

    def test_existing_backup_destination_is_not_overwritten(self):
        self.backup.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            self.create()
        self.assertEqual(self.backup.read_bytes(), b"keep")

    def test_archive_checksum_mismatch_is_rejected(self):
        self.create()
        tampered = self.base / "tampered.zip"
        with ZipFile(self.backup) as source, ZipFile(tampered, "w", ZIP_DEFLATED) as output:
            for info in source.infolist():
                data = source.read(info.filename)
                if info.filename == "SCRIPT.md":
                    data = b"X" + data[1:]
                output.writestr(info.filename, data)
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            inspect_backup(tampered)

    def test_case_colliding_paths_are_rejected_for_windows_compatibility(self):
        archive = self.base / "case-collision.zip"
        data = b"same"
        manifest = {
            "backup_format_version": 1,
            "created_at": "2026-11-28T00:00:00Z",
            "project_name": "case-collision",
            "include_renders": False,
            "files": {
                "assets/A.png": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                "assets/a.png": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
            },
        }
        with ZipFile(archive, "w") as output:
            output.writestr("assets/A.png", data)
            output.writestr("assets/a.png", data)
            output.writestr(BACKUP_MANIFEST, json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "case-colliding"):
            inspect_backup(archive)

    def test_failed_overwrite_verification_keeps_existing_destination(self):
        self.create()
        tampered = self.base / "bad.zip"
        with ZipFile(self.backup) as source, ZipFile(tampered, "w", ZIP_DEFLATED) as output:
            for info in source.infolist():
                data = source.read(info.filename)
                if info.filename == "SCRIPT.md":
                    data = b"X" + data[1:]
                output.writestr(info.filename, data)
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("must survive")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            restore_backup(tampered, target, overwrite=True)
        self.assertEqual((target / "keep.txt").read_text(), "must survive")

    def test_unsupported_backup_version_is_rejected(self):
        archive = self.base / "future-version.zip"
        data = b"future"
        manifest = {
            "backup_format_version": 99,
            "created_at": "2026-11-28T00:00:00Z",
            "project_name": "future",
            "include_renders": False,
            "files": {"shots.json": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                      "SCRIPT.md": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                      "review.json": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}},
        }
        with ZipFile(archive, "w") as output:
            for name in ("shots.json", "SCRIPT.md", "review.json"):
                output.writestr(name, data)
            output.writestr(BACKUP_MANIFEST, json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Unsupported backup format"):
            inspect_backup(archive)

    def test_file_directory_prefix_collision_is_rejected(self):
        archive = self.base / "prefix-collision.zip"
        data = b"collision"
        records = {
            name: {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            for name in ("assets/item", "assets/item/child.png")
        }
        manifest = {
            "backup_format_version": 1,
            "created_at": "2026-11-28T00:00:00Z",
            "project_name": "prefix-collision",
            "include_renders": False,
            "files": records,
        }
        with ZipFile(archive, "w") as output:
            for name in records:
                output.writestr(name, data)
            output.writestr(BACKUP_MANIFEST, json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "file/directory path collision"):
            inspect_backup(archive)

    def test_zip_slip_path_is_rejected_before_restore(self):
        archive = self.malicious_archive("../escape.txt")
        outside = self.base / "escape.txt"
        with self.assertRaisesRegex(ValueError, "unsafe relative path"):
            restore_backup(archive, self.base / "restore")
        self.assertFalse(outside.exists())
        self.assertFalse((self.base / "restore").exists())

    def test_absolute_path_is_rejected(self):
        archive = self.malicious_archive("/tmp/escape.txt")
        with self.assertRaisesRegex(ValueError, "unsafe relative path"):
            inspect_backup(archive)

    def test_windows_alternate_stream_path_is_rejected(self):
        archive = self.malicious_archive("assets/image.png:payload")
        with self.assertRaisesRegex(ValueError, "alternate-stream"):
            inspect_backup(archive)

    def test_symlink_zip_entry_is_rejected(self):
        archive = self.malicious_archive("assets/escape.png", symlink=True)
        with self.assertRaisesRegex(ValueError, "symlink or special file"):
            inspect_backup(archive)

    def test_duplicate_zip_paths_are_rejected(self):
        archive = self.base / "duplicate.zip"
        data = b"same"
        manifest = {
            "backup_format_version": 1,
            "created_at": "2026-11-28T00:00:00Z",
            "project_name": "duplicate",
            "include_renders": False,
            "files": {"shots.json": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                      "SCRIPT.md": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                      "review.json": {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}},
        }
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with ZipFile(archive, "w") as output:
                for name in ("shots.json", "shots.json", "SCRIPT.md", "review.json"):
                    output.writestr(name, data)
                output.writestr(BACKUP_MANIFEST, json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            inspect_backup(archive)

    def test_restore_refuses_existing_destination_without_approval(self):
        self.create()
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("keep")
        with self.assertRaises(FileExistsError):
            restore_backup(self.backup, target)
        self.assertEqual((target / "keep.txt").read_text(), "keep")

    def test_explicit_overwrite_preserves_previous_destination(self):
        self.create()
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("old data")
        result = restore_backup(self.backup, target, overwrite=True)
        previous = Path(result["previous_destination"])
        self.assertTrue(previous.is_dir())
        self.assertEqual((previous / "keep.txt").read_text(), "old data")
        self.assertTrue((target / "shots.json").is_file())
        self.assertTrue(result["project_valid"])

    def test_interrupted_restore_promotion_restores_previous_destination(self):
        self.create()
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("old data")
        original_rename = os.rename

        def fail_staging_promotion(source, destination):
            if (Path(source).name.startswith(".existing.restore-")
                    and Path(destination).resolve() == target.resolve()):
                raise OSError("simulated interruption before staging promotion")
            return original_rename(source, destination)

        with patch.object(os, "rename", fail_staging_promotion):
            with self.assertRaisesRegex(OSError, "simulated interruption"):
                restore_backup(self.backup, target, overwrite=True)

        self.assertEqual((target / "keep.txt").read_text(), "old data")
        self.assertFalse((target / "shots.json").exists())
        self.assertEqual(list(self.base.glob(".existing.restore-*")), [])
        self.assertEqual(list(self.base.glob(".existing.replaced-*")), [])

    def test_process_termination_during_extraction_keeps_existing_destination(self):
        self.create()
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("old data")
        marker = self.base / "extraction-interrupted.marker"
        child = r"""
import shutil
import sys
import time
from pathlib import Path
from project_backup import restore_backup

backup, target, marker = map(Path, sys.argv[1:4])
original_copy = shutil.copyfileobj

def stop_after_first_extracted_file(source, destination, length=0):
    original_copy(source, destination, length)
    marker.write_text("one file extracted")
    while True:
        time.sleep(0.1)

shutil.copyfileobj = stop_after_first_extracted_file
restore_backup(backup, target, overwrite=True)
"""
        process = subprocess.Popen(
            [sys.executable, "-c", child, str(self.backup), str(target), str(marker)],
            cwd=REPO,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not marker.exists():
                if process.poll() is not None:
                    stdout, stderr = process.communicate()
                    self.fail(
                        "restore subprocess exited before extraction interruption: "
                        + stdout.decode(errors="replace")
                        + stderr.decode(errors="replace")
                    )
                time.sleep(0.05)
            self.assertTrue(marker.exists(), "subprocess did not reach extraction stage")
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
            if process.stdout:
                process.stdout.close()
            if process.stderr:
                process.stderr.close()

        self.assertEqual((target / "keep.txt").read_text(), "old data")
        orphaned_staging = list(self.base.glob(".existing.restore-*"))
        self.assertEqual(len(orphaned_staging), 1)
        restored = restore_backup(self.backup, target, overwrite=True)
        self.assertTrue(restored["project_valid"])
        self.assertTrue((target / "shots.json").is_file())
        self.assertTrue(orphaned_staging[0].is_dir())

    def test_process_termination_during_overwrite_recovers_previous_destination(self):
        self.create()
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("old data")
        marker = self.base / "rename-complete.marker"
        child = r"""
import os
import sys
import time
from pathlib import Path
from project_backup import restore_backup

backup, target, marker = map(Path, sys.argv[1:4])
original_rename = os.rename

def terminate_after_old_target_is_moved(source, destination):
    original_rename(source, destination)
    if Path(destination).name.startswith(".existing.replaced-"):
        marker.write_text("old destination moved")
        while True:
            time.sleep(0.1)

os.rename = terminate_after_old_target_is_moved
restore_backup(backup, target, overwrite=True)
"""
        process = subprocess.Popen(
            [sys.executable, "-c", child, str(self.backup), str(target), str(marker)],
            cwd=REPO,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not marker.exists():
                if process.poll() is not None:
                    stdout, stderr = process.communicate()
                    self.fail(
                        "restore subprocess exited before interruption point: "
                        + stdout.decode(errors="replace")
                        + stderr.decode(errors="replace")
                    )
                time.sleep(0.05)
            self.assertTrue(marker.exists(), "subprocess did not reach the promotion boundary")
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
            if process.stdout:
                process.stdout.close()
            if process.stderr:
                process.stderr.close()

        self.assertFalse(target.exists())
        self.assertEqual(len(list(self.base.glob(".existing.replaced-*"))), 1)
        recovered = recover_interrupted_restore(target)
        self.assertEqual(recovered["status"], "previous_destination_recovered")
        self.assertEqual((target / "keep.txt").read_text(), "old data")
        self.assertEqual(len(list(self.base.glob(".existing.restore-*"))), 1)

    def test_process_termination_after_promotion_keeps_new_and_previous_destinations(self):
        self.create()
        target = self.base / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("old data")
        marker = self.base / "promotion-complete.marker"
        child = r"""
import os
import sys
import time
from pathlib import Path
from project_backup import restore_backup

backup, target, marker = map(Path, sys.argv[1:4])
original_rename = os.rename

def terminate_after_staging_is_promoted(source, destination):
    original_rename(source, destination)
    if (Path(source).name.startswith(".existing.restore-")
            and Path(destination).resolve() == target.resolve()):
        marker.write_text("staging promoted")
        while True:
            time.sleep(0.1)

os.rename = terminate_after_staging_is_promoted
restore_backup(backup, target, overwrite=True)
"""
        process = subprocess.Popen(
            [sys.executable, "-c", child, str(self.backup), str(target), str(marker)],
            cwd=REPO,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not marker.exists():
                if process.poll() is not None:
                    stdout, stderr = process.communicate()
                    self.fail(
                        "restore subprocess exited before promotion: "
                        + stdout.decode(errors="replace")
                        + stderr.decode(errors="replace")
                    )
                time.sleep(0.05)
            self.assertTrue(marker.exists(), "subprocess did not reach post-promotion boundary")
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
            if process.stdout:
                process.stdout.close()
            if process.stderr:
                process.stderr.close()

        self.assertTrue((target / "shots.json").is_file())
        self.assertIsNone(recover_interrupted_restore(target))
        self.assertTrue((target / "shots.json").is_file())
        previous = list(self.base.glob(".existing.replaced-*"))
        self.assertEqual(len(previous), 1)
        self.assertEqual((previous[0] / "keep.txt").read_text(), "old data")

    def test_ambiguous_interrupted_restore_recovery_changes_nothing(self):
        target = self.base / "existing"
        first = self.base / ".existing.replaced-first"
        second = self.base / ".existing.replaced-second"
        first.mkdir()
        second.mkdir()
        (first / "keep.txt").write_text("first")
        (second / "keep.txt").write_text("second")
        with self.assertRaisesRegex(RuntimeError, "Multiple previous restore destinations"):
            recover_interrupted_restore(target)
        self.assertFalse(target.exists())
        self.assertEqual((first / "keep.txt").read_text(), "first")
        self.assertEqual((second / "keep.txt").read_text(), "second")

    def test_recovery_matches_destination_names_literally(self):
        target = self.base / "project[1]"
        previous = self.base / ".project[1].replaced-crash"
        previous.mkdir()
        (previous / "keep.txt").write_text("old data")
        result = recover_interrupted_restore(target)
        self.assertEqual(result["status"], "previous_destination_recovered")
        self.assertEqual((target / "keep.txt").read_text(), "old data")

    def test_restore_rejects_destination_symlink(self):
        self.create()
        actual = self.base / "actual"
        actual.mkdir()
        link = self.base / "linked"
        link.symlink_to(actual, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symlink"):
            restore_backup(self.backup, link)
        self.assertEqual(list(actual.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
