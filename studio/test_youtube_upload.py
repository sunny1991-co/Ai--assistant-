import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import youtube_upload

RASHIFAL = """===== short.mp4 (thumbnail.jpg) =====
सनातन रहस्य
आज किसकी चमकेगी किस्मत? | 20 दिसंबर का राशिफल

Short का शीर्षक: आज किसकी चमकेगी किस्मत? #Shorts

विवरण पाठ

#राशिफल #Rashifal

टैग: राशिफल, rashifal

पिन करने वाला कमेंट: 🙏 आपकी राशि कौन-सी है?

अपलोड का सुझाव: सुबह 5:30–6:30 (IST)

अपलोड करते समय: YouTube Studio में 'Altered or synthetic content' पर 'हाँ' चुनें।

===== lucky.mp4 (thumbnail-lucky.jpg) =====
सनातन रहस्य
आज की 3 भाग्यशाली राशियाँ | 20 दिसंबर

Short का शीर्षक: आज की 3 भाग्यशाली राशियाँ

भाग्यशाली विवरण

टैग: lucky
"""

KHOJ = """शीर्षक: क्या सच में गैस सिलेंडर की भी एक्सपायरी होती है?

विवरण:
सिलेंडर पर लिखे कोड का मतलब।

जानकारी के स्रोत:
• Indian Oil https://iocl.com

#सचसमझो #SachSamjho

टैग: गैस सिलेंडर, एक्सपायरी

Short का शीर्षक: सिलेंडर की एक्सपायरी कैसे देखें? #Shorts

अपलोड के बाद: Short की Related video में इसी विषय की लंबी वीडियो चुनें।
"""

FESTIVAL = """===== long.mp4 (thumbnail.jpg) =====
गीता जयंती क्यों मनाई जाती है?

गीता जयंती का महत्व।

Tags: गीता, जयंती

===== short.mp4 (short-cover.jpg) =====
गीता जयंती का एक रहस्य #shorts

गीता जयंती का महत्व।
"""


class MetadataTests(unittest.TestCase):
    def test_rashifal_short_uses_short_title_and_clean_description(self):
        m = youtube_upload.parse_metadata(RASHIFAL, "short.mp4")
        self.assertEqual(m["title"], "आज किसकी चमकेगी किस्मत? #Shorts")
        self.assertEqual(m["thumbnail"], "thumbnail.jpg")
        self.assertEqual(m["comment"], "🙏 आपकी राशि कौन-सी है?")
        self.assertTrue(m["description"].startswith("🙏 आपकी राशि कौन-सी है?"))
        for internal in ("Short का शीर्षक", "पिन करने वाला", "अपलोड", "भाग्यशाली विवरण"):
            self.assertNotIn(internal, m["description"])
        self.assertEqual(m["tags"], ["राशिफल", "rashifal"])

    def test_lucky_short_reads_its_own_block_and_thumbnail(self):
        m = youtube_upload.parse_metadata(RASHIFAL, "lucky.mp4")
        self.assertEqual(m["title"], "आज की 3 भाग्यशाली राशियाँ #Shorts")
        self.assertEqual(m["thumbnail"], "thumbnail-lucky.jpg")
        self.assertIn("भाग्यशाली विवरण", m["description"])
        self.assertEqual(m["tags"], ["lucky"])

    def test_sach_samjho_labelled_text(self):
        long = youtube_upload.parse_metadata(KHOJ, "long.mp4")
        self.assertEqual(long["title"], "क्या सच में गैस सिलेंडर की भी एक्सपायरी होती है?")
        self.assertIn("iocl.com", long["description"])
        self.assertNotIn("विवरण:", long["description"])
        self.assertEqual(long["tags"], ["गैस सिलेंडर", "एक्सपायरी"])
        short = youtube_upload.parse_metadata(KHOJ, "short.mp4")
        self.assertEqual(short["title"], "सिलेंडर की एक्सपायरी कैसे देखें? #Shorts")

    def test_festival_blocks_start_with_the_title(self):
        long = youtube_upload.parse_metadata(FESTIVAL, "long.mp4")
        self.assertEqual(long["title"], "गीता जयंती क्यों मनाई जाती है?")
        self.assertEqual(long["tags"], ["गीता", "जयंती"])
        short = youtube_upload.parse_metadata(FESTIVAL, "short.mp4")
        self.assertEqual(short["title"], "गीता जयंती का एक रहस्य #Shorts")
        self.assertEqual(short["thumbnail"], "short-cover.jpg")

    def test_katha_long_video_block_extracts_episode_title_and_description(self):
        raw = """===== long.mp4 (thumbnail.jpg) =====
भक्ति और भाग्य
रामचरितमानस: सुंदरकांड — भाग 001

हनुमान जी की भक्ति और सुंदरकांड का पाठ।
#रामकथा

टैग: राम कथा, सुंदरकांड
अपलोड करते समय: AI disclosure
"""
        m = youtube_upload.parse_metadata(raw, "long.mp4")
        self.assertEqual(m["title"], "रामचरितमानस: सुंदरकांड — भाग 001")
        self.assertIn("हनुमान जी की भक्ति", m["description"])
        self.assertEqual(m["tags"], ["राम कथा", "सुंदरकांड"])

    def test_music_metadata_uses_first_line_as_title(self):
        raw = "भोले की महिमा | नया भजन | शिव\n\n[Chorus]\nहर हर महादेव\n\nAI से बनाया गया।\n"
        m = youtube_upload.parse_metadata(raw, "long.mp4")
        self.assertEqual(m["title"], "भोले की महिमा | नया भजन | शिव")
        self.assertIn("[Chorus]", m["description"])
        self.assertEqual(m["tags"], [])
        short = youtube_upload.parse_metadata(raw, "short.mp4")       # the 55 s Bhajan Short (19 Dec)
        self.assertEqual(short["title"], "भोले की महिमा | नया भजन | शिव #Shorts")

    def test_unexpected_metadata_is_rejected(self):
        with self.assertRaises(ValueError):
            youtube_upload.parse_metadata("खाली विवरण")


