import os, sys, unittest, unittest.mock

sys.path.insert(0, os.path.dirname(__file__))
import examadda_channel as ch


class ChannelTest(unittest.TestCase):
    def test_every_video_kind_has_its_playlist(self):
        self.assertIn("करंट अफेयर्स", ch.playlist_for("short-ca.mp4"))
        self.assertEqual(ch.playlist_for("short-ca-2.mp4"), ch.playlist_for("long-ca-month.mp4"))
        self.assertIn("Maths", ch.playlist_for("short-math.mp4"))
        self.assertIn("मैराथन", ch.playlist_for("long-marathon.mp4"))
        self.assertIn("रोज़", ch.playlist_for("long-day.mp4"))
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


if __name__ == "__main__":
    unittest.main()
