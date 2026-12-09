"""Festival calendar, themed backgrounds and festival video script checks."""
import json
from datetime import date, timedelta
from pathlib import Path
import unittest
from unittest.mock import patch

import festival_scene
import festival_video
import festivals
import panchang

ROOT = Path(__file__).resolve().parent.parent


class CalendarTests(unittest.TestCase):
    def test_every_rule_found_once_a_year(self):
        for year in (2026, 2027):
            names = [e["name"] for e in festivals.year_events(year)]
            for rule in festivals.RULES:
                self.assertEqual(names.count(rule[0]), 1, (year, rule[0]))

    def test_monthly_vrats_follow_the_daily_panchang(self):
        evs = festivals.year_events(2026)
        ekadashi = [e for e in evs if e["name"].endswith("एकादशी")]
        self.assertTrue(23 <= len(ekadashi) <= 26, len(ekadashi))   # a calendar year holds 23-26
        for e in ekadashi:   # same sunrise tithi the daily rashifal uses, or a kshaya Ekadashi (10 -> 12 next sunrise)
            t = panchang.compute(e["date"])["tithi_number"]
            nxt = panchang.compute(date.fromisoformat(e["date"]) + timedelta(days=1))["tithi_number"]
            self.assertTrue(t in (11, 26) or (t, nxt) in ((10, 12), (25, 27)), e)
        purnima = [e for e in evs if e["kind"] == "vrat" and e["name"].endswith("पूर्णिमा")]
        for e in purnima:
            t = panchang.compute(e["date"])["tithi_number"]
            nxt = panchang.compute(date.fromisoformat(e["date"]) + timedelta(days=1))["tithi_number"]
            self.assertTrue(t == 15 or (t, nxt) == (14, 16), e)

    def test_adhik_month_2026_and_navratri(self):
        swe = panchang._swe()
        jd = swe.julday(2026, 5, 25, 6.5)
        self.assertEqual(festivals.masa_at(swe, jd), (2, True))   # अधिक ज्येष्ठ
        evs = festivals.year_events(2026)
        for label in ("चैत्र", "शारदीय"):
            days = [e for e in evs if e["name"].startswith(f"{label} नवरात्रि")]
            self.assertEqual(len(days), 9, label)
            d0 = date.fromisoformat(days[0]["date"])
            self.assertEqual([e["date"] for e in days], [(d0 + timedelta(days=k)).isoformat() for k in range(9)])
        self.assertTrue(any(e["name"] == "अधिक ज्येष्ठ अमावस्या" for e in evs))

    def test_eclipses_match_the_nasa_list(self):
        for year in (2026, 2027):
            ref = festivals.reference(year)
            got = {(e["date"], "sol" if "सूर्य" in e["name"] else "lun") for e in festivals.year_events(year)
                   if e["kind"] == "grahan"}
            self.assertEqual(got, {(x["date_ist"], x["kind"]) for x in ref["eclipses"]})
            self.assertTrue(all(e["status"] == "VERIFIED" for e in festivals.year_events(year) if e["kind"] == "grahan"))

    def test_status_decides_the_automatic_video(self):
        festivals.year_events.cache_clear()
        diwali = next(e for e in festivals.year_events(2026) if e["name"] == "दीपावली")
        fake = {"dates_source": "test", "dates": {"Diwali": diwali["date"]}}
        try:
            with patch.object(festivals, "reference", lambda y: fake):
                festivals.year_events.cache_clear()
                e = next(x for x in festivals.year_events(2026) if x["name"] == "दीपावली")
                self.assertEqual(e["status"], "VERIFIED")
                self.assertTrue(festivals.auto_video(e))
                fake["dates"]["Diwali"] = "2026-11-09"
                festivals.year_events.cache_clear()
                e = next(x for x in festivals.year_events(2026) if x["name"] == "दीपावली")
                self.assertEqual((e["status"], e["official_date"]), ("CHECK", "2026-11-09"))
                self.assertFalse(festivals.auto_video(e))
            festivals.year_events.cache_clear()
            e = next(x for x in festivals.year_events(2026) if x["name"] == "दीपावली")
            if e["status"] == "COMPUTED":      # big festival without an official list: no automatic video
                self.assertFalse(festivals.auto_video(e))
            ek = next(x for x in festivals.year_events(2026) if x["name"].endswith("एकादशी"))
            self.assertTrue(festivals.auto_video(ek))
        finally:
            festivals.year_events.cache_clear()

    def test_due_is_two_days_ahead(self):
        ek = next(x for x in festivals.year_events(2027) if x["name"].endswith("एकादशी"))
        day = date.fromisoformat(ek["date"])
        self.assertIn(ek["name"], [e["name"] for e in festivals.due(day - timedelta(days=2))])
        self.assertNotIn(ek["name"], [e["name"] for e in festivals.due(day - timedelta(days=1))])

    def test_app_calendar_files_are_current(self):
        for year in (2026, 2027):
            path = ROOT / "web" / "data" / f"festivals-{year}.json"
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), json.loads(json.dumps(festivals.year_json(year))),
                             f"run: python studio/festivals.py --write web/data --years {year}")

    def test_every_theme_has_a_background(self):
        used = {e["theme"] for y in (2026, 2027) for e in festivals.year_events(y)}
        self.assertFalse(used - set(festival_scene.THEMES))


