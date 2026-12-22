import json
import os
import unittest
from unittest.mock import patch

import independent
import katha_shorts
import rashi_varsh


def scenes(n, words, held=1):
    return [{"text": " ".join(["भक्ति"] * words), "image": f"Devotee scene {i // held}", "mood": "normal"} for i in range(n)]


class KathaStoryShorts(unittest.TestCase):
    def test_a_new_story_every_day_for_a_month(self):
        days = [f"2027-01-{d:02d}" for d in range(1, 32)]
        self.assertEqual(len({katha_shorts.topic(d) for d in days}), 31)
        self.assertTrue(katha_shorts.topic("2026-12-20").startswith(katha_shorts.PREFIX))

    def test_only_story_topics_get_the_story_rules(self):
        self.assertEqual(katha_shorts.rules_for("गंगा का रहस्य"), "")
        rules = katha_shorts.rules_for(katha_shorts.PREFIX + "शबरी के जूठे बेर और प्रभु श्रीराम")
        self.assertIn("रामायण परंपरा", rules)
        self.assertIn("75–110", rules)
        self.assertIn("ONE NEW PICTURE PER SCENE", rules)
        self.assertNotIn("6–8 distinct", rules)

    def test_plan_asks_for_one_complete_1_to_3_minute_story(self):
        topic = katha_shorts.PREFIX + "सुदामा के चावल और श्रीकृष्ण की मित्रता"
        base = {"continuity": "Consistent warm Indian devotional illustration of Krishna and Sudama.", "title": "सुदामा की पोटली देख रो पड़े श्रीकृष्ण",
                "short_title": "सुदामा की पोटली देख रो पड़े श्रीकृष्ण", "description": "भागवत पुराण की कथा।", "sources": [], "long": []}
        too_short = dict(base, short=scenes(6, 15))
        good = dict(base, short=scenes(16, 18))
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                side_effect=[(json.dumps(too_short, ensure_ascii=False), [], "m"), (json.dumps(good, ensure_ascii=False), [], "m")]) as ai:
            p = independent.plan("sanatan", topic, "short")
        self.assertEqual(ai.call_count, 2)                       # 6 scenes was refused once
        self.assertIn("KATHA STORY SHORT", ai.call_args_list[0].args[0])
        self.assertIn("LENGTH CORRECTION", ai.call_args_list[1].args[0])
        self.assertEqual(len(p["short"]), 16)

    def test_a_picture_held_over_several_scenes_is_refused_once(self):
        topic = katha_shorts.PREFIX + "सुदामा के चावल और श्रीकृष्ण की मित्रता"
        base = {"continuity": "Consistent warm Indian devotional illustration of Krishna and Sudama.", "title": "सुदामा",
                "short_title": "सुदामा", "description": "x", "sources": [], "long": []}
        held = dict(base, short=scenes(16, 15, held=3))           # 6 pictures for 16 scenes (21 Dec Katha)
        good = dict(base, short=scenes(16, 15))
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                side_effect=[(json.dumps(held, ensure_ascii=False), [], "m"), (json.dumps(good, ensure_ascii=False), [], "m")]) as ai:
            p = independent.plan("sanatan", topic, "short")
        self.assertEqual(ai.call_count, 2)
        self.assertEqual(len({l["image"] for l in p["short"]}), 16)

    def test_an_ordinary_short_keeps_its_old_length(self):
        base = {"continuity": "Consistent warm Indian devotional illustration style.", "title": "गंगा", "short_title": "गंगा",
                "description": "x", "sources": [], "long": [], "short": scenes(6, 15)}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                return_value=(json.dumps(base, ensure_ascii=False), [], "m")) as ai:
            independent.plan("sanatan", "गंगा का रहस्य", "short")
        self.assertNotIn("KATHA STORY SHORT", ai.call_args.args[0])


