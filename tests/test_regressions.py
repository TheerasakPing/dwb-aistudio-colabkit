"""Offline regression tests for the local film-board toolkit.

These tests intentionally avoid ComfyUI, model downloads, Google Drive and GPU access.
Run with: python -m unittest discover -s tests -v
"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess

import live_queue
import live_worker
import review_cut


class ProjectPathTests(unittest.TestCase):
    def test_relative_folder_accepts_nested_drive_path(self):
        self.assertEqual(live_queue.relative_folder("DWBKit/Film/Scene 01"),
                         "DWBKit/Film/Scene 01")

    def test_relative_folder_rejects_traversal_and_reserved_names(self):
        for value in ("../outside", "DWBKit/../../outside", "CON", "folder/", "a:b"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    live_queue.relative_folder(value)


class ComfyPollingTests(unittest.TestCase):
    @patch("live_worker.request", return_value={"prompt_id": "prompt-1"})
    def test_non_positive_deadline_is_rejected_before_polling(self, request):
        with self.assertRaises(ValueError):
            live_worker.run_graph({}, "kit_", timeout_seconds=0)
        request.assert_called_once_with("/prompt", {"prompt": {}})

    @patch("live_worker.time.monotonic", side_effect=[0, 1])
    @patch("live_worker.request", side_effect=[
        {"prompt_id": "prompt-1"},
        {},
    ])
    def test_missing_history_times_out_instead_of_polling_forever(self, request, monotonic):
        with self.assertRaisesRegex(TimeoutError, "ภายใน 1 วินาที"):
            live_worker.run_graph({}, "kit_", timeout_seconds=1, poll_interval=0.01)
        self.assertEqual(request.call_count, 2)


class MediaSubprocessTests(unittest.TestCase):
    def test_ffmpeg_timeout_is_reported_as_actionable_error(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("review_cut.subprocess.run",
                       side_effect=subprocess.TimeoutExpired(["ffmpeg"], 2)) as run:
                with self.assertRaisesRegex(ValueError, "เกิน 2 วินาที"):
                    review_cut.run(["ffmpeg"], Path(folder), timeout_seconds=2)
                self.assertEqual(run.call_args.kwargs["timeout"], 2)

    def test_ffmpeg_subprocess_receives_default_timeout(self):
        completed = subprocess.CompletedProcess(["ffprobe"], 0, stdout="{}", stderr="")
        with tempfile.TemporaryDirectory() as folder:
            with patch("review_cut.subprocess.run", return_value=completed) as run:
                self.assertEqual(review_cut.run(["ffprobe"], Path(folder)), "{}")
                self.assertEqual(run.call_args.kwargs["timeout"], 600)


if __name__ == "__main__":
    unittest.main()
