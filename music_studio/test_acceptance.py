import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from acceptance import inspect_audio

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg required")
class AudioAcceptanceTests(unittest.TestCase):
    def test_decode_and_reject_silence(self):
        with tempfile.TemporaryDirectory() as d:
            for name, source in [("tone", "sine=frequency=440:duration=10"), ("silence", "anullsrc=r=44100:cl=mono")]:
                p = Path(d)/(name+".mp3")
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-t", "10", str(p)], check=True)
                if name=="tone":
                    self.assertTrue(inspect_audio(p, 10)["decode_passed"])
                    with self.assertRaises(RuntimeError):
                        inspect_audio(p, 60)
                else:
                    with self.assertRaises(RuntimeError):
                        inspect_audio(p, 10)
