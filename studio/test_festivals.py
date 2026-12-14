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
        self.assertTrue(any("अधिक ज्येष्ठ" in e["name"] and "अमावस्या" in e["name"] for e in evs))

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

    def test_2027_matches_the_dopt_holiday_order(self):
        ref = festivals.reference(2027)
        self.assertIn("dopt.gov.in", ref["dates_source"])
        evs = [e for e in festivals.year_events(2027) if e["ref"] in ref["dates"]]
        verified = [e for e in evs if e["status"] == "VERIFIED"]
        self.assertGreaterEqual(len(verified), 15)
        for e in evs:
            if e["status"] == "CHECK":
                self.assertEqual(e["official_date"], ref["dates"][e["ref"]])
                self.assertFalse(festivals.auto_video(e))      # a disputed date never gets a video by itself
        diwali = next(e for e in evs if e["ref"] == "Diwali")
        self.assertEqual((diwali["date"], diwali["status"]), ("2027-10-29", "VERIFIED"))

    def test_more_parvs(self):
        for year in (2026, 2027):
            evs = festivals.year_events(year)
            by = {}
            for e in evs:
                by.setdefault(e["name"], []).append(e)
            jan = by["कृष्ण जन्माष्टमी"][0]["date"]
            radha = by["राधा अष्टमी"][0]["date"]
            self.assertIn((date.fromisoformat(radha) - date.fromisoformat(jan)).days, (14, 15, 16))
            makar = by["मकर संक्रांति"][0]["date"]
            self.assertEqual(by["लोहड़ी"][0]["date"], (date.fromisoformat(makar) - timedelta(days=1)).isoformat())
            somvar = [e for e in evs if e["name"].startswith("सावन सोमवार")]
            self.assertTrue(4 <= len(somvar) <= 9, len(somvar))
            self.assertTrue(all(e["vaar"] == "सोमवार" for e in somvar))
            for e in evs:
                if e["name"].startswith("सोमवती"):
                    self.assertEqual(e["vaar"], "सोमवार")
                if e["name"].startswith("शनिश्चरी"):
                    self.assertEqual(e["vaar"], "शनिवार")
            for name in ("बैसाखी (मेष संक्रांति)", "विश्वकर्मा पूजा (कन्या संक्रांति)", "धनु संक्रांति — खरमास प्रारंभ"):
                self.assertEqual(len(by[name]), 1, name)
            for e in evs:
                self.assertIn(e["theme"], festival_scene.THEMES, e["name"])
        lohri = next(e for e in festivals.year_events(2027) if e["name"] == "लोहड़ी")
        self.assertEqual(lohri["status"], "CHECK")      # follows the official Makar Sankranti date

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
    return {"hook": "महाशिवरात्रि पर किन राशियों के लिए बन रहा है विशेष संयोग?", "title": "शीर्षक", "short_title": "छोटा", "description": "विवरण।", "tags": ["टैग"],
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

    def test_hook_is_a_curious_question_without_fear(self):
        for hook in (None, "महाशिवरात्रि का पर्व", "क्या?", "महाशिवरात्रि पर किस राशि पर आएगा संकट?"):
            p = good_script()
            p["hook"] = hook
            self.assertTrue(any(x.startswith("hook") for x in festival_video.check(p)), hook)
        p = good_script()
        p["long"][-2]["text"] += " पुखराज पहनें"
        self.assertIn("उपाय में रत्न/दवा/पैसे की बात", festival_video.check(p))
        text = festival_video.prompt(festival_video.facts([festivals.year_events(2027)[0]]))
        self.assertIn('"hook"', text)
        self.assertIn("सरल उपाय", text)

    def test_voice_samples_are_offered_dry_and_with_mandir_acoustics(self):
        import subprocess
        import tempfile
        import bhakti_voice
        import voice_samples
        self.assertIn("pandit", bhakti_voice.PANDIT_STYLE)
        self.assertEqual([o[0] for o in voice_samples.OPTIONS], list("ABCDE"))
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "a.wav", Path(tmp) / "b.wav"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", str(src)], check=True)
            bhakti_voice.mandir(src, dst)
            self.assertGreater(dst.stat().st_size, 1000)

    def test_pandit_voice_short_dry_long_with_mandir(self):
        import os
        import subprocess
        import tempfile
        import bhakti_voice
        calls = []

        def fake_gemini(text, who, dst, key, style=None, voice=None):
            calls.append((voice, style))
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", str(dst)], check=True)

        lines = [{"text": "भक्तों, देखिए।"}, {"text": "हर हर महादेव।"}]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), \
                patch.object(bhakti_voice, "gemini_line", fake_gemini):
            short = bhakti_voice.make_voices(os.path.join(tmp, "voice-short"), lines, profile="pandit-short")
            self.assertEqual(bhakti_voice.LAST_PROVIDER, "gemini-algenib-pandit")
            self.assertFalse(any("mandir" in a for a, _ in short))
            long = bhakti_voice.make_voices(os.path.join(tmp, "voice-long"), lines, profile="pandit-long")
            self.assertEqual(bhakti_voice.LAST_PROVIDER, "gemini-sadaltager-pandit+mandir")
            self.assertTrue(all(a.endswith("-mandir.wav") and sec > 0.9 for a, sec in long))
        self.assertEqual({c[0] for c in calls}, {"Algenib", "Sadaltager"})
        self.assertTrue(all(c[1] == bhakti_voice.PANDIT_STYLE for c in calls))

    def test_episode_gemini_voice_per_character_and_whole_fallback(self):
        import os
        import subprocess
        import tempfile
        import bhakti_voice
        calls = []

        def fake_gemini(text, who, dst, key, style=None, voice=None):
            calls.append((who, voice))
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", str(dst)], check=True)

        lines = [{"text": "एक गाँव था।", "who": "narrator"}, {"text": "माँ, दीया जलाऊँ?", "who": "child", "lead": 0.3}]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), \
                patch.object(bhakti_voice, "gemini_line", fake_gemini):
            out = bhakti_voice.make_voices(tmp, lines, profile="katha-gemini")
        self.assertEqual(bhakti_voice.LAST_PROVIDER, "gemini-algenib+characters")
        self.assertEqual(calls, [("narrator", "Algenib"), ("child", "Leda")])
        self.assertGreater(out[1][1], out[0][1] + 0.2)                  # the breath before the child speaks

        def broken(*a, **k):
            raise RuntimeError("quota")
        seen = {}

        def fake_edge(folder, lines, who, pace, budget=None, slots=None):
            seen["who"], seen["pace"] = who, pace
            return [("x.wav", 1.0)] * len(lines)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), \
                patch.object(bhakti_voice, "gemini_line", broken), patch.object(bhakti_voice, "_edge_all", fake_edge):
            bhakti_voice.make_voices(tmp, lines, profile="katha-gemini")
        self.assertEqual((seen["who"], seen["pace"]), (["narrator", "child"], "katha"))   # all Microsoft, same cast

    def test_pandit_voice_falls_back_whole_video_to_microsoft(self):
        import os
        import tempfile
        import bhakti_voice

        def broken(*a, **k):
            raise RuntimeError("quota")
        seen = {}

        def fake_edge(folder, lines, who, pace, budget=None, slots=None):
            seen["pace"] = pace
            return [("x.wav", 1.0)] * len(lines)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), \
                patch.object(bhakti_voice, "gemini_line", broken), patch.object(bhakti_voice, "_edge_all", fake_edge):
            out = bhakti_voice.make_voices(tmp, [{"text": "क"}], profile="pandit-long")
        self.assertEqual(out, [("x.wav", 1.0)])
        self.assertEqual((bhakti_voice.LAST_PROVIDER, seen["pace"]), ("microsoft-madhur", "pravachan"))

    def test_rewrite_says_how_many_words_and_gemini_overload_is_waited_out(self):
        import os
        import writer
        self.assertIn("110-190", festival_video._length_help("short: 79 शब्द"))
        self.assertIn("650-1150", festival_video._length_help("long: 165 शब्द"))
        self.assertEqual(festival_video._length_help("hook: x"), "")
        replies = [writer.ApiError("error 503: overloaded", 503), writer.ApiError("error 503", 503), ('{"short": [1]}', "m")]

        def fake(text, key, models=None):
            r = replies.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        replies[:] = [writer.ApiError("503", 503)] * 2 + [writer.ApiError("503", 503)] * 2 + [('{"short": [1]}', "m")]
        waits = []
        festival_video._GEMINI_DOWN = False
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), patch.object(writer, "gemini_plain", fake):
            self.assertEqual(festival_video._ask("x", sleep=waits.append), {"short": [1]})
        self.assertEqual(waits, list(festival_video.GEMINI_RETRY))      # both models busy twice, then answered
        self.assertFalse(festival_video._GEMINI_DOWN)

    def test_long_script_chapter_by_chapter_when_the_writer_stops_short(self):
        f = festival_video.facts([festivals.year_events(2027)[0]])
        good = good_script()
        short_long = dict(good, long=good["long"][:3])
        asked = []

        def ask(text):
            asked.append(text)
            if len(asked) == 1:
                return short_long
            if len(asked) == 2:
                raise RuntimeError("JSON nahi mila")        # one broken chapter answer is asked again
            n = len(asked) - 2
            return {"long": [{"chapter": "x", "text": " ".join(["भक्ति"] * 26), "caption": "शब्द"} for _ in range(7)]}
        out = festival_video.write_script(f, ask=ask)
        self.assertEqual(len(asked), 2 + len(festival_video.CHAPTERS))
        self.assertEqual([x["chapter"] for x in out["long"][::7]], [c[0] for c in festival_video.CHAPTERS])
        self.assertEqual(festival_video.check(out), [])

    def test_parts_rendered_together_equal_one_pass(self):
        """Owner: "dono ek jaisi ho, kabhi aage piche na ho" — the long video drawn in parts at the same time is
        frame for frame the one-pass video (same count, same order, only encoder noise), with the whole narration."""
        import subprocess
        import tempfile
        import numpy as np
        e = next(x for x in festivals.year_events(2027) if x["name"] == "महाशिवरात्रि")
        f = festival_video.facts([e])
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            voices = []
            for i in range(3):
                wav = tmp / f"v{i}.wav"
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=f={200 + 90 * i}:d=3",
                                "-ar", "48000", str(wav)], check=True)
                voices.append((str(wav), 3.0))
            lines = [{"text": "क", "caption": f"पंक्ति {i}", "chapter": f"अध्याय {i}"} for i in range(3)]
            out = {}
            for jobs in (1, 2):
                dst = tmp / f"o{jobs}.mp4"
                festival_video.render(lines, voices, f, "shiv", dst, True, tmp / f"w{jobs}", jobs=jobs, size=(320, 180))
                raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", str(dst), "-f", "rawvideo",
                                               "-pix_fmt", "gray", "-"])
                out[jobs] = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(float)
                dur = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                               "stream=duration", "-of", "csv=p=0", str(dst)])
                self.assertAlmostEqual(float(dur), 11.0, delta=0.1)
            self.assertEqual(out[1].shape, out[2].shape)
            self.assertLess(np.abs(out[1] - out[2]).mean(axis=(1, 2)).max(), 6)   # every frame matches its twin

    def test_festival_pictures_and_kaggle_clips(self):
        """Owner: "tyohar videos me Kaggle clips bhi jodo" — four respectful pictures from fixed prompts; the long
        video plays Kaggle's clip first in each picture's span, then the camera moves on the still; the Short has
        the stills only; with no pictures the video is the festival background exactly as before."""
        import subprocess
        import tempfile
        import numpy as np
        from PIL import Image
        for theme in festival_scene.THEMES:
            prompts = festival_video.picture_prompts(theme)
            self.assertEqual(len(prompts), 4)
            self.assertTrue(all(festival_video.PLACES[theme] in x for x in prompts))
        self.assertIn("no deity faces", festival_video.PICTURE_STYLE)
        self.assertIn("no text", festival_video.PICTURE_STYLE)
        e = next(x for x in festivals.year_events(2026) if x["name"] == "विवाह पंचमी")
        f = festival_video.facts([e])
        voices = [("v.wav", 4.0)] * 3
        lines = [{"text": "क", "caption": f"पंक्ति {i}", "chapter": "अध्याय"} for i in range(3)]
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", {"DEPTH_CAMERA": "off"}):
            tmp = Path(tmp)
            colours = [(200, 30, 30), (30, 200, 30), (30, 30, 200), (200, 200, 30)]

            def make(ls):                                       # stands in for Cloudflare
                import media
                for c, x in zip(colours, ls):
                    q = Path(media.image_file(str(tmp / "work"), x["image"]))
                    q.parent.mkdir(parents=True, exist_ok=True)
                    Image.new("RGB", (64, 64), c).save(q)
            pics = festival_video.pictures(f["theme"], tmp / "work", make)
            self.assertEqual(len(pics), 4)
            self.assertEqual(festival_video.pictures(f["theme"], tmp / "none", lambda ls: 1 / 0), [])   # Cloudflare out
            # Kaggle: one clip of four comes back; Hugging Face is never asked
            asked = []

            def run(jobs, out, deadline):
                asked.append([j[0] for j in jobs])
                Path(out).mkdir(parents=True, exist_ok=True)
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=208x120:d=2",
                                "-r", "24", "-pix_fmt", "yuv420p", str(Path(out) / "parv-2.mp4")], check=True)
                return {"ok": True, "state": "done", "by": {"parv-2": "kaggle"}, "clips": {}}
            clips, report = festival_video.start_clips(pics, f["theme"], tmp / "work", run, minutes=1)()
            self.assertEqual((asked, sorted(clips), report["state"]), ([["parv-1", "parv-2", "parv-3", "parv-4"]], [1], "done"))
            self.assertNotIn("clips", report)
            size = (160, 90)
            plain = festival_video._Frames(lines, voices, f, f["theme"], True, None, size)
            withp = festival_video._Frames(lines, voices, f, f["theme"], True, None, size, pics, clips)
            short = festival_video._Frames(lines, voices, f, f["theme"], False, None, (90, 160), pics, clips)
            self.assertEqual(short.clips, {})                    # 9:16: the stills only
            self.assertEqual(withp.picture(1.0, 30), None)       # the opening card stays on the festival background
            mid = lambda fr, k, s=0.3: np.asarray(fr.picture(festival_video.HOOK + k * fr.span + s, 0)).mean(axis=(0, 1))   # noqa: E731
            self.assertGreater(mid(withp, 0)[0], mid(withp, 0)[2] + 60)     # span 1: the red picture
            self.assertGreater(mid(withp, 1).min(), 200)                    # span 2 starts with the white clip
            self.assertGreater(mid(withp, 1, withp.span * .9)[1], 120)      # ...then the green still
            # no pictures: exactly the old frames
            old = festival_video._Frames(lines, voices, f, f["theme"], True, None, size)
            for i in (0, 120, 250):
                self.assertEqual(np.asarray(plain.frame(i)).tobytes(), np.asarray(old.frame(i)).tobytes())
            # the text stays on top of the picture
            self.assertEqual(withp.frame(150).size, size)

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

    def test_shubh_rashi_follow_the_daily_rashifal_rule(self):
        import rashifal
        for iso in ("2026-11-08", "2027-03-06", "2027-08-17"):
            p = panchang.compute(iso)
            want = [s for s in panchang.SIGNS if rashifal.balance(p["houses"][s], p["moon_sign"])[0] == "शुभ"]
            got, basis = festivals.shubh_rashi(iso)
            self.assertTrue(got)
            if want:
                self.assertEqual(got, want)
            else:
                self.assertEqual(got, [s for s in panchang.SIGNS if p["houses"][s]["moon_house"] in rashifal.MOON_GOOD])
            self.assertIn("गोचर", basis)

    def test_every_calendar_event_names_its_shubh_rashi(self):
        data = festivals.year_json(2027)
        for e in data["events"]:
            self.assertTrue(e["shubh_rashi"] and set(e["shubh_rashi"]) <= set(panchang.SIGNS), e["name"])
            self.assertEqual(e["shubh_rashi"], festivals.shubh_rashi(e["date"])[0])

    def test_prompt_names_only_the_shubh_rashi(self):
        e = next(x for x in festivals.year_events(2027) if x["name"] == "महाशिवरात्रि")
        f = festival_video.facts([e])
        text = festival_video.prompt(f)
        self.assertIn(", ".join(f["shubh_rashi"]), text)
        self.assertIn("कोई और राशि मत जोड़िए", text)

    def test_bold_thumbnails_and_video_layers(self):
        import tempfile
        from PIL import Image
        e = next(x for x in festivals.year_events(2027) if x["name"] == "महाशिवरात्रि")
        f = festival_video.facts([e])
        with tempfile.TemporaryDirectory() as tmp:
            for size in ((1280, 720), (1080, 1920)):
                dst = Path(tmp) / f"t{size[0]}.jpg"
                festival_video.thumbnail(dst, f, f["theme"], size)
                self.assertEqual(Image.open(dst).size, size)
        for w, h in ((1920, 1080), (1080, 1920)):
            hook = festival_video.poster(w, h, f, scrim=False)
            self.assertEqual(hook.size, (w, h))
            self.assertIsNotNone(hook.getbbox())
            plain = festival_video.text_layer(w, h, f["name"], "x", "", w > h)
            strip = festival_video.text_layer(w, h, f["name"], "x", "", w > h, f["shubh_rashi"])
            self.assertNotEqual(plain.tobytes(), strip.tobytes())   # the shubh-rashi strip is drawn
            self.assertIsNotNone(festival_video.end_card(w, h, f).getbbox())
        for theme in festival_scene.THEMES:
            self.assertIn(theme, festival_video.JAYKARA)
        self.assertFalse(any(festival_video.FORBIDDEN[2][0].search(x) for x in festival_video.JAYKARA.values()))


if __name__ == "__main__":
    unittest.main()
