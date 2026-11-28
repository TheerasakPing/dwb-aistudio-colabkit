"""Generation manifest integrity and lineage tests."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import generation_manifest


class GenerationManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "renders").mkdir()
        self.output = self.root / "renders" / ("a" * 32 + ".mp4")
        self.output.write_bytes(b"verified-mp4-output")
        self.job = {
            "id": "a" * 32, "provider": "h3-colab", "provider_version": "1.0",
            "version": 4, "shot": "S02", "take": 3, "recipe": "redcraft-v1",
            "gpu": "l4", "seed": 42, "raw": {"seconds": 5, "aspect_ratio": "16:9"},
            "input_assets": [{"path": "assets/abc.png", "sha256": "abc", "bytes": 3}],
            "created": 100, "ended_at": 200,
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_manifest_pins_provider_inputs_parameters_and_output(self):
        path = generation_manifest.write(self.root, self.job, self.output)
        value = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(value["generation_id"], self.job["id"])
        self.assertEqual(value["project_revision"], 4)
        self.assertEqual(value["input_assets"], self.job["input_assets"])
        self.assertEqual(value["parameters"]["seed"], 42)
        self.assertEqual(value["output"]["sha256"], hashlib.sha256(self.output.read_bytes()).hexdigest())
        self.assertEqual(value["parent_generation_id"], None)

    def test_upscale_manifest_records_parent_generation_lineage(self):
        self.job.update(id="b" * 32, provider="relayvsr", source="a" * 32, source_sha256="source-hash")
        output = self.root / "renders" / ("b" * 32 + ".mp4")
        output.write_bytes(b"upscaled-mp4")
        path = generation_manifest.write(self.root, self.job, output)
        value = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(value["parent_generation_id"], "a" * 32)
        self.assertEqual(value["provider"], "relayvsr")

    def test_manifest_is_immutable_when_lineage_changes(self):
        generation_manifest.write(self.root, self.job, self.output)
        self.job["seed"] = 999
        with self.assertRaises(FileExistsError):
            generation_manifest.write(self.root, self.job, self.output)

    def test_replayed_completion_is_idempotent_after_crash_recovery(self):
        path = generation_manifest.write(self.root, self.job, self.output)
        original = path.read_text(encoding="utf-8")
        self.job["ended_at"] = 999
        self.assertEqual(generation_manifest.write(self.root, self.job, self.output), path)
        self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_missing_or_symlink_output_is_rejected(self):
        missing = self.root / "renders" / "missing.mp4"
        with self.assertRaisesRegex(ValueError, "ไม่พบไฟล์ผลลัพธ์"):
            generation_manifest.build(self.root, self.job, missing)
        link = self.root / "renders" / "link.mp4"
        link.symlink_to(self.output)
        with self.assertRaisesRegex(ValueError, "ไม่พบไฟล์ผลลัพธ์"):
            generation_manifest.build(self.root, self.job, link)


if __name__ == "__main__":
    unittest.main()