class YearlyRashifal(unittest.TestCase):
    def test_one_sign_a_day_from_20_to_31_december(self):
        self.assertEqual(rashi_varsh.topic("2026-12-20"), "वर्ष राशिफल: मेष 2027")
        self.assertEqual(rashi_varsh.topic("2026-12-31"), "वर्ष राशिफल: मीन 2027")
        self.assertEqual(rashi_varsh.topic("2026-12-19"), "")
        self.assertTrue(rashi_varsh.topic("2027-01-01").startswith(rashi_varsh.MONTH_PREFIX))   # the monthly series follows

    def test_readings_rest_on_computed_planet_changes(self):
        moves = dict(rashi_varsh.transits(2027))
        # sidereal (Lahiri): Saturn into मेष in June 2027 and back into मीन in October; Rahu in मकर, Ketu opposite
        self.assertEqual([rashi_varsh.SIGNS[s] for _, s in moves["शनि"]], ["मीन", "मेष", "मीन"])
        self.assertIn("जून", moves["शनि"][1][0])
        self.assertEqual(rashi_varsh.SIGNS[moves["राहु"][0][1]], "मकर")
        self.assertEqual(rashi_varsh.SIGNS[moves["केतु"][0][1]], "कर्क")
        self.assertEqual(rashi_varsh.house(9, 9), 1)
        self.assertEqual(rashi_varsh.house(0, 9), 4)
        rules = rashi_varsh.rules_for("वर्ष राशिफल: मकर 2027")
        self.assertIn("राहु: 1 जनवरी से मकर में (पहले भाव में)", rules)
        self.assertIn('"मकर राशि 2027', rules)
        self.assertEqual(rashi_varsh.rules_for("गंगा का रहस्य"), "")

    def test_plan_gets_the_yearly_facts(self):
        base = {"continuity": "Calm Indian devotional sky with the zodiac symbol of Aries.", "title": "मेष राशि 2027: शनि का बड़ा बदलाव कब?",
                "short_title": "मेष राशि 2027: शनि का बड़ा बदलाव कब?", "description": "x", "sources": [], "long": [], "short": scenes(6, 15)}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                return_value=(json.dumps(base, ensure_ascii=False), [], "m")) as ai:
            independent.plan("sanatan", "वर्ष राशिफल: मेष 2027", "short")
        self.assertIn("YEARLY RASHIFAL SHORT", ai.call_args.args[0])
        self.assertIn("शनि: 1 जनवरी से मीन में (बारहवें भाव में)", ai.call_args.args[0])


    def test_varsh_short_stays_under_the_55_second_limit(self):
        # 20 Dec: 140-word drafts made 63–66 s videos and QC stopped them; one retry asks for 8 scenes of 11–13 words
        base = {"continuity": "Calm Indian devotional sky with the zodiac symbol of Aries.", "title": "मेष राशि 2027: शनि का बड़ा बदलाव कब?",
                "short_title": "मेष राशि 2027: शनि का बड़ा बदलाव कब?", "description": "x", "sources": [], "long": []}
        long_draft, good = dict(base, short=scenes(8, 17)), dict(base, short=scenes(8, 12))
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                side_effect=[(json.dumps(long_draft, ensure_ascii=False), [], "m"), (json.dumps(good, ensure_ascii=False), [], "m")]) as ai:
            p = independent.plan("sanatan", "वर्ष राशिफल: मेष 2027", "short")
        self.assertEqual(ai.call_count, 2)
        self.assertIn("exactly 8 scenes", ai.call_args_list[0].args[0])
        self.assertIn("LENGTH CORRECTION", ai.call_args_list[1].args[0])
        self.assertEqual(len(p["short"]), 8)
        self.assertLessEqual(rashi_varsh.FIT_SECONDS, 53.5)          # room under final_check's 55.5 s
        import tempfile, wave
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            voices = []
            for i in range(8):                                        # 55.2 s of narration
                f = Path(d) / f"{i}.wav"
                with wave.open(str(f), "w") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b"\0\0" * int(24000 * 6.9))
                voices.append((str(f), 6.9))
            fitted, tempo = independent.fit_short(voices, Path(d), "varsh", limit=rashi_varsh.FIT_SECONDS)
            self.assertLess(sum(s for _, s in fitted), rashi_varsh.FIT_SECONDS)
            self.assertLess(tempo, 1.10)


