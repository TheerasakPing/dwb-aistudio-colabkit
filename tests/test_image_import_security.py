"""Image import validation and filesystem containment tests."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, PngImagePlugin

import dwb


def image_bytes(fmt="PNG", metadata=False):
    image = Image.new("RGB", (8, 6), (12, 34, 56))
    output = BytesIO()
    options = {}
    if metadata and fmt == "PNG":
        info = PngImagePlugin.PngInfo()
        info.add_text("Comment", "private metadata")
        options["pnginfo"] = info
    image.save(output, format=fmt, **options)
    return output.getvalue()


class FakeOversizedImage:
    format = "PNG"
    width = 10000
    height = 10000

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class ImageImportSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = (Path(self.temp.name) / "project").resolve()
        self.root.mkdir()
        (self.root / "assets").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def test_png_import_strips_metadata_and_is_content_addressed(self):
        source = BytesIO(image_bytes("PNG", metadata=True))
        relative = dwb.import_image(self.root, source)
        target = self.root / relative
        self.assertTrue(dwb.ASSET.fullmatch(relative))
        self.assertEqual(dwb.digest(target.read_bytes()), target.stem)
        with Image.open(target) as imported:
            self.assertEqual(imported.format, "PNG")
            self.assertNotIn("Comment", imported.info)

    def test_jpeg_and_webp_are_normalized_to_png(self):
        for fmt in ("JPEG", "WEBP"):
            with self.subTest(format=fmt):
                relative = dwb.import_image(self.root, BytesIO(image_bytes(fmt)))
                with Image.open(self.root / relative) as imported:
                    self.assertEqual(imported.format, "PNG")

    def test_unsupported_gif_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "PNG, JPEG และ WebP"):
            dwb.import_image(self.root, BytesIO(image_bytes("GIF")))

    def test_malformed_image_is_rejected(self):
        with self.assertRaises(OSError):
            dwb.import_image(self.root, BytesIO(b"not an image"))

    def test_assets_symlink_escape_is_rejected_before_writing(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "assets").rmdir()
        (self.root / "assets").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "โฟลเดอร์ assets"):
            dwb.import_image(self.root, BytesIO(image_bytes()))
        self.assertEqual(list(outside.iterdir()), [])

    def test_existing_asset_symlink_is_rejected(self):
        source = BytesIO(image_bytes())
        relative = dwb.import_image(self.root, source)
        target = self.root / relative
        target.unlink()
        outside = Path(self.temp.name) / "outside.png"
        outside.write_bytes(b"outside data")
        target.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "ไฟล์ภาพปลายทาง"):
            dwb.import_image(self.root, BytesIO(image_bytes()))
        self.assertEqual(outside.read_bytes(), b"outside data")

    def test_oversized_image_is_rejected_before_pixel_conversion(self):
        with patch("PIL.Image.open", return_value=FakeOversizedImage()):
            with self.assertRaisesRegex(ValueError, "80 ล้านพิกเซล"):
                dwb.import_image(self.root, BytesIO(b"header only"))


if __name__ == "__main__":
    unittest.main()