class UploadTests(unittest.TestCase):
    def test_upload_marks_synthetic_content_and_not_for_kids(self):
        sent = {}

        def fake(url, data=None, headers=None, method=None, timeout=90):
            sent["body"] = json.loads(data)
            raise RuntimeError("stop")
        with tempfile.TemporaryDirectory() as d:
            video = Path(d) / "short.mp4"
            video.write_bytes(b"x")
            with patch.object(youtube_upload, "request", side_effect=fake), self.assertRaises(RuntimeError):
                youtube_upload.upload_video("t", video, "शीर्षक", "विवरण", [], "public")
        self.assertIs(sent["body"]["status"]["containsSyntheticMedia"], True)
        self.assertIs(sent["body"]["status"]["selfDeclaredMadeForKids"], False)
        self.assertEqual(sent["body"]["status"]["privacyStatus"], "private")

    def test_thumbnail_failure_still_publishes_and_posts_comment(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "short.mp4").write_bytes(b"video")
            (out / "youtube.txt").write_text(RASHIFAL, encoding="utf-8")
            (out / "final-check.json").write_text('{"ok": true}', encoding="utf-8")
            Image.new("RGB", (1080, 1920)).save(out / "thumbnail.jpg")
            with patch.dict("os.environ", {"YOUTUBE_PRIVACY_STATUS": "public", "YOUTUBE_VIDEO_FILE": "short.mp4"}), \
                    patch.object(youtube_upload.review_lock, "require"), \
                    patch.object(youtube_upload, "reserve_slot", return_value="yt-quota/x/1"), \
                    patch.object(youtube_upload, "access_token", return_value="t"), \
                    patch.object(youtube_upload, "unique_title", side_effect=lambda t, x: x), \
                    patch.object(youtube_upload, "upload_video", return_value={"id": "v1", "snippet": {"channelId": "c1"}}), \
                    patch.object(youtube_upload, "set_thumbnail", side_effect=RuntimeError("HTTP 403")), \
                    patch.object(youtube_upload, "publish_public") as pub, \
                    patch.object(youtube_upload, "post_comment") as com:
                youtube_upload.main([str(out)])
            record = json.loads((out / "youtube-upload-result.json").read_text(encoding="utf-8"))
        pub.assert_called_once_with("t", "v1")
        com.assert_called_once_with("t", "c1", "v1", "🙏 आपकी राशि कौन-सी है?")
        self.assertEqual(record["privacy_status"], "public")
        self.assertFalse(record["thumbnail_uploaded"])
        self.assertIn("403", record["thumbnail_error"])

    def test_thumbnail_goes_to_the_media_upload_address(self):
        # The plain /youtube/v3 address drops the image ("mediaBodyRequired", 20 Dec test).
        sent = {}

        class R:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b"{}"

        def fake(url, data=None, headers=None, method=None, timeout=90):
            sent.update(url=url, data=data, headers=headers)
            return R()

        with tempfile.TemporaryDirectory() as d:
            thumb = Path(d) / "thumbnail.jpg"
            thumb.write_bytes(b"jpegdata")
            with patch.object(youtube_upload, "request", side_effect=fake):
                self.assertTrue(youtube_upload.set_thumbnail("t", "v1", thumb))
        self.assertTrue(sent["url"].startswith("https://www.googleapis.com/upload/youtube/v3/thumbnails/set?"))
        self.assertIn("videoId=v1", sent["url"])
        self.assertEqual(sent["data"], b"jpegdata")
        self.assertEqual(sent["headers"]["Content-Type"], "image/jpeg")

    def test_title_already_on_channel_gets_a_new_ending(self):
        class R:
            def __init__(self, payload):
                self.payload = payload

            def read(self):
                return json.dumps(self.payload).encode()
        replies = [R({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]}),
                   R({"items": [{"snippet": {"title": "आज का राशिफल"}}, {"snippet": {"title": "आज का राशिफल (भाग 2)"}}]})]
        with patch.object(youtube_upload, "request", side_effect=lambda *a, **k: replies.pop(0)):
            self.assertEqual(youtube_upload.unique_title("t", "आज का राशिफल"), "आज का राशिफल (भाग 3)")