class Dec20ManageChannel(unittest.TestCase):
    """Owner (20 Dec): "Haan teeno banao" — faster Katha voice, vrat poster Shorts, a comment call instead of subscribe."""
    def test_story_short_ends_on_a_comment_call_not_subscribe(self):
        self.assertEqual(katha_shorts.comment_word("सुदामा के चावल और श्रीकृष्ण की मित्रता"), "राधे राधे")
        self.assertEqual(katha_shorts.comment_word("शबरी के जूठे बेर और प्रभु श्रीराम"), "जय श्री राम")
        self.assertEqual(katha_shorts.comment_word("भक्त प्रह्लाद और नरसिंह भगवान"), "जय श्री हरि")
        self.assertEqual(katha_shorts.comment_word("कन्नप्पा की अनोखी शिव भक्ति"), "हर हर महादेव")
        rules = katha_shorts.rules_for(katha_shorts.PREFIX + "सुदामा के चावल और श्रीकृष्ण की मित्रता")
        self.assertIn("«राधे राधे» in the comments", rules)
        self.assertIn("never ask them to subscribe", rules)

    def test_plan_adds_the_comment_call_when_the_writer_forgets_it(self):
        topic = katha_shorts.PREFIX + "शबरी के जूठे बेर और प्रभु श्रीराम"
        good = {"continuity": "Consistent warm Indian devotional illustration of Shabari and Ram.", "title": "शबरी के बेर",
                "short_title": "शबरी के बेर", "description": "x", "sources": [], "long": [], "short": scenes(16, 18)}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                return_value=(json.dumps(good, ensure_ascii=False), [], "m")):
            p = independent.plan("sanatan", topic, "short")
        self.assertTrue(p["short"][-1]["text"].endswith("कमेंट में लिखिए, जय श्री राम।"))
        text = independent.youtube_text("sanatan", dict(p, title="शबरी के बेर"), ["short"], topic=topic)
        self.assertIn("पिन करने वाला कमेंट: 🙏 जय श्री राम!", text)

    def test_story_shorts_speak_faster(self):
        import independent_voice
        speed, pause, _ = independent_voice.PROFILES["katha-short"]
        old_speed, old_pause, _ = independent_voice.PROFILES["sanatan"]
        self.assertGreater(speed, old_speed)
        self.assertLess(pause, old_pause)

    def test_lucky_rashifal_short_asks_for_the_days_jaykara_in_comments(self):
        import panchang
        import rashifal
        p = panchang.compute("2026-12-24")                     # गुरुवार: "जय गुरुदेव, जय श्री हरि"
        self.assertEqual(rashifal.comment_jay(p), "जय श्री हरि")
        self.assertEqual(rashifal.comment_jay(panchang.compute("2026-12-20")), "जय श्री हरि")   # एकादशी
        self.assertTrue(all("{jay}" in x and "सब्सक्राइब" not in x for x in rashifal.LUCKY_END))


class MonthlyRashifal(unittest.TestCase):
    def test_one_sign_a_day_on_the_1st_to_12th_from_january(self):
        self.assertEqual(rashi_varsh.topic("2026-12-31"), "वर्ष राशिफल: मीन 2027")
        self.assertEqual(rashi_varsh.topic("2027-01-01"), "मासिक राशिफल: मेष जनवरी 2027")
        self.assertEqual(rashi_varsh.topic("2027-02-12"), "मासिक राशिफल: मीन फ़रवरी 2027")
        self.assertEqual(rashi_varsh.topic("2027-01-13"), "")
        self.assertEqual(rashi_varsh.topic("2026-12-05"), "")

    def test_monthly_rules_rest_on_computed_sign_changes(self):
        rules = rashi_varsh.rules_for("मासिक राशिफल: मेष जनवरी 2027")
        self.assertIn("MONTHLY RASHIFAL SHORT: the month जनवरी 2027", rules)
        self.assertIn("सूर्य: 1 जनवरी से धनु में (नौवें भाव में); 14 जनवरी से मकर में (दसवें भाव में)", rules)
        self.assertIn("शुक्र: 1 जनवरी से वृश्चिक में (आठवें भाव में)", rules)    # same-day change: one entry
        self.assertIn('"मेष राशि जनवरी 2027', rules)


