"""Review export manifest and take-selection regression tests."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import live_queue
import review_cut


class ReviewExportManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders" / "cuts").mkdir(parents=True)
        self.source_id = "a" * 32
        self.output = review_cut.movie_path(self.root, "b" * 64)
        self.source = self.root / "renders" / (self.source_id + ".mp4")
        self.source.write_bytes(b"source-take-bytes")
        self.output.write_bytes(b"assembled-movie-bytes")
        self.spec = {"key": "b" * 64, "rows": [{"shot": "shot-01", "title": "Opening",
                    "id": self.source_id, "take": 2}]}
        self.tracks = ({"codec_name": "h264", "width": 1280, "height": 720,
                        "r_frame_rate": "24/1", "duration": "4.0"},
                       {"codec_name": "aac", "sample_rate": "48000", "channels": 2,
                        "duration": "4.0"})

    def tearDown(self):
        self.temp.cleanup()

    def test_manifest_pins_output_and_every_source_by_sha256(self):
        with patch("review_cut.streams", return_value=self.tracks):
            manifest = review_cut.write_manifest(self.root, self.spec, self.output, "ffprobe")
        path = review_cut.manifest_path(self.root, self.spec["key"])
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved, manifest)
        self.assertEqual(manifest["schema"], "dwb.review-export.v1")
        self.assertEqual(manifest["sources"][0]["sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual(manifest["output"]["sha256"], hashlib.sha256(self.output.read_bytes()).hexdigest())
        self.assertEqual(manifest["output"]["bytes"], self.output.stat().st_size)
        self.assertEqual(manifest["sources"][0]["generation_id"], self.source_id)

    def test_manifest_refuses_missing_source_instead_of_recording_incomplete_export(self):
        self.source.unlink()
        with self.assertRaisesRegex(ValueError, "ไฟล์เทคต้นทางหาย"):
            review_cut.write_manifest(self.root, self.spec, self.output, "ffprobe")
        self.assertFalse(review_cut.manifest_path(self.root, self.spec["key"]).exists())

    def test_sequence_uses_selected_take_not_newest_take(self):
        older, newer = "1" * 32, "2" * 32
        (self.root / "renders" / (older + ".mp4")).write_bytes(b"older")
        (self.root / "renders" / (newer + ".mp4")).write_bytes(b"newer")
        live_queue.save(self.root, {"session": None, "selected": {"shot-01": older}, "jobs": [
            {"id": older, "shot": "shot-01", "take": 1, "status": "done"},
            {"id": newer, "shot": "shot-01", "take": 2, "status": "done"},
        ]})
        result = review_cut.sequence(self.root, [{"id": "shot-01", "title": "Opening"}])
        self.assertEqual(result["rows"][0]["id"], older)
        self.assertTrue(result["rows"][0]["selected"])


if __name__ == "__main__":
    unittest.main()
