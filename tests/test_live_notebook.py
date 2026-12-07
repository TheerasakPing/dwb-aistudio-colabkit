"""Offline tests for generated Colab notebooks and secret boundaries."""
import unittest

import live_queue


class LiveNotebookTests(unittest.TestCase):
    def test_generated_notebook_is_session_scoped_and_contains_no_credentials(self):
        session = "a" * 32
        notebook = live_queue.notebook("Film Project", session, "DWBKit/Teaser", True)
        self.assertEqual(notebook["nbformat"], 4)
        self.assertEqual(
            notebook["metadata"]["colab"]["name"],
            "dwb-colabkit-film-project-h3-aaaaaaaa.ipynb",
        )
        source = "\n".join(
            line
            for cell in notebook["cells"]
            for line in cell.get("source", [])
        )
        self.assertIn(session, source)
        self.assertIn("DWBKit/Teaser", source)
        self.assertIn("drive.mount('/content/drive')", source)
        self.assertIn("check_session=True", source)
        self.assertIn(live_queue.COLAB_RUNTIME_SOURCE_REVISION, source)
        self.assertIn("raw.githubusercontent.com/TheerasakPing/dwb-aistudio-colabkit/", source)
        self.assertIn("hashlib.sha256(data).hexdigest() != expected", source)
        for python_minor in ("311", "312"):
            self.assertIn(f"runtime-cp{python_minor}-linux-x86_64", source)
        for lock in ("h3.txt", "relay.txt", "t4.txt"):
            self.assertIn(lock, source)
        self.assertIn("--require-hashes", (live_queue.HERE / "live_worker.py").read_text(encoding="utf-8"))
        for secret_marker in ("AIzaSy", "ya29.", "access_token", "refresh_token", "Cookie:"):
            self.assertNotIn(secret_marker, source)

    def test_generated_notebook_rejects_invalid_session_and_drive_traversal(self):
        with self.assertRaises(ValueError):
            live_queue.notebook("Film Project", "not-a-session", "DWBKit/Teaser")
        with self.assertRaises(ValueError):
            live_queue.notebook("Film Project", "a" * 32, "../outside")
        with self.assertRaises(ValueError):
            live_queue.notebook("Film Project", "a" * 32, "DWBKit/../outside")


if __name__ == "__main__":
    unittest.main()