class DailyCapTests(unittest.TestCase):
    """Owner (20 Dec): daily uploads, within the one Google project's 10,000 units a day."""
    def fake(self, existing):
        refs, calls = list(existing), []

        def gh(path, data=None, method=None):
            calls.append((path, method))
            if data:
                refs.append(data["ref"])
            elif method == "DELETE":
                refs.remove("refs/" + path.split("git/refs/", 1)[1])
            else:
                return [{"ref": r} for r in refs]
        return gh, refs, calls

    def test_a_free_slot_is_kept(self):
        gh, refs, _ = self.fake(["refs/tags/yt-quota/2026-12-20/a"] * 4)
        with patch.dict("os.environ", {"GITHUB_SHA": "abc"}):
            name = youtube_upload.reserve_slot("short.mp4", cap=5, gh=gh, day="2026-12-20")
        self.assertTrue(name.startswith("yt-quota/2026-12-20/"))
        self.assertEqual(len(refs), 5)

    def test_a_channel_in_its_own_google_project_counts_apart(self):
        gh, refs, calls = self.fake([])
        with patch.dict("os.environ", {"GITHUB_SHA": "abc", "YOUTUBE_QUOTA_POOL": "examadda"}):
            name = youtube_upload.reserve_slot("short.mp4", cap=5, gh=gh, day="2026-12-20")
        self.assertTrue(name.startswith("yt-quota/examadda/2026-12-20/"))
        self.assertIn(("git/matching-refs/tags/yt-quota/examadda/2026-12-20/", None), calls)

    def test_a_full_day_gives_the_slot_back_and_skips_the_upload(self):
        gh, refs, calls = self.fake(["refs/tags/yt-quota/2026-12-20/a"] * 5)
        with patch.dict("os.environ", {"GITHUB_SHA": "abc"}):
            self.assertIsNone(youtube_upload.reserve_slot("short.mp4", cap=5, gh=gh, day="2026-12-20"))
        self.assertEqual(len(refs), 5)
        self.assertEqual(calls[-1][1], "DELETE")

    def test_main_does_not_upload_when_the_day_is_full(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "short.mp4").write_bytes(b"video")
            (out / "youtube.txt").write_text(RASHIFAL, encoding="utf-8")
            (out / "final-check.json").write_text('{"ok": true}', encoding="utf-8")
            with patch.dict("os.environ", {"YOUTUBE_DAILY_CAP": "5", "YOUTUBE_VIDEO_FILE": "short.mp4"}), \
                    patch.object(youtube_upload, "reserve_slot", return_value=None), \
                    patch.object(youtube_upload, "upload_video") as up:
                youtube_upload.main([str(out)])
        up.assert_not_called()

    def test_the_day_is_the_pacific_quota_day(self):
        from datetime import datetime, timezone
        # 20 Dec 07:00 UTC is still 19 Dec in California (quota resets at 13:30 IST)
        self.assertEqual(youtube_upload.pacific_day(datetime(2026, 12, 20, 7, 0, tzinfo=timezone.utc)), "2026-12-19")


