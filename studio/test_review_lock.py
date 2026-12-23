import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_lock as lock  # noqa: E402
import youtube_upload  # noqa: E402

GOOD = {"checks": {k: True for k in lock.CHECKS}, "compared_with": "g6wsToWj0Xg", "video_id": "PCLk3OqbgJ0"}


class ReviewLockTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.video = Path(self.dir.name) / "short.mp4"
        self.video.write_bytes(b"video")
        self.good = dict(GOOD, sha256=lock.sha(self.video))

    def test_every_check_must_be_yes(self):
        for k in lock.CHECKS:
            with self.assertRaises(lock.NotReviewed):
                lock.write(self.video, dict(self.good, checks=dict(GOOD["checks"], **{k: False})))
        with self.assertRaises(lock.NotReviewed):
            lock.write(self.video, dict(self.good, compared_with=""))

    def test_only_the_reviewed_file_and_upload_pass(self):
        with self.assertRaises(lock.NotReviewed):
            lock.require(self.video)
        with patch.dict(os.environ, {"PASSES": json.dumps({"short.mp4": self.good})}):
            lock.main(["passes", self.dir.name])
        lock.require(self.video, "PCLk3OqbgJ0")
        with self.assertRaises(lock.NotReviewed):
            lock.require(self.video, "AAAAAAAAAAA")
        self.video.write_bytes(b"changed")
        with self.assertRaises(lock.NotReviewed):
            lock.write(self.video, self.good)
        with self.assertRaises(lock.NotReviewed):
            lock.require(self.video)

    def test_a_video_is_made_three_times_a_day_at_most(self):
        tags = []

        def gh(path, data=None, method=None):
            if data:
                tags.append(data["ref"])
                return None
            return [t for t in tags if t.startswith("refs/tags/" + path.split("tags/", 1)[1])]
        with patch.dict(os.environ, {"GITHUB_SHA": "x"}):
            self.assertEqual([lock.attempt("hanuman-short", gh=gh, day="2026-12-24") for _ in range(4)], [1, 2, 3, None])
            self.assertEqual(lock.attempt("khoj-x", gh=gh, day="2026-12-24"), 1)

    def test_youtube_refuses_public_without_a_pass(self):
        with patch.object(youtube_upload, "access_token", return_value="t"), \
                patch.object(youtube_upload, "publish_public") as pp:
            with patch.dict(os.environ, {"REVIEW_VIDEO": str(self.video)}):
                with self.assertRaises(lock.NotReviewed):
                    youtube_upload.main(["--privacy", "PCLk3OqbgJ0", "public"])
                pp.assert_not_called()
                lock.write(self.video, self.good)
                youtube_upload.main(["--privacy", "PCLk3OqbgJ0", "public"])
            pp.assert_called_once_with("t", "PCLk3OqbgJ0", "public")
            with patch.dict(os.environ, {"REVIEW_VIDEO": ""}), self.assertRaises(lock.NotReviewed):
                youtube_upload.main(["--privacy", "PCLk3OqbgJ0", "public"])

    def test_a_public_upload_needs_the_pass_before_anything_is_sent(self):
        out = self.video.parent
        (out / "youtube.txt").write_text("x", encoding="utf-8")
        (out / "final-check.json").write_text(json.dumps({"ok": True}), encoding="utf-8")
        with patch.dict(os.environ, {"YOUTUBE_PRIVACY_STATUS": "public", "YOUTUBE_VIDEO_FILE": "short.mp4"}), \
                patch.object(youtube_upload, "upload_video") as up, self.assertRaises(lock.NotReviewed):
            youtube_upload.main([str(out)])
        up.assert_not_called()


if __name__ == "__main__":
    unittest.main()