class BackgroundTests(unittest.TestCase):
    def test_background_moves_and_follows_the_theme(self):
        import numpy as np
        shiv = festival_scene.Background("shiv", 270, 480)
        a, b = np.asarray(shiv.make(0.0), np.float32), np.asarray(shiv.make(1.5), np.float32)
        self.assertGreater(np.abs(a - b).mean(), 1.0)             # it really turns and flows
        diwali = np.asarray(festival_scene.Background("diwali", 270, 480).make(0.0), np.float32)
        self.assertGreater(a[..., 2].mean(), a[..., 0].mean())   # Shiv: blue night
        self.assertGreater(diwali[..., 0].mean(), diwali[..., 2].mean())   # Diwali: warm
        wide = festival_scene.Background("grahan", 480, 270).make(2.0)
        self.assertEqual(wide.size, (480, 270))


def good_script():
    w = "श्रद्धा भक्ति पूजा दीपक जल फूल प्रणाम आरती भजन ध्यान".split()
    line = lambda n, i: " ".join(w[(i + k) % 10] for k in range(n))
    return {"title": "शीर्षक", "short_title": "छोटा", "description": "विवरण।", "tags": ["टैग"],
            "short": [{"text": line(20, i), "caption": "शब्द"} for i in range(7)],
            "long": [{"chapter": "परिचय", "text": line(25, i), "caption": "शब्द"} for i in range(32)]}


class ScriptTests(unittest.TestCase):
    def test_guard_rails(self):
        self.assertEqual(festival_video.check(good_script()), [])
        for bad, why in (("पूजा का समय 6:45 है", "समय/मुहूर्त"), ("सुबह 7 बजे पूजा", "समय/मुहूर्त"),
                         ("॥ श्री राम ॥", "श्लोक/चौपाई"), ("धन पक्का मिलेगा", "गारंटी वाला दावा")):
            p = good_script()
            p["short"][0]["text"] += " " + bad
            self.assertIn(why, festival_video.check(p))
        p = good_script()
        p["long"] = p["long"][:5]
        self.assertTrue(any(x.startswith("long:") for x in festival_video.check(p)))

    def test_one_rewrite_then_stop(self):
        f = festival_video.facts([festivals.year_events(2027)[0]])
        bad = good_script()
        bad["description"] = "सुबह 7 बजे"
        replies = [bad, good_script()]
        prompts = []
        out = festival_video.write_script(f, ask=lambda t: (prompts.append(t), replies.pop(0))[1])
        self.assertEqual(out, good_script())
        self.assertIn("कमियाँ", prompts[1])
        with self.assertRaises(ValueError):
            festival_video.write_script(f, ask=lambda t: bad)

    def test_prompt_carries_only_panchang_facts(self):
        e = next(x for x in festivals.year_events(2027) if x["name"] == "दीपावली")
        text = festival_video.prompt(festival_video.facts([e]))
        self.assertIn(e["tithi"], text)
        self.assertIn("मुहूर्त", text)          # the rule not to give times
        self.assertIn("श्लोक", text)


if __name__ == "__main__":
    unittest.main()
