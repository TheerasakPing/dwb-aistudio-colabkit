"""Security and robustness tests for imported still images."""
import hashlib
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import dwb


class ImageImportSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()
        (self.root / "assets").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def image_bytes(self, image_format="PNG", metadata=False):
        image = Image.new("RGB", (8, 6), (32, 64, 96))
        stream = BytesIO()
        kwargs = {}
        if metadata and image_format == "JPEG":
            exif = Image.Exif()
            exif[270] = "private camera metadata"
            kwargs["exif"] = exif
        image.save(stream, format=image_format, **kwargs)
        return stream.getvalue()

    def test_accepts_supported_still_image_formats_and_normalizes_to_png(self):
        for image_format in ("PNG", "JPEG", "WEBP"):
            with self.subTest(image_format=image_format):
                result = dwb.import_image(self.root, BytesIO(self.image_bytes(image_format)))
                self.assertRegex(result, r"^assets/[a-f0-9]{64}\.png$")
                with Image.open(self.root / result) as saved:
                    self.assertEqual(saved.format, "PNG")
                    self.assertEqual(saved.size, (8, 6))

    def test_imported_image_is_content_addressed_and_deduplicated(self):
        raw = self.image_bytes()
        first = dwb.import_image(self.root, BytesIO(raw))
        second = dwb.import_image(self.root, BytesIO(raw))
        self.assertEqual(first, second)
        self.assertEqual(len(list((self.root / "assets").glob("*.png"))), 1)
        self.assertEqual(
            hashlib.sha256((self.root / first).read_bytes()).hexdigest(),
            Path(first).stem,
        )

    def test_exif_metadata_is_not_preserved_in_normalized_asset(self):
        result = dwb.import_image(self.root, BytesIO(self.image_bytes("JPEG", metadata=True)))
        with Image.open(self.root / result) as saved:
            self.assertNotIn("exif", {key.lower() for key in saved.info})
            self.assertNotIn("private camera metadata", str(saved.info))

    def test_rejects_animated_webp_even_when_format_is_supported(self):
        first = Image.new("RGB", (8, 6), (255, 0, 0))
        second = Image.new("RGB", (8, 6), (0, 0, 255))
        stream = BytesIO()
        first.save(stream, format="WEBP", save_all=True, append_images=[second], duration=100, loop=0)
        with self.assertRaisesRegex(ValueError, "ภาพเคลื่อนไหว"):
            dwb.import_image(self.root, BytesIO(stream.getvalue()))

    def test_rejects_unrecognized_or_malformed_image_bytes(self):
        with self.assertRaisesRegex(ValueError, "เสียหาย|ไม่ใช่ภาพ"):
            dwb.import_image(self.root, BytesIO(b"not an image"))

    def test_rejects_unsupported_gif_format(self):
        image = Image.new("RGB", (8, 6), (0, 0, 0))
        stream = BytesIO()
        image.save(stream, format="GIF")
        with self.assertRaisesRegex(ValueError, "PNG, JPEG และ WebP"):
            dwb.import_image(self.root, BytesIO(stream.getvalue()))

    def test_rejects_file_with_image_extension_but_invalid_content(self):
        fake = self.root / "portrait.png"
        fake.write_bytes(b"this is not a PNG file")
        with self.assertRaises(ValueError):
            dwb.import_image(self.root, fake)

    def test_rejects_compressed_input_over_32_mib(self):
        raw = b"x" * (dwb.MAX_IMAGE_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "32 MiB"):
            dwb.import_image(self.root, BytesIO(raw))

    def test_rejects_oversized_source_path_before_decoding(self):
        oversized = self.root / "oversized.jpg"
        with oversized.open("wb") as stream:
            stream.truncate(dwb.MAX_IMAGE_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "32 MiB"):
            dwb.import_image(self.root, oversized)

    def test_rejects_image_dimensions_over_80_megapixels(self):
        class OversizedImage:
            format = "PNG"
            n_frames = 1
            width = 10_000
            height = 10_000
            info = {}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with patch("PIL.Image.open", return_value=OversizedImage()):
            with self.assertRaisesRegex(ValueError, "80 ล้านพิกเซล"):
                dwb.import_image(self.root, BytesIO(b"fixture"))

    def test_rejects_assets_directory_symlink_escape(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "assets").rmdir()
        (self.root / "assets").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "assets"):
            dwb.import_image(self.root, BytesIO(self.image_bytes()))
        self.assertEqual(list(outside.iterdir()), [])

    def test_rejects_preexisting_symlink_at_content_addressed_target(self):
        raw = self.image_bytes()
        outside = Path(self.temp.name) / "outside.png"
        outside.write_bytes(b"do not overwrite")
        target = self.root / "assets" / ("a" * 64 + ".png")
        target.symlink_to(outside)
        with patch.object(dwb, "digest", return_value="a" * 64):
            with self.assertRaisesRegex(ValueError, "ปลายทาง"):
                dwb.import_image(self.root, BytesIO(raw))
        self.assertEqual(outside.read_bytes(), b"do not overwrite")


if __name__ == "__main__":
    unittest.main()
