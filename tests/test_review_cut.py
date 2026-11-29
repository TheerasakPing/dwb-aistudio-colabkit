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
                    "id": self.source_id, "take": 2, "trim_start": 0.5, "trim_end": 3.5}]}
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
        self.assertEqual(manifest["schema"], "dwb.review-export.v2")
        self.assertEqual(manifest["sources"][0]["sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual(manifest["output"]["sha256"], hashlib.sha256(self.output.read_bytes()).hexdigest())
        self.assertEqual(manifest["output"]["bytes"], self.output.stat().st_size)
        self.assertEqual(manifest["sources"][0]["generation_id"], self.source_id)
        self.assertEqual(manifest["timeline"], [{"segment_id": None, "shot_id": "shot-01",
                                                  "trim_start_seconds": 0.5, "trim_end_seconds": 3.5}])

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

    def test_timeline_trim_changes_sequence_identity_and_is_validated(self):
        older, newer = "1" * 32, "2" * 32
        for token in (older, newer):
            (self.root / "renders" / (token + ".mp4")).write_bytes(token.encode())
        live_queue.save(self.root, {"session": None, "selected": {"shot-01": older}, "jobs": [
            {"id": older, "shot": "shot-01", "take": 1, "status": "done"},
            {"id": newer, "shot": "shot-01", "take": 2, "status": "done"},
        ]})
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "8.0"}, {})):
            full = review_cut.sequence(self.root, [{"id": "shot-01", "title": "Opening"}])
            trimmed = review_cut.sequence(self.root, [{"id": "shot-01", "title": "Opening"}],
                                          trims={"shot-01": {"start": 1.25, "end": 6.5}})
            self.assertNotEqual(full["key"], trimmed["key"])
            self.assertEqual(trimmed["rows"][0]["trim_start"], 1.25)
            self.assertEqual(trimmed["rows"][0]["trim_end"], 6.5)
            with self.assertRaisesRegex(ValueError, "จุดจบต้องมากกว่า"):
                review_cut.sequence(self.root, [{"id": "shot-01", "title": "Opening"}],
                                    trims={"shot-01": {"start": 6.5, "end": 6.0}})


if __name__ == "__main__":
    unittest.main()

class TimelineOrderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders" / "cuts").mkdir(parents=True)
        self.ids = {"shot-01": "1" * 32, "shot-02": "2" * 32}
        jobs = []
        for index, (shot, token) in enumerate(self.ids.items(), 1):
            (self.root / "renders" / (token + ".mp4")).write_bytes(token.encode())
            jobs.append({"id": token, "shot": shot, "take": 1, "status": "done"})
        live_queue.save(self.root, {"session": None, "selected": {}, "jobs": jobs})
        self.shots = [{"id": "shot-01", "title": "Opening"}, {"id": "shot-02", "title": "Ending"}]

    def tearDown(self):
        self.temp.cleanup()

    def test_reordering_changes_export_identity_and_row_order(self):
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "4.0"}, {})):
            original = review_cut.sequence(self.root, self.shots)
            reordered = review_cut.sequence(self.root, self.shots, order=["shot-02", "shot-01"])
        self.assertEqual([row["shot"] for row in reordered["rows"]], ["shot-02", "shot-01"])
        self.assertNotEqual(original["key"], reordered["key"])

    def test_order_must_be_complete_unique_permutation(self):
        with self.assertRaisesRegex(ValueError, "ครบและไม่ซ้ำ"):
            review_cut.sequence(self.root, self.shots, order=["shot-01", "shot-01"])
        with self.assertRaisesRegex(ValueError, "ครบและไม่ซ้ำ"):
            review_cut.sequence(self.root, self.shots, order=["shot-01"])


class TimelineSplitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders" / "cuts").mkdir(parents=True)
        self.token = "a" * 32
        (self.root / "renders" / (self.token + ".mp4")).write_bytes(b"immutable-source")
        live_queue.save(self.root, {"session": None, "selected": {}, "jobs": [
            {"id": self.token, "shot": "shot-01", "take": 1, "status": "done"}]})
        self.shots = [{"id": "shot-01", "title": "Opening"}]

    def tearDown(self):
        self.temp.cleanup()

    def test_split_segments_keep_same_generation_and_change_export_identity(self):
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "8.0"}, {})):
            whole = review_cut.sequence(self.root, self.shots)
            split = review_cut.sequence(self.root, self.shots, segments=[
                {"segment_id":"segment-a", "shot":"shot-01", "start":0, "end":4},
                {"segment_id":"segment-b", "shot":"shot-01", "start":4, "end":8},
            ])
        self.assertEqual(len(split["rows"]), 2)
        self.assertEqual([row["id"] for row in split["rows"]], [self.token, self.token])
        self.assertEqual([(row["trim_start"], row["trim_end"]) for row in split["rows"]], [(0.0,4.0),(4.0,8.0)])
        self.assertNotEqual(whole["key"], split["key"])
        self.assertEqual((self.root / "renders" / (self.token + ".mp4")).read_bytes(), b"immutable-source")

    def test_split_rejects_duplicate_ids_unknown_shots_and_invalid_ranges(self):
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "8.0"}, {})):
            duplicate = [{"segment_id":"segment-a", "shot":"shot-01", "start":0, "end":3},
                         {"segment_id":"segment-a", "shot":"shot-01", "start":3, "end":8}]
            with self.assertRaisesRegex(ValueError, "ไม่ซ้ำ"):
                review_cut.sequence(self.root, self.shots, segments=duplicate)
            with self.assertRaisesRegex(ValueError, "ไม่มีอยู่"):
                review_cut.sequence(self.root, self.shots, segments=[{"segment_id":"segment-x", "shot":"missing", "start":0, "end":2}])
            with self.assertRaisesRegex(ValueError, "ช่วง Split Clip"):
                review_cut.sequence(self.root, self.shots, segments=[{"segment_id":"segment-x", "shot":"shot-01", "start":3, "end":2}])
            with self.assertRaisesRegex(ValueError, "เกินความยาว"):
                review_cut.sequence(self.root, self.shots, segments=[{"segment_id":"segment-x", "shot":"shot-01", "start":0, "end":9}])


class TimelineTransitionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders" / "cuts").mkdir(parents=True)
        self.tokens = ["b" * 32, "c" * 32]
        jobs = []
        for index, token in enumerate(self.tokens):
            (self.root / "renders" / (token + ".mp4")).write_bytes(token.encode())
            jobs.append({"id": token, "shot": f"shot-{index+1:02d}", "take": 1, "status": "done"})
        live_queue.save(self.root, {"session": None, "selected": {}, "jobs": jobs})
        self.shots = [{"id": "shot-01", "title": "Opening"}, {"id": "shot-02", "title": "Ending"}]

    def tearDown(self):
        self.temp.cleanup()

    def test_crossfade_changes_export_identity_and_is_manifested(self):
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "4.0"}, {})):
            cut = review_cut.sequence(self.root, self.shots)
            fade = review_cut.sequence(self.root, self.shots, transitions=[{"type":"crossfade", "duration":0.5}])
        self.assertNotEqual(cut["key"], fade["key"])
        self.assertEqual(fade["transitions"], [{"type":"crossfade", "duration":0.5}])

    def test_transition_count_type_and_duration_are_validated(self):
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "4.0"}, {})):
            with self.assertRaisesRegex(ValueError, "จำนวน Transition"):
                review_cut.sequence(self.root, self.shots, transitions=[])
            with self.assertRaisesRegex(ValueError, "ชนิด Transition"):
                review_cut.sequence(self.root, self.shots, transitions=[{"type":"wipe"}])
            with self.assertRaisesRegex(ValueError, "ระยะเวลา Crossfade"):
                review_cut.sequence(self.root, self.shots, transitions=[{"type":"crossfade", "duration":3}])
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "1.5"}, {})):
            with self.assertRaisesRegex(ValueError, "สั้นกว่าคลิป"):
                review_cut.sequence(self.root, self.shots, transitions=[{"type":"crossfade", "duration":1.5}])

class ExportApprovalGateTests(unittest.TestCase):
    def test_final_export_requires_every_segment_review_approved(self):
        approved = {"rows": [
            {"shot": "S01", "take": 1, "review_status": "approved"},
            {"shot": "S02", "take": 3, "review_status": "approved"},
        ]}
        review_cut.validate_export_approval(approved)

    def test_final_export_rejects_pending_or_rejected_take(self):
        for status in ("pending", "rejected", None):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "ต้องอนุมัติ Review"):
                review_cut.validate_export_approval({"rows": [
                    {"shot": "S01", "take": 2, "review_status": status}
                ]})

class ExportProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders" / "cuts").mkdir(parents=True)
        self.token = "d" * 32
        (self.root / "renders" / (self.token + ".mp4")).write_bytes(b"profile-source")
        live_queue.save(self.root, {"session": None, "selected": {}, "jobs": [
            {"id": self.token, "shot": "S01", "take": 1, "status": "done", "review_status": "approved"}]})
        self.shots = [{"id": "S01", "title": "Opening"}]

    def tearDown(self):
        self.temp.cleanup()

    def test_profiles_have_distinct_export_identity_and_settings(self):
        with patch("review_cut.ffmpeg_setup.find", return_value=(("ffmpeg", "ffprobe"), {})), \
             patch("review_cut.streams", return_value=({"duration": "4.0"}, {})):
            preview = review_cut.sequence(self.root, self.shots, profile="preview")
            vertical = review_cut.sequence(self.root, self.shots, profile="social_vertical")
            master = review_cut.sequence(self.root, self.shots, profile="landscape_master")
        self.assertEqual(preview["profile_settings"], {"width":1280,"height":720,"fps":24,"crf":26})
        self.assertEqual(vertical["profile_settings"], {"width":1080,"height":1920,"fps":30,"crf":20})
        self.assertEqual(master["profile_settings"], {"width":1920,"height":1080,"fps":24,"crf":18})
        self.assertEqual(len({preview["key"], vertical["key"], master["key"]}), 3)

    def test_unknown_profile_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Export Profile"):
            review_cut.sequence(self.root, self.shots, profile="cinema-ultra")


