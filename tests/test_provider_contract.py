"""Provider adapter contract and H3/Colab compatibility tests."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from providers import available_providers, get_provider


class ProviderContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "assets").mkdir()
        self.image = b"test-first-frame"
        self.digest = hashlib.sha256(self.image).hexdigest()
        (self.root / "assets" / (self.digest + ".png")).write_bytes(self.image)
        self.shot = {
            "id": "S01", "title": "Opening", "action": "A person enters.",
            "camera": "Static wide shot.", "sound": "Quiet room tone.",
            "aspect": "16:9", "role": "first_frame", "seconds": 4,
            "image": "assets/" + self.digest + ".png",
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_h3_adapter_is_registered_and_exposes_only_public_capabilities(self):
        descriptor = available_providers()[0]
        self.assertEqual(descriptor["id"], "h3-colab")
        self.assertEqual(descriptor["execution_mode"], "user-approved-colab-notebook")
        self.assertTrue(descriptor["capabilities"]["first_frame"])
        self.assertNotIn("api_key", str(descriptor).lower())

    def test_h3_adapter_prepares_legacy_compatible_request_and_asset_hashes(self):
        prepared = get_provider("h3-colab").prepare(
            self.root, self.shot, job_id="a" * 32, seed=7, gpu_profile="l4"
        )
        self.assertEqual(prepared["provider"], "h3-colab")
        self.assertEqual(prepared["raw"]["first_frame"], self.shot["image"])
        self.assertEqual(prepared["recipe"], "redcraft_redmix_8-native-v1")
        self.assertEqual(prepared["input_assets"][0]["sha256"], self.digest)

    def test_h3_adapter_selects_existing_t4_preview_recipe(self):
        prepared = get_provider("h3-colab").prepare(
            self.root, self.shot, job_id="b" * 32, seed=8, gpu_profile="t4"
        )
        self.assertEqual(prepared["recipe"], "redcraft_redmix_8-t4-preview-v1")

    def test_h3_adapter_rejects_asset_hash_mismatch(self):
        (self.root / self.shot["image"]).write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "แฮชภาพอ้างอิง"):
            get_provider("h3-colab").prepare(
                self.root, self.shot, job_id="c" * 32, seed=9, gpu_profile="l4"
            )

    def test_unknown_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ไม่รู้จัก"):
            get_provider("unknown")


if __name__ == "__main__":
    unittest.main()
