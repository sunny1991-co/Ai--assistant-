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


if __name__ == "__main__":
    unittest.main()
