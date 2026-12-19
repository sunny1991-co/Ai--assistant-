import datetime
import unittest

import channel_review as cr


class ChannelReview(unittest.TestCase):
    def test_summary_finds_what_works(self):
        now = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
        v = lambda t, views, sec, day: dict(id=t, channel="c", channel_id="x", title=t, views=views, likes=0, comments=0,
                                            seconds=sec, published=f"2026-12-{day}T12:30:00Z")
        items = [v("गैस सिलेंडर के नीचे छेद क्यों?", 900000, 120, 13), v("गैस सिलेंडर फटता क्यों है?", 400000, 90, 16),
                 v("November 25, 2026", 300, 50, 19)]
        s = cr.summary(items, now)
        self.assertEqual(s["top"][0]["title"], "गैस सिलेंडर के नीचे छेद क्यों?")
        self.assertEqual(s["top"][0]["views_per_day"], round(900000 / 6.4791666))
        self.assertIn("1–3 min", s["length_median_views_per_day"])
        self.assertGreater(s["question_title"][0], s["question_title"][1])
        self.assertEqual(s["best_hours_ist"][0][0], 18)          # 12:30 UTC is 18:00 IST
        self.assertIn("सिलेंडर", [w for w, _ in s["top_words"]])

    def test_report_and_durations(self):
        self.assertEqual(cr.seconds("PT2M5S"), 125)
        self.assertEqual(cr.seconds("PT1H"), 3600)
        md = cr.markdown(dict(date="2026-12-20", ours={"सच समझो": dict(error="टोकन नहीं")}, market={"सच समझो": {}}))
        self.assertIn("पढ़ नहीं पाए", md)


    def test_scorecard_compares_each_video_with_its_own_kind(self):
        import json, tempfile
        from pathlib import Path
        market = {"सच": dict(length_median_views_per_day={"≤60s": (90, 40000), "1–3 min": (60, 90000)}, question_title=(50000, 40000)),
                  "राशिफल": dict(length_median_views_per_day={"≤60s": (30, 50000)}, question_title=(1, 2))}
        with tempfile.TemporaryDirectory() as d:
            khoj = Path(d, "khoj-gas")
            khoj.mkdir()
            (khoj / "short.mp4").write_bytes(b"x")
            (khoj / "thumbnail.jpg").write_bytes(b"x")
            (khoj / "youtube.txt").write_text("शीर्षक: वह गोल छेद किसलिए बना है?\n\nविवरण:\nगैस सिलेंडर।\n\nShort का शीर्षक: वह गोल छेद किसलिए बना है?\n", encoding="utf-8")
            row = cr.score(khoj, market, length_of=lambda p: 40.0)[0]
            self.assertEqual(row["kind"], "सच")
            self.assertFalse(row["checks"]["शीर्षक हुक पहले"])            # "वह…": the thing is not named
            self.assertFalse(row["checks"]["जीतने वाली लंबाई"])           # 40 s, but 1–3 min wins today
            self.assertIsNone(row["checks"]["पहली लाइन हुक"])             # no script in the package
            self.assertFalse(row["wins"])
            rashi = Path(d, "sanatan-1")
            rashi.mkdir()
            (rashi / "short.mp4").write_bytes(b"x")
            (rashi / "thumbnail.jpg").write_bytes(b"x")
            (rashi / "youtube.txt").write_text("===== short.mp4 (thumbnail.jpg) =====\nसनातन रहस्य\nकिस राशि पर ख़ास कृपा? | आज का राशिफल\n\nविवरण\n", encoding="utf-8")
            (rashi / "script.json").write_text(json.dumps({"short": [{"text": "किस राशि पर ख़ास कृपा? आखिर तक देखिए।"}]}, ensure_ascii=False), encoding="utf-8")
            row = cr.score(rashi, market, length_of=lambda p: 170.0)[0]
            self.assertEqual(row["kind"], "राशिफल")
            self.assertTrue(row["checks"]["जीतने वाली लंबाई"])            # the owner chose 179 s for the full Rashifal
            self.assertTrue(row["wins"], row)


    def test_deep_reads_comments_and_channel_habits(self):
        from unittest.mock import patch
        now = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
        def fake(path, params, token=None, opener=None):
            if path == "commentThreads":
                return {"items": [{"snippet": {"topLevelComment": {"snippet": {"textDisplay": t, "likeCount": n}}}}
                                  for t, n in (("जय श्री राम, आँसू आ गए", 50), ("बहुत सुंदर कहानी", 9))]}
            if path == "channels":
                return {"items": [{"snippet": {"title": "Bhakti", "publishedAt": "2026-09-01T00:00:00Z"},
                                   "statistics": {"subscriberCount": "146000"},
                                   "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}
            if path == "playlistItems":
                return {"items": [{"contentDetails": {"videoId": "a"}}, {"contentDetails": {"videoId": "b"}}]}
            if path == "videos":
                return {"items": [{"id": i, "snippet": {"channelTitle": "Bhakti", "channelId": "C1", "title": i,
                                                        "publishedAt": f"2026-12-1{k}T12:30:00Z"},
                                   "statistics": {"viewCount": "1000"}, "contentDetails": {"duration": d}}
                                  for k, (i, d) in enumerate((("a", "PT2M5S"), ("b", "PT12M")), start=8)]}
            raise AssertionError(path)
        with patch.object(cr, "get", side_effect=fake):
            d = cr.deep({"top": [{"id": "v1", "title": "कृपा", "channel_id": "C1", "channel": "Bhakti"}]}, now)
        self.assertEqual(d["comments"][0]["comments"][0]["likes"], 50)            # most liked first
        h = d["habits"][0]
        self.assertEqual((h["subscribers"], h["uploads_7d"], h["shorts_7d"], h["long_7d"]), (146000, 2, 1, 1))
        self.assertEqual(h["hours_ist"][0], 18)
        md = cr.markdown(dict(date="2026-12-20", ours={}, market={"कथा": dict(side="भजन और भाग्य", deep=d)}))
        self.assertIn("आँसू आ गए", md)
        self.assertIn("146000 subs", md)


    def test_watchlist_keeps_only_a_few_top_channels(self):
        market = {"सच": {"top": [dict(channel_id=f"C{i}", channel=f"c{i}") for i in range(20)]},
                  "भजन": {"top": [dict(channel_id="C1", channel="c1"), dict(channel_id="B1", channel="b1")]}}
        old = {"K1": dict(kind="भजन", title="k", added="2026-12-01", last_seen="2026-12-18")}
        w = cr.watchlist_update(old, market, "2026-12-20")
        self.assertEqual([c for c, x in w.items() if x["kind"] == "सच"], ["C0", "C1", "C2", "C3", "C4"])   # top 5 only
        self.assertEqual([c for c, x in w.items() if x["kind"] == "भजन"], ["B1", "K1"])   # C1 counted once; old one kept
        self.assertEqual(w["K1"]["last_seen"], "2026-12-18")
        self.assertLessEqual(len(w), cr.WATCH_PER_KIND * len(cr.QUERIES))

    def test_one_rotating_search_and_cheap_following(self):
        from unittest.mock import patch
        now = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
        qs = ["a", "b", "c"]
        self.assertNotEqual(cr.todays_query(qs, now), cr.todays_query(qs, now + datetime.timedelta(days=1)))
        def fake(path, params, token=None, opener=None):
            cr.UNITS[path] += 100 if path == "search" else 1
            if path == "channels":
                return {"items": [{"snippet": {"title": "X", "publishedAt": "2026-01-01T00:00:00Z"},
                                   "statistics": {"subscriberCount": "3000"},
                                   "contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]}
            if path == "playlistItems":
                return {"items": [{"contentDetails": {"videoId": i}} for i in "abc"]}
            if path == "videos":
                views = {"a": 900000, "b": 1000, "c": 1200}
                return {"items": [{"id": i, "snippet": {"channelTitle": "X", "channelId": "C", "title": i,
                                                        "publishedAt": "2026-12-18T12:00:00Z" if i == "a" else "2026-11-01T12:00:00Z"},
                                   "statistics": {"viewCount": str(n)}, "contentDetails": {"duration": "PT50S"}}
                                  for i, n in views.items()]}
            raise AssertionError(path)
        cr.UNITS.clear()
        with patch.object(cr, "get", side_effect=fake):
            vids = cr.channel_uploads("C", now)
        self.assertEqual([v["id"] for v in vids], ["a"])         # only the last 7 days
        self.assertEqual(vids[0]["breakout"], 750.0)              # 900000 ÷ usual 1200
        self.assertEqual(sum(cr.UNITS.values()), 3)               # 3 units per followed channel


if __name__ == "__main__":
    unittest.main()
