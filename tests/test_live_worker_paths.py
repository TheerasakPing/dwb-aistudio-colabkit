"""Colab worker session path validation tests."""
from pathlib import Path
import tempfile
import unittest

import live_worker


class LiveWorkerSessionPathTests(unittest.TestCase):
    def test_valid_session_and_relative_folder_stay_under_drive_mount(self):
        with tempfile.TemporaryDirectory() as temp:
            mount = Path(temp) / "MyDrive"
            mount.mkdir()
            base = live_worker.session_folder(mount, "a" * 32, r"DWBKit\Project", False)
            self.assertTrue(base.is_dir())
            self.assertTrue(base.resolve().is_relative_to(mount.resolve()))
            self.assertEqual(base.relative_to(mount.resolve()), Path("DWBKit") / "Project" / "live" / ("a" * 32))

    def test_rejects_invalid_session_ids_before_creating_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            mount = Path(temp) / "MyDrive"
            mount.mkdir()
            for session in ("../escape", "A" * 32, "a" * 31, "", None):
                with self.subTest(session=session):
                    with self.assertRaises(ValueError):
                        live_worker.session_folder(mount, session, "DWBKit/Project", False)
            self.assertEqual(list(mount.iterdir()), [])

    def test_rejects_traversal_absolute_and_platform_reserved_folder_names(self):
        with tempfile.TemporaryDirectory() as temp:
            mount = Path(temp) / "MyDrive"
            mount.mkdir()
            for relative in ("../escape", "DWBKit/../../escape", "/tmp/escape",
                             r"DWBKit\..\escape", "DWBKit//Project", "CON", "folder."):
                with self.subTest(relative=relative):
                    with self.assertRaises(ValueError):
                        live_worker.session_folder(mount, "b" * 32, relative, False)
            self.assertEqual(list(mount.iterdir()), [])

    def test_rejects_symlink_that_escapes_drive_mount(self):
        with tempfile.TemporaryDirectory() as temp:
            mount = Path(temp) / "MyDrive"
            outside = Path(temp) / "outside"
            mount.mkdir()
            outside.mkdir()
            link = mount / "escape"
            try:
                link.symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"directory symlink is unavailable: {exc}")
            with self.assertRaises(ValueError):
                live_worker.session_folder(mount, "c" * 32, "escape/Project", False)
            self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
