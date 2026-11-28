"""Animatic render manifest and FFmpeg command safety tests."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import animatic
import history

REPO = Path(__file__).resolve().parents[1]


class AnimaticTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "film"
        shutil.copytree(REPO / "examples" / "yuna", self.root)
        current = history.current(self.root)
        plan = deepcopy(current["plan"])
        shot = next(row for row in plan["shots"] if row.get("image"))
        plan["shots"] = [shot]
        self.event = {**current, "plan": plan}

    def tearDown(self):
        self.temp.cleanup()

    def fake_run(self, command, cwd, timeout=900):
        if str(command[0]).endswith("ffmpeg"):
            Path(command[-1]).write_bytes(b"fake-mp4-content")
            return ""
        path = Path(command[-1])
        if path.name.startswith("scratch"):
            return json.dumps({"streams": [{"codec_type": "audio"}], "format": {"duration": "5"}})
        streams = [{"codec_type": "video", "width": 1280, "height": 720},
                   {"codec_type": "audio"}]
        return json.dumps({"streams": streams, "format": {"duration": "5"}})

    @patch("animatic.run")
    @patch("animatic.ffmpeg_setup.find", return_value=([Path("/fake/ffmpeg"), Path("/fake/ffprobe")], {"state": "ready"}))
    def test_render_creates_revision_pinned_mp4_and_sha256_manifest(self, _find, run):
        run.side_effect = self.fake_run
        result = animatic.render(self.root, self.event)
        self.assertEqual(result["revision"], self.event["review"]["revision"])
        self.assertEqual(result["shot_ids"], [self.event["plan"]["shots"][0]["id"]])
        self.assertFalse(result["audio_attached"])
        path = animatic.movie_path(self.root, result["key"])
        self.assertEqual(path.read_bytes(), b"fake-mp4-content")
        self.assertEqual(animatic.status(self.root, result["revision"])["sha256"], result["sha256"])
        self.assertEqual(len([call for call in run.call_args_list if str(call.args[0][0]).endswith("ffmpeg")]), 1)

    @patch("animatic.run")
    @patch("animatic.ffmpeg_setup.find", return_value=([Path("/fake/ffmpeg"), Path("/fake/ffprobe")], {"state": "ready"}))
    def test_optional_scratch_audio_is_validated_and_embedded(self, _find, run):
        run.side_effect = self.fake_run
        result = animatic.render(self.root, self.event, audio_bytes=b"fake-audio", audio_name="scratch.wav")
        self.assertTrue(result["audio_attached"])
        ffmpeg_call = next(call.args[0] for call in run.call_args_list if str(call.args[0][0]).endswith("ffmpeg"))
        self.assertIn("-af", ffmpeg_call)
        self.assertIn("160k", ffmpeg_call)

    @patch("animatic.run")
    @patch("animatic.ffmpeg_setup.find", return_value=([Path("/fake/ffmpeg"), Path("/fake/ffprobe")], {"state": "ready"}))
    def test_corrupt_animatic_is_not_reported_or_served(self, _find, run):
        run.side_effect = self.fake_run
        result = animatic.render(self.root, self.event)
        path = animatic.movie_path(self.root, result["key"])
        path.write_bytes(b"tampered")
        self.assertFalse(animatic.status(self.root, result["revision"])["ready"])
        with self.assertRaises(FileNotFoundError):
            animatic.movie_path(self.root, result["key"])

    def test_invalid_audio_extension_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "รองรับ Scratch audio"):
            animatic.render(self.root, self.event, audio_bytes=b"x", audio_name="payload.exe")

    def test_missing_ffmpeg_is_reported_without_creating_output(self):
        with patch("animatic.ffmpeg_setup.find", return_value=(None, {"message": "FFmpeg missing"})):
            with self.assertRaisesRegex(ValueError, "FFmpeg missing"):
                animatic.render(self.root, self.event)
        self.assertFalse((self.root / "renders" / "animatics").exists())

    def test_renders_symlink_is_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "renders").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "ไม่ปลอดภัย"):
            animatic.status(self.root, self.event["review"]["revision"])


if __name__ == "__main__":
    unittest.main()
