import unittest

import niche_scan as ns


def vid(i, vpd, subs, br, sec=40):
    return dict(id=i, title=i, channel="c" + i, views_per_day=vpd, subscribers=subs, breakout=br, seconds=sec)


class NicheScan(unittest.TestCase):
    def test_breakout_is_views_over_usual(self):
        self.assertEqual(ns.breakout(500_000, 10_000), 50.0)
        self.assertEqual(ns.breakout(100, 0), 100.0)        # a brand-new channel never divides by zero

    def test_small_channels_breaking_out_rank_first(self):
        open_niche = ns.judge("घर की सुरक्षा", [vid("a", 90_000, 4_000, 30), vid("b", 20_000, 12_000, 8),
                                                vid("c", 50_000, 2_000_000, 1.2)], 3)
        closed = ns.judge("Science facts (EN)", [vid("d", 400_000, 9_000_000, 1.5), vid("e", 300_000, 5_000_000, 2)], 2)
        self.assertEqual(open_niche["small_breakouts"], 2)
        self.assertEqual(closed["small_breakouts"], 0)
        self.assertGreater(open_niche["score"], closed["score"])
        self.assertEqual([v["id"] for v in open_niche["examples"]], ["a", "b"])

    def test_risky_niche_is_never_recommended(self):
        r = ns.judge("health tips", [vid("a", 900_000, 1_000, 99)], 3)
        self.assertTrue(r["risky"])
        self.assertEqual(r["score"], 0)

    def test_report_lists_every_niche(self):
        rows = [ns.judge("घर की सुरक्षा", [vid("a", 90_000, 4_000, 30)], 3) | dict(failed_searches=[], lang="hi")]
        md = ns.markdown(rows, "2026-12-20")
        self.assertIn("घर की सुरक्षा", md)
        self.assertIn("youtu.be/a", md)

    def test_every_niche_has_queries_and_a_fit(self):
        for name, (lang, qs, fit) in ns.NICHES.items():
            self.assertIn(lang, ("hi", "en"))
            self.assertTrue(qs)
            self.assertIn(fit, (1, 2, 3))
        self.assertLessEqual(sum(len(q) for _, q, _ in ns.NICHES.values()), 22)   # ≤ 2,200 search units


if __name__ == "__main__":
    unittest.main()