class PublishKeepsAiLabelTest(unittest.TestCase):
    def test_making_public_sends_the_ai_label_again(self):
        """videos.update replaces the whole status: the AI disclosure must be sent with the new privacy."""
        sent = {}

        class R:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b'{"status": {"privacyStatus": "public"}}'

        def fake(url, data=None, headers=None, method=None, timeout=90):
            sent.update(json.loads(data))
            return R()
        with patch.object(youtube_upload, "request", side_effect=fake):
            youtube_upload.publish_public("t", "v1")
        self.assertEqual(sent["status"], {"privacyStatus": "public", "containsSyntheticMedia": True,
                                          "selfDeclaredMadeForKids": False})


class PrivacyTests(unittest.TestCase):
    def test_public_video_is_uploaded_private_first(self):
        self.assertEqual(youtube_upload.initial_privacy("public"), "private")

    def test_unlisted_stays_unlisted(self):
        self.assertEqual(youtube_upload.initial_privacy("unlisted"), "unlisted")

    def test_private_stays_private(self):
        self.assertEqual(youtube_upload.initial_privacy("private"), "private")

    def test_invalid_privacy_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "privacy"):
            youtube_upload.initial_privacy("friends")



class ThumbnailOnlyTests(unittest.TestCase):
    def test_sets_thumbnail_of_earlier_video(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            img = Path(d) / "thumbnail.jpg"
            Image.new("RGB", (1280, 720), "red").save(img)
            with patch.object(youtube_upload, "access_token", return_value="t"), \
                 patch.object(youtube_upload, "set_thumbnail", return_value=True) as st:
                self.assertEqual(youtube_upload.main(["--thumbnail", "wRfQK1kIBZk", str(img)]), 0)
            st.assert_called_once()
            self.assertEqual(st.call_args[0][1], "wRfQK1kIBZk")

    def test_rejects_bad_video_id(self):
        with self.assertRaises(ValueError):
            youtube_upload.thumbnail_only("bad id", "x.jpg")

class PrivacyCommandTests(unittest.TestCase):
    def test_sets_private_with_the_ai_label(self):
        with patch.object(youtube_upload, "access_token", return_value="t"), \
             patch.object(youtube_upload, "publish_public") as pp:
            self.assertEqual(youtube_upload.main(["--privacy", "PCLk3OqbgJ0", "private"]), 0)
        pp.assert_called_once_with("t", "PCLk3OqbgJ0", "private")

    def test_rejects_bad_input(self):
        for argv in (["--privacy", "bad id", "private"], ["--privacy", "PCLk3OqbgJ0", "unlisted"]):
            with self.assertRaises(ValueError):
                youtube_upload.main(argv)


class PublishAtTest(unittest.TestCase):
    def test_a_future_time_is_kept_a_past_one_is_not(self):
        from datetime import datetime, timedelta, timezone
        soon = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with patch.dict(os.environ, {"YOUTUBE_PUBLISH_AT": soon}):
            self.assertEqual(youtube_upload.publish_at(), soon)
        with patch.dict(os.environ, {"YOUTUBE_PUBLISH_AT": "2020-01-01T00:00:00Z"}):
            self.assertEqual(youtube_upload.publish_at(), "")
        with patch.dict(os.environ, {"YOUTUBE_PUBLISH_AT": ""}):
            self.assertEqual(youtube_upload.publish_at(), "")


if __name__ == "__main__":
    unittest.main()
