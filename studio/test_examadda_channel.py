import json, os, sys, unittest, unittest.mock

sys.path.insert(0, os.path.dirname(__file__))
import examadda_channel as ch


class ChannelTest(unittest.TestCase):
    def test_every_video_kind_has_its_playlist(self):
        self.assertIn("करंट अफेयर्स", ch.playlist_for("short-ca.mp4"))
        self.assertEqual(ch.playlist_for("short-ca-2.mp4"), ch.playlist_for("long-ca-month.mp4"))
        self.assertIn("Maths", ch.playlist_for("short-math.mp4"))
        self.assertIn("मैराथन", ch.playlist_for("long-marathon.mp4"))
        self.assertIn("रोज़", ch.playlist_for("long-day.mp4"))
        self.assertEqual(ch.playlist_for("long-math.mp4"), ch.playlist_for("short-math.mp4"))   # a class joins its Shorts
        self.assertEqual(ch.playlist_for("long-gk.mp4"), ch.playlist_for("short-gk.mp4"))
        self.assertIsNone(ch.playlist_for("thumb.jpg"))

    def test_channel_text_comes_from_the_channel_page(self):
        desc, keys = ch.channel_text()
        self.assertTrue(desc.startswith("Exam Adda"))
        self.assertLessEqual(len(desc), 1000)
        self.assertIn('"SSC GK"', keys)
        self.assertNotIn("##", desc)

    def test_report_shows_growth_since_the_last_day(self):
        import datetime as dt, tempfile
        stats = {"statistics": {"subscriberCount": "12", "viewCount": "900", "videoCount": "5"},
                 "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}
        video = {"id": "v1", "snippet": {"title": "करंट अफेयर्स | Current Affairs"}, "statistics": {"viewCount": "7"}}
        fake = lambda token, path: ({"items": [stats]} if path.startswith("channels") else
                                    {"items": [{"contentDetails": {"videoId": "v1"}}]} if path.startswith("playlistItems")
                                    else {"items": [video]})
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(ch, "api", fake):
            csv = os.path.join(d, "s.csv")
            open(csv, "w").write("date,subscribers,views,videos\n2026-12-19,2,100,1\n")
            text = ch.report("t", "C", csv)
            ch.report("t", "C", csv)                      # a second run the same day keeps one row
            self.assertIn("सब्सक्राइबर **+10**", text)
            self.assertIn("व्यूज़ **+800**", text)
            self.assertIn("| [करंट अफेयर्स · Current Affairs](https://youtu.be/v1) | 7 |", text)   # a | would split the table
            rows = open(csv).read().split()
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[-1], f"{dt.date.today()},12,900,5")

    def test_an_earlier_upload_gets_its_own_thumbnail(self):
        import tempfile
        from pathlib import Path
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            for name in ("thumbnail-ca.jpg", "thumbnail-long-day.jpg"):
                Image.new("RGB", (1280, 720), "red").save(Path(d, name))
            set_ = unittest.mock.Mock(return_value=True)
            with unittest.mock.patch.object(ch.youtube_upload, "set_thumbnail", set_), \
                 unittest.mock.patch.object(ch.youtube_upload, "parse_metadata",
                                            lambda text, f: {"thumbnail": "thumbnail-long-day.jpg" if f.startswith("long")
                                                             else "thumbnail-ca.jpg"}):
                Path(d, "youtube.txt").write_text("x", encoding="utf-8")
                self.assertEqual(ch.thumbnail_file(d, "long-day.mp4").name, "thumbnail-long-day.jpg")
                self.assertEqual(ch.thumbs("t", d, [("short-ca.mp4", "v1"), ("long-day.mp4", "v2")]), 0)
            self.assertEqual([c.args[1] for c in set_.call_args_list], ["v1", "v2"])

    def test_a_missing_thumbnail_counts_as_a_failure(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(ch.thumbs("t", d, [("short-ca.mp4", "v1")]), 1)

    def test_the_topic_class_goes_up_at_the_evening_study_hour(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for f in ("short-ca.mp4", "short-ca-1.mp4", "short-math.mp4", "short-top30.mp4", "long-math.mp4",
                      "long-gk.mp4", "long-science.mp4"):
                open(os.path.join(d, f), "w").close()
            order = ch.plan("2026-12-21", d)
            got = dict(order)
        self.assertEqual([f for f, _ in order][:4], ["short-ca.mp4", "long-gk.mp4", "long-math.mp4", "long-science.mp4"])
        self.assertEqual(sorted(got[f] for f in ("long-gk.mp4", "long-math.mp4", "long-science.mp4")),
                         ["2026-12-21T06:30:00Z", "2026-12-21T10:30:00Z", "2026-12-21T15:30:00Z"])   # 12:00, 16:00, 21:00
        self.assertEqual(got["short-math.mp4"], "2026-12-21T12:30:00Z")     # 18:00 IST
        self.assertEqual(got["short-ca.mp4"], "2026-12-21T01:30:00Z")       # 07:00 IST
        self.assertNotIn("short-ca-1.mp4", got)

    def test_research_lists_the_most_watched_per_day(self):
        import tempfile, datetime as dt
        old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def fake(token, path):
            if path.startswith("search"):
                return {"items": [{"id": {"videoId": "a"}}, {"id": {"videoId": "b"}}]}
            if path.startswith("videos"):
                return {"items": [
                    {"id": "a", "snippet": {"title": "GK | Short", "channelId": "C", "publishedAt": old},
                     "statistics": {"viewCount": "1000"}, "contentDetails": {"duration": "PT45S"}},
                    {"id": "b", "snippet": {"title": "Long class", "channelId": "C", "publishedAt": old,
                                            "description": "Aaj ki class\n0:00 Intro\n2:15 - Topic samjhiye\n1:02:00 Questions"},
                     "statistics": {"viewCount": "50000"}, "contentDetails": {"duration": "PT1H2M3S"}}]}
            return {"items": [{"id": "C", "snippet": {"title": "Other"}, "statistics": {"subscriberCount": "900"}}]}
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(ch, "api", fake):
            rows = ch.research("t", os.path.join(d, "c.md"), queries=("x", "y"))
            md = open(os.path.join(d, "c.md"), encoding="utf-8").read()
            listed = json.load(open(os.path.join(d, "c.json"), encoding="utf-8"))
        self.assertEqual([r["id"] for r in listed], ["b", "a"])
        self.assertEqual(len(rows), 2)                     # a video found by two queries counts once
        self.assertEqual(ch.duration_seconds("PT1H2M3S"), 3723)
        self.assertIn("## Shorts (≤ 3 min): 1 videos", md)
        self.assertIn("| 5,000 | 50,000 | 62:03 | Other (900) |", md)
        self.assertIn("GK · Short", md)
        self.assertIn("chapters: Intro → Topic samjhiye → Questions", md)
        self.assertIn("## Channels like ours (under 200,000 subscribers): 2 videos", md)
        self.assertTrue(md.index("| 5,000 | 62:03 |") < md.index("| 100 | 0:45 |"))

    def test_watch_notes_each_video_and_survives_one_that_fails(self):
        import tempfile

        def ask(vid):
            if vid == "bad":
                raise RuntimeError("private")
            return "- आवाज़: female, fast"
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "w.md")
            ch.watch(["good", "bad"], out, ask=ask)
            md = open(out, encoding="utf-8").read()
            self.assertIn("## https://youtu.be/good\n\n- आवाज़: female, fast", md)
            self.assertIn("(not watched: RuntimeError: private)", md)
            ch.watch(["bad"], out, ask=lambda vid: "- आवाज़: male, slow")     # watched again: only that one changes
            md = open(out, encoding="utf-8").read()
        self.assertIn("- आवाज़: female, fast", md)
        self.assertIn("## https://youtu.be/bad\n\n- आवाज़: male, slow", md)
        self.assertNotIn("not watched", md)
        self.assertIn("स्क्रीनप्ले", ch.WATCH)
        import writer
        err = writer.ApiError('{"error": {"details": [{"violations": [{"quotaId": '
                              '"GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}, {"retryDelay": "51s"}]}}', 429)
        # the log names the limit that was hit (per minute or per day)
        with unittest.mock.patch.object(writer, "_gemini_keys", lambda k: ["k"]), \
             unittest.mock.patch.object(writer, "_post", side_effect=err), \
             unittest.mock.patch.object(ch.time, "sleep", lambda s: None):
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "w.md")
                ch.watch(["v"], out)
                md = open(out, encoding="utf-8").read()
        self.assertIn("PerDay", md)
        self.assertIn("retry in 51s", md)
        self.assertIn("Do not reproduce", ch.WATCH)

    def test_hide_makes_failed_videos_private(self):
        pub = unittest.mock.Mock()
        with unittest.mock.patch.object(ch, "channel_token", return_value=("t", "c")), \
             unittest.mock.patch.object(ch, "api", lambda t, path: {"items": [{}]} if "AAA" in path or "BBB" in path
                                        else {"items": []}), \
             unittest.mock.patch.object(ch.youtube_upload, "publish_public", pub):
            self.assertEqual(ch.main(["hide", "AAA", "GONE", "BBB"]), 0)
        self.assertEqual(pub.call_args_list, [unittest.mock.call("t", "AAA", "private"),
                                              unittest.mock.call("t", "BBB", "private")])


if __name__ == "__main__":
    unittest.main()
