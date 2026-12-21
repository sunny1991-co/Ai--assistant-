import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_review  # noqa: E402


def clip(path, spec):
    """spec: list of (lavfi source, seconds), joined."""
    parts = []
    for i, (src, secs) in enumerate(spec):
        p = Path(path).with_name(f"part{i}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{src}{':' if '=' in src else '='}size=320x568:rate=25:duration={secs}",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        parts.append(p)
    lst = Path(path).with_name("list.txt")
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(path)],
                   check=True)
    return path


class FullReviewTest(unittest.TestCase):
    def test_every_second_on_sheets_and_frozen_black_flagged(self):
        with TemporaryDirectory() as d:
            v = clip(Path(d) / "v.mp4", [("testsrc2", 5), ("color=c=gray", 7), ("color=c=black", 2)])
            asked = []
            ok = full_review.run(v, Path(d) / "out", compare="abc123XYZ", kind="कथा", key_list=["k"],
                                 ours_fn=lambda video, keys: asked.append("ours") or {"score": "9", "summary": "x"},
                                 theirs_fn=lambda vid, keys: asked.append(vid) or {"score": 8})
            out = Path(d) / "out"
            self.assertEqual(len(list((out / "frames").glob("f*.png"))), 14)   # one picture per second
            self.assertEqual(len(list(out.glob("sheet-*.jpg"))), 2)            # 12 + 2
            data = json.loads((out / "review.json").read_text())
            self.assertTrue(any("रुकी" in f for f in data["flags"]))            # 7 s of one grey picture
            self.assertTrue(any("काला" in f for f in data["flags"]))
            self.assertFalse(ok)                                               # flags → never a machine pass
            self.assertEqual(asked, ["ours", "abc123XYZ"])
            md = (out / "review.md").read_text()
            self.assertIn("youtu.be/abc123XYZ", md)
            self.assertIn("हमारी 9.0 / 10", md)

    def test_clean_video_with_good_score_passes_and_low_score_does_not(self):
        with TemporaryDirectory() as d:
            v = clip(Path(d) / "v.mp4", [("testsrc2", 6)])
            self.assertTrue(full_review.run(v, Path(d) / "a", key_list=["k"], ours_fn=lambda *a: {"score": "8/10"}))
            self.assertFalse(full_review.run(v, Path(d) / "b", key_list=["k"], ours_fn=lambda *a: {"score": 6}))
            self.assertFalse(full_review.run(v, Path(d) / "c", key_list=[]))   # no Gemini: never a pass

    def test_prompt_asks_the_owner_questions(self):
        for k in ("picture_matches_words", "empty_or_boring", "wrong_pictures", "score"):
            self.assertIn(k, full_review.REVIEW_PROMPT)


class HoldAndPatienceTest(unittest.TestCase):
    def test_a_picture_held_over_scenes_is_flagged(self):
        held = {"short": [{"text": "एक दो तीन चार", "image": "A"}] * 3 + [{"text": "एक दो तीन चार", "image": "B"}]}
        found = full_review.holds(held, 40)                     # A: 30 s, B: 10 s
        self.assertEqual(len(found), 2)
        self.assertIn("30", found[0])
        fresh = {"short": [{"text": "एक दो", "image": f"P{i}"} for i in range(10)]}
        self.assertEqual(full_review.holds(fresh, 50), [])      # 5 s each

    def test_busy_gemini_is_tried_again(self):
        calls = []

        def fn():
            calls.append(1)
            if len(calls) < 3:
                raise RuntimeError("error 503: high demand")
            return {"score": 8}
        self.assertEqual(full_review.patient(fn, sleep=lambda s: None), {"score": 8})
        with self.assertRaises(ValueError):
            full_review.patient(lambda: (_ for _ in ()).throw(ValueError("bad")), sleep=lambda s: None)

    def test_error_is_shown_in_the_review(self):
        md, ok = full_review.markdown(10, [], [], {"error": "ApiError 503"}, {"error": "quota"}, "abc")
        self.assertIn("ApiError 503", md)
        self.assertIn("quota", md)
        self.assertFalse(ok)


class PickSimilarTest(unittest.TestCase):
    def test_highest_views_per_day_short_wins(self):
        import datetime
        now = datetime.datetime(2026, 12, 21, tzinfo=datetime.timezone.utc)
        calls = []

        def get(path, params):
            calls.append((path, params))
            return {"items": [{"id": {"videoId": x}} for x in ("old", "new", "long")]}

        def videos(ids):
            return [dict(id="old", title="a", views=100000, seconds=50, published="2026-10-22T00:00:00Z"),   # 2000/day
                    dict(id="new", title="b", views=30000, seconds=40, published="2026-12-11T00:00:00Z"),    # 3000/day
                    dict(id="long", title="c", views=900000, seconds=600, published="2026-12-20T00:00:00Z")]
        self.assertEqual(full_review.pick_similar("करमाबाई खिचड़ी", now, get, videos), ("new", "b"))
        p = calls[0][1]
        self.assertEqual((p["regionCode"], p["videoDuration"], p["order"]), ("IN", "short", "viewCount"))

    def test_query_from_title(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "youtube.txt"
            f.write_text("शीर्षक: लंबा\nShort का शीर्षक: करमाबाई की खिचड़ी: जगन्नाथ जी ने क्यों खाई? | Krishna Katha #Shorts\n",
                         encoding="utf-8")
            self.assertEqual(full_review.query_from(f), "करमाबाई की खिचड़ी जगन्नाथ जी ने क्यों खाई")


if __name__ == "__main__":
    unittest.main()
