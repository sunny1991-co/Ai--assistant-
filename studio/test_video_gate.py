import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video_gate  # noqa: E402

GOOD = dict(voice_ok=True, picture_ok=True, answers_ok=True, score=8.5, as_good_as_winners=True, will_it_work=True)


class GateTest(unittest.TestCase):
    def test_all_four_and_score_eight(self):
        self.assertTrue(video_gate.passed(GOOD))
        for k in ("voice_ok", "picture_ok", "as_good_as_winners", "will_it_work", "answers_ok"):
            self.assertFalse(video_gate.passed(dict(GOOD, **{k: False})), k)
        self.assertFalse(video_gate.passed(dict(GOOD, score=7.9)))

    def test_run_writes_gate_and_review(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("short-gk.mp4", "long-math.mp4", "short-ca.mp4"):
                Path(d, n).write_bytes(b"x")
            md = Path(d, "review.md")
            answers = {"short-gk.mp4": GOOD, "long-math.mp4": dict(GOOD, voice_ok=False, voice_note="0:12 कटा शब्द")}

            def watch(video, kind):
                if video.name not in answers:
                    raise RuntimeError("503")
                return answers[video.name]
            r = video_gate.run(d, md, key_list=[], watch_file=watch, gap=0)
            self.assertEqual({k: v["passed"] for k, v in r.items()},
                             {"long-math.mp4": False, "short-ca.mp4": False, "short-gk.mp4": True})
            self.assertEqual(json.loads(Path(d, "gate.json").read_text())["short-gk.mp4"]["score"], 8.5)
            text = md.read_text()
            self.assertIn("✅ short-gk.mp4", text)
            self.assertIn("0:12 कटा शब्द", text)
            self.assertIn("पब्लिक नहीं होगी", text)


    def test_every_key_is_tried(self):
        import video_watch
        tried = []
        old = (video_watch.upload, video_watch.ask, video_watch.forget, video_watch.models_for)
        try:
            video_watch.upload = lambda v, k: {"uri": k, "name": k}
            video_watch.models_for = lambda k: ["m"]
            video_watch.forget = lambda f, k: None

            def ask(part, keys, models=None, prompt=None):
                tried.append(keys[0])
                if keys[0] == "one":
                    raise RuntimeError("Gemini quota/key: 429")
                return GOOD
            video_watch.ask = ask
            self.assertEqual(video_gate.judge(Path("short-x.mp4"), ["one", "two"]), GOOD)
            self.assertEqual(tried, ["one", "two"])
        finally:
            video_watch.upload, video_watch.ask, video_watch.forget, video_watch.models_for = old


if __name__ == "__main__":
    unittest.main()
