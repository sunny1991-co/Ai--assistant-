import tempfile
import unittest
from pathlib import Path

from PIL import Image

from studio.youtube_upload import youtube_thumbnail


class YouTubeThumbnailTests(unittest.TestCase):
    def test_portrait_is_converted_to_youtube_landscape_jpeg(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "thumbnail.jpg"
            output = root / "out"
            output.mkdir()
            Image.new("RGB", (1080, 1920), (35, 90, 145)).save(source, "JPEG")

            result = youtube_thumbnail(source, output)

            self.assertEqual(result, output / "thumbnail-youtube.jpg")
            self.assertTrue(result.is_file())
            self.assertLessEqual(result.stat().st_size, 2_000_000)
            with Image.open(result) as image:
                self.assertEqual(image.size, (1280, 720))
                self.assertEqual(image.format, "JPEG")

    def test_existing_youtube_size_is_returned_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "thumbnail.jpg"
            output = root / "out"
            output.mkdir()
            Image.new("RGB", (1280, 720), (20, 40, 60)).save(source, "JPEG")

            result = youtube_thumbnail(source, output)

            self.assertEqual(result, source)
            self.assertFalse((output / "thumbnail-youtube.jpg").exists())


if __name__ == "__main__":
    unittest.main()