class BigCaptionsAndTitles(unittest.TestCase):
    """Owner (20 Dec): "Title aur badi likhawat bhi theek karo"."""
    def test_vertical_bhakti_shorts_get_big_white_and_yellow_cards(self):
        import tempfile
        from pathlib import Path
        import independent_quality as q
        with tempfile.TemporaryDirectory() as d:
            q.write_captions(Path(d) / "c.ass", "सुदामा ने पोटली में थोड़े से चावल बाँधे और द्वारका चल पड़े।", 6, 1080, 1920)
            ass = (Path(d) / "c.ass").read_text(encoding="utf-8")
            q.write_captions(Path(d) / "m.ass", "पुरानी अलमारी थी, जिससे कमरा और भी तंग लगता था।", 6, 1080, 1920, "makeover")
            makeover = (Path(d) / "m.ass").read_text(encoding="utf-8")
        cards = [l.split(",,", 1)[1] for l in ass.splitlines() if l.startswith("Dialogue:")]
        self.assertTrue(all(len(c.replace("{\\c&H0000D7FF&}", "").split()) <= 3 for c in cards))
        self.assertIn("{\\c&H0000D7FF&}", cards[1])                    # every second card yellow
        self.assertIn("Style: Big,Noto Sans Devanagari,119,", ass)
        self.assertNotIn(",Big,", makeover)                               # makeover keeps its own captions

    def test_katha_title_rule_asks_for_a_true_curiosity_hook(self):
        rules = katha_shorts.rules_for(katha_shorts.PREFIX + "केवट ने प्रभु राम के चरण क्यों धोए")
        self.assertIn("curiosity hook", rules)
        self.assertIn("never a false or frightening claim", rules)


class VratPoster(unittest.TestCase):
    def test_poster_is_made_the_day_before_an_ekadashi_with_paran(self):
        import vrat_poster
        self.assertEqual(vrat_poster.topic("2026-12-19"), vrat_poster.PREFIX + "मोक्षदा एकादशी 2026-12-20")
        f = vrat_poster.facts("2026-12-19")
        self.assertEqual((f["start"], f["end"]), ("19 दिसंबर, रात 10:10", "20 दिसंबर, रात 8:15"))
        self.assertEqual(f["paran_date"], "21 दिसंबर, सोमवार")
        self.assertEqual(f["paran"], "सुबह 7:11 से सुबह 9:14 तक")
        text = vrat_poster.youtube_text(f)
        self.assertTrue(text.startswith("शीर्षक: मोक्षदा एकादशी 2026 कब है? तिथि और पारण का समय"))
        self.assertIn("कमेंट में लिखिए: जय श्री हरि", text)
        self.assertIn("नई दिल्ली", text)

    def test_no_paran_time_when_dwadashi_ends_before_sunrise(self):
        import vrat_poster
        f = vrat_poster.facts("2027-01-18")                    # पौष पुत्रदा: द्वादशी 20 जनवरी सूर्योदय से पहले समाप्त
        self.assertEqual(f["paran_date"], "20 जनवरी, बुधवार")
        self.assertIsNone(f["paran"])
        self.assertIn("स्थानीय पंचांग से देखें", vrat_poster.youtube_text(f))

    def test_other_vrats_get_tithi_times_only_and_quiet_days_get_nothing(self):
        import vrat_poster
        f = vrat_poster.facts("2026-12-22")
        self.assertEqual(f["name"], "मार्गशीर्ष पूर्णिमा")
        self.assertIsNone(f["paran_date"])
        self.assertEqual(vrat_poster.topic("2026-12-23"), "")
        self.assertEqual(vrat_poster.tithi_number("पौष कृष्ण एकादशी"), 26)
        self.assertEqual(vrat_poster.tithi_number("सूर्य का धनु राशि में प्रवेश"), None)



class SearchWordsTest(unittest.TestCase):
    def test_english_search_words_when_they_fit(self):
        import katha_shorts as k
        self.assertEqual(k.with_search_words("केवट ने प्रभु राम को नाव में क्यों नहीं बैठाया?", "केवट"),
                         "केवट ने प्रभु राम को नाव में क्यों नहीं बैठाया? | Ram Katha")
        self.assertTrue(k.with_search_words("सुदामा की पोटली देख क्यों रो पड़े श्रीकृष्ण?", "सुदामा").endswith("Krishna Katha"))
        long = "क" * 65
        self.assertEqual(k.with_search_words(long, "केवट"), long)

    def test_rashifal_title_and_description_have_english(self):
        import rashifal
        self.assertIn("Aaj Ka Rashifal 21 December 2026", rashifal.english_line("2026-12-21"))


