import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_videos  # noqa: E402
import video_watch  # noqa: E402


class CompareTest(unittest.TestCase):
    def test_both_videos_are_watched_and_written_side_by_side(self):
        sent = []

        def post(url, body, headers, timeout):
            sent.append(body)
            if "key=one" in url:
                raise RuntimeError("429")
            return {"candidates": [{"content": {"parts": [{"text": '{"score_theirs": 8, "score_ours": 6, '
                    '"points": [{"what": "hook", "theirs": "सवाल", "ours": "शीर्षक", "better": "theirs"}], '
                    '"copy_this": ["पहले सेकंड में सवाल"], "keep_this": ["टाइमर"]}'}]}}]}
        old = video_watch.models_for
        video_watch.models_for = lambda k: ["m"]
        try:
            with tempfile.TemporaryDirectory() as d:
                out = Path(d, "c.md")
                compare_videos.main(out, ["OURS:THEIRS:Short"], keys=["one", "two"], post=post, gap=0)
                text = out.read_text()
        finally:
            video_watch.models_for = old
        uris = [p["file_data"]["file_uri"] for p in sent[-1]["contents"][0]["parts"] if "file_data" in p]
        self.assertEqual(uris, ["https://www.youtube.com/watch?v=THEIRS", "https://www.youtube.com/watch?v=OURS"])
        self.assertIn("उनकी 8/10 · हमारी 6/10", text)
        self.assertIn("| hook | सवाल | शीर्षक | theirs |", text)
        self.assertIn("- पहले सेकंड में सवाल", text)


if __name__ == "__main__":
    unittest.main()