class MediaValidationTests(unittest.TestCase):
    def test_rejects_invalid_video_metadata(self):
        with self.assertRaisesRegex(ValueError, "FPS"):
            review_cut.validate_media_tracks([({"width":1280,"height":720,"duration":"2","avg_frame_rate":"0/0"}, {})])

    def test_rejects_audio_video_duration_drift(self):
        video = {"width":1280,"height":720,"duration":"2.0","avg_frame_rate":"24/1"}
        audio = {"duration":"3.0"}
        with self.assertRaisesRegex(ValueError, "Audio/Video"):
            review_cut.validate_media_tracks([(video,audio)], require_audio_sync=True)

    def test_accepts_valid_silent_or_synchronized_source(self):
        video = {"width":1280,"height":720,"duration":"2.0","avg_frame_rate":"24/1"}
        review_cut.validate_media_tracks([(video,{})], require_audio_sync=True)
        review_cut.validate_media_tracks([(video,{"duration":"2.05"})], require_audio_sync=True)

class AudioMultiTrackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders" / "audio").mkdir(parents=True)
        self.audio_id = hashlib.sha256(b"audio").hexdigest()
        self.asset = {"track_id": self.audio_id, "name": "music.wav", "role": "music",
                      "path": "renders/audio/" + self.audio_id + ".wav", "sha256": self.audio_id,
                      "bytes": 5, "duration": 10.0, "codec": "pcm_s16le", "sample_rate": "48000", "channels": 2}
        (self.root / self.asset["path"]).write_bytes(b"audio")
        (self.root / "renders" / "audio" / "tracks.json").write_text(json.dumps([self.asset]))

    def tearDown(self):
        self.temp.cleanup()

    def test_audio_selection_validates_role_gain_offset_and_trim(self):
        selected = review_cut.normalize_audio_tracks(self.root, [{"track_id": self.audio_id, "role": "dialogue",
                                                                  "gain": 0.6, "offset": 1.25, "start": 0.5, "end": 8}])
        self.assertEqual(selected[0]["role"], "dialogue")
        self.assertEqual(selected[0]["gain"], 0.6)
        self.assertEqual(selected[0]["offset"], 1.25)
        for values in ({"gain": 3}, {"offset": -1}, {"start": 9, "end": 8}, {"role": "fx"}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                review_cut.normalize_audio_tracks(self.root, [{"track_id": self.audio_id, **values}])

    def test_audio_selection_rejects_unknown_duplicate_and_symlink_asset(self):
        with self.assertRaises(ValueError):
            review_cut.normalize_audio_tracks(self.root, [{"track_id": "d" * 64}])
        with self.assertRaises(ValueError):
            review_cut.normalize_audio_tracks(self.root, [{"track_id": self.audio_id}, {"track_id": self.audio_id}])
        path = self.root / self.asset["path"]
        path.unlink(); path.symlink_to(self.root / "missing.wav")
        with self.assertRaises(ValueError):
            review_cut.normalize_audio_tracks(self.root, [{"track_id": self.audio_id}])

    def test_audio_manifest_pins_original_asset_sha256_and_mix_settings(self):
        source_id = "a" * 32
        source = self.root / "renders" / (source_id + ".mp4")
        output = self.root / "renders" / "cuts" / ("b" * 64 + ".mp4")
        output.parent.mkdir(parents=True)
        source.write_bytes(b"video-source"); output.write_bytes(b"video-output")
        spec = {"key": "b" * 64, "rows": [{"shot": "s1", "title": "Scene", "id": source_id,
                "take": 1, "trim_start": 0, "trim_end": 2}],
                "audio_tracks": [{**self.asset, "gain": 0.5, "offset": 0.25, "start": 1.0, "end": 5.0}]}
        probe_tracks = ({"codec_name": "h264", "width": 1280, "height": 720, "r_frame_rate": "24/1", "duration": "2"},
                        {"codec_name": "aac", "sample_rate": "48000", "channels": 2, "duration": "2"})
        with patch("review_cut.streams", return_value=probe_tracks):
            manifest = review_cut.write_manifest(self.root, spec, output, "ffprobe")
        audio = manifest["audio_tracks"][0]
        self.assertEqual(audio["sha256"], self.audio_id)
        self.assertEqual(audio["gain"], 0.5)
        self.assertEqual(audio["offset"], 0.25)

    def test_audio_asset_hash_mismatch_is_rejected(self):
        (self.root / self.asset["path"]).write_bytes(b"tampered-audio")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            review_cut.normalize_audio_tracks(self.root, [{"track_id": self.audio_id}])
