"""Crash-recovery tests for append-only project history."""
import tempfile
import unittest
from pathlib import Path

import dwb
import history


class HistoryRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "film-project"
        self.root.mkdir()
        (self.root / "assets").mkdir()
        self.plan = {
            "version": 1,
            "title": "Recovery Test",
            "target": dwb.DEFAULT_TARGET,
            "shots": [],
        }
        self.script = "A short recovery fixture."
        revision = dwb.revision_of(self.plan, self.script)
        self.event = {
            "number": 1,
            "time": "2026-11-28T00:00:00+00:00",
            "author": "test",
            "action": "crash simulation",
            "plan": self.plan,
            "script": self.script,
            "review": {"revision": revision, "status": "pending", "note": ""},
        }

    def tearDown(self):
        self.temp.cleanup()

    def write_pending_marker(self):
        dwb.save(self.root / ".pending.json", dwb.encoded(self.event))

    def test_recover_finishes_pending_transaction(self):
        self.write_pending_marker()
        history.recover(self.root)
        self.assertFalse((self.root / ".pending.json").exists())
        self.assertEqual(len(history.entries(self.root)), 1)
        self.assertEqual(history.read(history.entries(self.root)[0]), self.event)
        self.assertEqual(dwb.read_json(self.root / "shots.json"), self.plan)
        self.assertEqual((self.root / "SCRIPT.md").read_text(), self.script)
        self.assertEqual(dwb.read_json(self.root / "review.json"), self.event["review"])
        self.assertTrue((self.root / "h3_inputs.json").is_file())
        self.assertTrue((self.root / "BOARD.md").is_file())
        self.assertTrue((self.root / "BOARD.html").is_file())

    def test_recover_overwrites_partial_stale_projection_files(self):
        self.write_pending_marker()
        (self.root / "shots.json").write_text('{"stale": true}')
        (self.root / "SCRIPT.md").write_text("partial old script")
        history.recover(self.root)
        self.assertEqual(dwb.read_json(self.root / "shots.json"), self.plan)
        self.assertEqual((self.root / "SCRIPT.md").read_text(), self.script)

    def test_recovery_is_idempotent(self):
        self.write_pending_marker()
        history.recover(self.root)
        history.recover(self.root)
        self.assertEqual(len(history.entries(self.root)), 1)
        self.assertEqual(history.current(self.root)["number"], 1)
        self.assertFalse((self.root / ".pending.json").exists())

    def test_current_recovers_pending_marker_before_reading_project(self):
        self.write_pending_marker()
        current = history.current(self.root)
        self.assertEqual(current["number"], 1)
        self.assertEqual(current["plan"]["title"], "Recovery Test")
        self.assertTrue((self.root / "history" / "00000001.json").is_file())

    def test_identical_commit_does_not_duplicate_history_revision(self):
        first = history.commit(
            self.root, self.plan, self.script, self.event["review"], "test", "initial"
        )
        second = history.commit(
            self.root, self.plan, self.script, self.event["review"], "test", "duplicate"
        )
        self.assertEqual(first["number"], 1)
        self.assertEqual(second["number"], 1)
        self.assertEqual(len(history.entries(self.root)), 1)


if __name__ == "__main__":
    unittest.main()
