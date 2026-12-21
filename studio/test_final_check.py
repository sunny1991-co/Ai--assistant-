"""The last check before publishing: a good video passes; black, cracked, silent or wrong-size videos are stopped."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import final_check


def make(path, size="1080x1920", seconds=8, black=None, volume=1.5, silent=None, clip=False):
    """A small test video: moving pattern + a tone; optional black stretch (start, end), silent stretch, or clipping."""
    vf = []
    if black:
        vf.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,{black[0]},{black[1]})'")
    af = [f"volume={8.0 if clip else volume}"]
    if silent:
        af.append(f"volume=0:enable='between(t,{silent[0]},{silent[1]})'")
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=10:duration={seconds}",
           "-f", "lavfi", "-i", f"sine=frequency=330:sample_rate=48000:duration={seconds}"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-af", ",".join(af), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac",
            "-shortest", str(path)]
    subprocess.run(cmd, check=True)
    return path


class FinalCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def failed(self, report):
        return [k for k, v in report["checks"].items() if not v]

    def test_good_short_and_long_pass(self):
        self.assertEqual(self.failed(final_check.check(make(self.dir / "short.mp4"))), [])
        self.assertEqual(self.failed(final_check.check(make(self.dir / "long.mp4", size="1280x720", seconds=70))), [])

    def test_black_stretch_is_stopped(self):
        self.assertIn("काली स्क्रीन नहीं", self.failed(final_check.check(make(self.dir / "short.mp4", black=(3, 5)))))

    def test_clipping_is_stopped(self):
        self.assertIn("आवाज़ फटती नहीं (clipping)", self.failed(final_check.check(make(self.dir / "short.mp4", clip=True))))

    def test_silence_in_the_middle_is_stopped_but_a_quiet_end_card_is_fine(self):
        mid = final_check.check(make(self.dir / "short.mp4", seconds=20, silent=(5, 13)))
        self.assertIn("आवाज़ बीच में ग़ायब नहीं", self.failed(mid))
        end = final_check.check(make(self.dir / "long.mp4", size="1920x1080", seconds=20, silent=(13, 21)))
        self.assertEqual(self.failed(end), [])

    def test_shorts_over_55_seconds_and_wrong_shapes_are_stopped(self):
        self.assertIn("अवधि", self.failed(final_check.check(make(self.dir / "short.mp4", seconds=58))))
        self.assertIn("सही resolution", self.failed(final_check.check(make(self.dir / "long.mp4", size="1080x1920"))))
        self.assertIn("सही resolution", self.failed(final_check.check(make(self.dir / "short.mp4", size="720x1280"))))
        self.assertEqual(self.failed(final_check.check(make(self.dir / "part1.mp4"))), [])    # kahani parts: vertical by shape

    def test_folder_run_writes_the_report_and_fails_on_any_bad_video(self):
        make(self.dir / "short.mp4")
        self.assertEqual(final_check.main([str(self.dir)]), 0)
        self.assertTrue(json.loads((self.dir / "final-check.json").read_text())["ok"])
        make(self.dir / "lucky.mp4", black=(2, 6))
        self.assertEqual(final_check.main([str(self.dir)]), 1)
        self.assertEqual(final_check.main([str(Path(tempfile.mkdtemp()))]), 1)          # no video at all

    def test_parsers(self):
        err = ("[silencedetect] silence_start: 2.0\n[silencedetect] silence_end: 9.5 | silence_duration: 7.5\n"
               "[silencedetect] silence_start: 55.0\nhistogram_0db: 120\nSummary:\n  I: -16.0 LUFS\n"
               "  True peak:\n    Peak: -0.1 dBFS\n")
        a = final_check.parse_audio(err, 60.0)
        self.assertEqual((a["silence"], a["end_silence"], a["clipped"], a["lufs"], a["true_peak"]), (7.5, 5.0, 120, -16.0, -0.1))
        self.assertEqual(final_check.parse_video("black_start:1 black_end:2.5 black_duration:1.5\nerror while decoding MB"),
                         (1.5, 1))


class ReviewSheetTest(unittest.TestCase):
    def test_every_video_gets_a_whole_sheet_a_hook_sheet_and_the_checks(self):
        import review_sheet
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp, "in"), Path(tmp, "out")
            src.mkdir()
            make(src / "short-gk.mp4", size="540x960", seconds=6)
            make(src / "long-gk.mp4", size="960x540", seconds=17)
            review_sheet.main([str(src), str(out)])
            rows = {r["video"]: r for r in json.loads((out / "review.json").read_text(encoding="utf-8"))}
            self.assertEqual(set(rows), {"short-gk.mp4", "long-gk.mp4"})
            self.assertTrue(rows["short-gk.mp4"]["short"])
            self.assertFalse(rows["long-gk.mp4"]["short"])
            for row in rows.values():
                self.assertIn(row["passed"], (True, False))
                for key in ("whole", "hook"):
                    self.assertGreater(Image.open(row[key]).width, 300)
            hook = Image.open(rows["short-gk.mp4"]["hook"]).convert("RGB")
            self.assertEqual(hook.getpixel((1, 1)), (255, 0, 0))  # overlay zones are marked


if __name__ == "__main__":
    unittest.main()