class EkadashiVratKathaTest(unittest.TestCase):
    def test_two_days_before_ekadashi_tells_its_katha(self):
        import katha_shorts as k
        self.assertEqual(k.topic("2027-01-01"), k.PREFIX + "सफला एकादशी व्रत कथा")
        self.assertEqual(k.topic("2027-01-17"), k.PREFIX + "पौष पुत्रदा एकादशी व्रत कथा")
        self.assertNotIn("एकादशी", k.topic("2027-01-02"))
        name = "सफला एकादशी व्रत कथा"
        self.assertEqual(k.comment_word(name), "जय श्री हरि")
        self.assertEqual(k.search_words(name), "Saphala Ekadashi Vrat Katha")
        rules = k.rules_for(k.PREFIX + name)
        self.assertIn("लुम्पक", rules); self.assertIn("पद्म पुराण", rules); self.assertIn("never promise results", rules)


class CheckBeforeUploadTest(unittest.TestCase):
    def test_rules_fix_one_look_per_character(self):
        import katha_shorts as k
        r = k.rules_for(k.PREFIX + "केवट")
        self.assertIn("SAME FACE IN EVERY", r); self.assertIn("word for word", r)

    def test_daily_katha_makes_only_and_story_upload_checks(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent / ".github/workflows"
        daily = (root / "daily-katha.yml").read_text(encoding="utf-8")
        self.assertNotIn("youtube_upload.py", daily.split("  story-short:")[1])
        self.assertIn('TAG="${{ matrix.tag }}-$DAY${REMAKE:+-$REMAKE}"', daily)
        self.assertIn('gh release create "${{ steps.day.outputs.tag }}"', daily)
        up = (root / "story-upload.yml").read_text(encoding="utf-8")
        for part in ("final_check.py", "YT_TOKEN_OWNER", "YOUTUBE_DAILY_CAP: '5'", "yt-done/$TAG", "(-v[0-9]{1,2})?$"):
            self.assertIn(part, up)
        import re
        pat = re.search(r'\[\[ "\$TAG" =~ (\S+) \]\]', up).group(1)
        for ok in ("katha-short-2026-12-21-v2", "hanuman-short-2026-12-22"):
            self.assertTrue(re.fullmatch(pat, ok))
        for bad in ("katha-short-2026-12-21;rm", "other-2026-12-21"):
            self.assertFalse(re.fullmatch(pat, bad))

if __name__ == "__main__":
    unittest.main()


class FaceAnchorsTest(unittest.TestCase):
    def test_rules_ask_for_unchanging_anchors(self):
        # 22 Dec full watch: the devotee's face changed between shots although the description was repeated
        import katha_shorts
        rules = " ".join(katha_shorts.RULES.split())
        for need in ("ANCHORS", "tilak", "turban", "rudraksha mala", "short black beard", "copy it word for word"):
            self.assertIn(need, rules)


class NoHybridAndMonkeyFaceTest(unittest.TestCase):
    """21 Dec: the varsh Short drew a man with a bull's head; a Hanuman close-up drew a human child."""

    def test_varsh_pictures_forbid_human_animal_mix(self):
        rules = rashi_varsh.RULES
        self.assertIn("NO HUMAN-ANIMAL MIX", rules)
        self.assertIn("NO ZODIAC GLYPHS", rules)
        self.assertNotIn("zodiac symbol of", rules)

    def test_hanuman_action_names_the_monkey_face_and_no_seed_is_sent(self):
        import bal_hanuman, media
        from unittest import mock
        for day in (f"2026-12-{n}" for n in range(20, 30)):
            for shot, text in zip(bal_hanuman.scene(day)[2], bal_hanuman.prompts(day)):
                if "{c}" in shot:
                    head = text[:text.index(bal_hanuman.CHAR)]
                    self.assertIn("monkey face", head, text)
        seen = {}
        with mock.patch.object(media, "make_images", lambda *a, **k: seen.update(k) or (_ for _ in ()).throw(StopIteration)):
            with self.assertRaises(StopIteration):
                bal_hanuman.make("2026-12-21", "/tmp/claude-0/s/149384196579/scratchpad/bh-out")
        self.assertNotIn("extra", seen)
