import json
import os
import subprocess
import unittest
import unittest.mock
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
os.environ.setdefault("DEPTH_CAMERA", "off")   # tests never download the depth model
import independent
import bhakti_voice

def fixture():
    def scenes(n, words):
        return [{"text": " ".join(["कथा"] * words), "image": "Room or temple scene " + str(i), "mood": "normal", "layout": [["बिस्तर",5,10,40,50]]} for i in range(n)]
    return {"title":"परीक्षण", "short_title":"कथा", "description":"परीक्षण", "short":scenes(6,15), "long":scenes(30,24)}

class StudioTests(unittest.TestCase):
    def daily_reply(self, **change):
        import rashifal
        words = "सुबह शाम घर दफ़्तर रिश्ते बातचीत योजना मेहनत धैर्य मुस्कान सेवा सपने".split()
        rashi = {sign: {"khas": f"{words[i]} में नई खुशी मिल सकती है", "bache": f"{words[i]} की जल्दबाज़ी से"}
                 for i, sign in enumerate(rashifal.SIGNS)}
        data = {"rashi": rashi, "birthday": "करियर में नए लक्ष्य तय कीजिए।"}
        data.update(change)
        return json.dumps(data, ensure_ascii=False)

    def test_panchang_facts(self):
        import panchang
        p = panchang.compute("2026-12-06")
        self.assertEqual((p["vaar"], p["paksha"], p["tithi"], p["parv"], p["parv_name"]), ("रविवार", "कृष्ण पक्ष", "त्रयोदशी", "प्रदोष", "रवि प्रदोष"))
        self.assertEqual((p["nakshatra"], p["moon_sign"], p["with_moon"]), ("स्वाति", "तुला", ["शुक्र"]))
        self.assertEqual((p["signs"]["मंगल"], p["signs"]["गुरु"], p["signs"]["शनि"]), ("सिंह", "सिंह", "मीन"))
        self.assertEqual(p["houses"]["मेष"]["moon_house"], 7)
        self.assertIn("जय भोलेनाथ", p["jaykara"]); self.assertIn("जय सूर्य देव", p["jaykara"])
        self.assertIn("जय बजरंगबली", panchang.compute("2026-12-08")["jaykara"])   # मंगलवार
        self.assertIn("जय गुरुदेव", panchang.compute("2026-12-24")["jaykara"])    # गुरुवार
        ranges = panchang.sankranti_ranges(2026)
        self.assertEqual(ranges["मेष"], "14 अप्रैल – 14 मई")
        self.assertEqual(ranges["धनु"], "16 दिसंबर – 13 जनवरी")

    def test_daily_headline_is_true_and_changes(self):
        import datetime
        import panchang, rashifal
        days = [panchang.compute(datetime.date(2026, 12, 9) + datetime.timedelta(days=k)) for k in range(30)]
        heads = [rashifal.headline(p) for p in days]
        for p, (line1, question, ask) in zip(days, heads):
            self.assertFalse(rashifal.missing_glyphs(line1 + question))
            self.assertFalse([w for w in rashifal.FORBIDDEN if w in question], question)    # a question, never a promise
            self.assertTrue(ask.endswith("?") and question.split(" — ")[-1] in ask)   # the voice asks the screen's question
            if question.endswith(rashifal.HEAD_VAAR[p["vaar"]]):          # a weekday line always carries the nakshatra
                self.assertTrue(question.startswith(f"{p['nakshatra']} नक्षत्र का {p['vaar']}"))
            self.assertEqual(line1, f"आज {p['parv_name']}" if p["parv"] else f"आज {p['spoken_date']}, {p['vaar']}")
            if " एक साथ " in question:                     # the yoga it names is really in the sky that day
                names, sign = question.split(" एक साथ ")[0], question.split(" एक साथ ")[1].split(" में")[0]
                for g in names.replace(" और ", ", ").split(", "):
                    self.assertEqual(p["signs"][g], sign, question)
            if question.startswith("चंद्र + "):
                self.assertTrue(p["with_moon"] and all(g in question for g in p["with_moon"]))
            if question.startswith("आज सिर्फ़ "):           # the count is the close's real list
                n = len(rashifal.close_line(p)[1])
                self.assertIn(f"सिर्फ़ {n} राशियों" if n > 1 else "सिर्फ़ एक राशि", question)
            if question.startswith("चंद्रमा आज "):
                self.assertIn(p["moon_sign"], question)
            if question.startswith("उच्च का चंद्रमा"):
                self.assertEqual(p["moon_sign"], "वृषभ")
        for a, b in zip(heads, heads[1:]):
            self.assertNotEqual(a[1], b[1])                   # changes every day
        self.assertGreaterEqual(len({h[1] for h in heads}), 12)
        self.assertTrue(any(" नक्षत्र का " in h[1] for h in heads))
        curious = [h for h in heads if h[1].startswith(("आज सिर्फ़ ", "चंद्रमा आज ")) or h[1] in rashifal.HEAD_CURIOUS
                   or "को धैर्य से चलना है" in h[1]]
        self.assertGreaterEqual(len(curious), len(heads) // 2)              # owner: curiosity leads on most days                      # the weekday lines appear too
        lines = [rashifal.vaar_line(p)[0] for p in days]
        for a, b in zip(lines, lines[7:]):
            self.assertNotEqual(a, b)                          # the same weekday a week later says something else
        self.assertEqual(heads[4][:2], ("आज चतुर्थी", "किस राशि पर ख़ास कृपा?"))   # 13 Dec: a parv leads

    def test_hook_sky_and_close_from_the_panchang(self):
        # owner: the opening names the nakshatra, tithi and grahas; each sign starts with its real sky (no AI)
        import panchang, rashifal
        self.enterContext(patch.object(rashifal, "turn", lambda *a, **k: 0))     # the original way of saying it
        p = panchang.compute("2026-12-09")
        text, card = rashifal.hook_line(p)
        self.assertEqual(text, "आज सिर्फ़ 3 राशियों पर चंद्रमा मेहरबान, क्या आपकी राशि इनमें है?")   # 23 Dec: only the question; the nakshatra is on the card
        self.assertLessEqual(len(text.split()), 16)                              # 22–23 Dec: 10 s and 9 s still openings were too long
        self.assertEqual(card[0], "ज्येष्ठा नक्षत्र")
        self.assertIn("चंद्र + बुध + सूर्य", card[1])                            # the grahas stay on the card
        self.assertIn("आज रवि प्रदोष!", rashifal.hook_line(panchang.compute("2026-12-06"))[0])
        h = p["houses"]
        self.assertEqual(rashifal.graha_line("मेष", h["मेष"], p["with_moon"]), "चंद्रमा आठवें भाव में, स्वामी मंगल पाँचवें में")
        self.assertEqual(rashifal.graha_line("कर्क", h["कर्क"], p["with_moon"]), "आपका स्वामी चंद्रमा पाँचवें भाव में")
        self.assertEqual(rashifal.graha_line("मिथुन", h["मिथुन"], p["with_moon"]), "छठे भाव में चंद्र, बुध, सूर्य साथ")
        self.assertEqual(rashifal.graha_line("तुला", h["तुला"], p["with_moon"]), "स्वामी शुक्र अपनी ही राशि में, चंद्रमा दूसरे भाव में")
        self.assertEqual(rashifal.graha_line("वृश्चिक", h["वृश्चिक"], p["with_moon"]), "चंद्रमा आपकी ही राशि में, स्वामी मंगल दसवें भाव में")
        labels = {s: rashifal.balance(h[s], p["moon_sign"])[0] for s in rashifal.SIGNS}
        self.assertEqual(labels, {"मेष": "सावधानी + साथ", "वृषभ": "मिला-जुला", "मिथुन": "मिला-जुला", "कर्क": "मिला-जुला",
                                  "सिंह": "मिला-जुला", "कन्या": "शुभ", "तुला": "मिला-जुला", "वृश्चिक": "मन संभालें, कर्म मज़बूत",
                                  "धनु": "सावधानी + साथ", "मकर": "शुभ", "कुंभ": "शुभ", "मीन": "धैर्य रखें"})
        self.assertEqual(rashifal.strip(h["वृश्चिक"], p["moon_sign"])[0][0], ("चंद्र: 1ला भाव (नीच)", True))
        self.assertEqual(rashifal.close_line(p), ("तो आज चंद्रमा मेहरबान है — कन्या, मकर और कुंभ पर! " + rashifal.CLOSE_TAIL,
                                                  ["कन्या", "मकर", "कुंभ"]))
        # upay: twelve different on a day, and a sign never gets the same one within 7 days
        from datetime import date, timedelta
        d = date(2026, 12, 10)
        self.assertEqual(len({rashifal.upay_for(s, d) for s in rashifal.SIGNS}), 12)
        for s in rashifal.SIGNS:
            week = [rashifal.upay_for(s, d + timedelta(k)) for k in range(7)]
            self.assertEqual(len(set(week)), 7)
        for items in rashifal.UPAY_GRAHA.values():
            for u in items:
                self.assertEqual(rashifal.missing_glyphs(u), [], u)
                self.assertFalse(any(w in u for w in rashifal.FORBIDDEN), u)

    def test_daily_edition(self):
        # order per sign: graha → ख़ास → बचें → उपाय; hook, sky, upay and close by code, ख़ास/बचें by the writer
        import rashifal
        with patch.dict(os.environ, {"SARVAM_API_KEY":"test"}, clear=True), patch.object(rashifal.writer, "sarvam", return_value=(self.daily_reply(), [])):
            with patch.object(rashifal, "LUCKY", False):
                plain = rashifal.plan("2026-12-06")
            edition = rashifal.plan("2026-12-06")
        # owner (16 Dec): one full Short, at most 179 s; owner (19 Dec): plus the ≤55 s lucky-signs Short
        self.assertTrue(rashifal.LUCKY)
        self.assertEqual([x["file"] for x in edition["parts"]], ["short.mp4", "lucky.mp4", "rashi1.mp4", "rashi2.mp4"])
        self.assertEqual([x["file"] for x in plain["parts"]], ["short.mp4", "rashi1.mp4", "rashi2.mp4"])
        self.assertNotIn("lucky", plain)
        self.assertFalse(rashifal.WIDE)
        self.assertEqual(independent.part_max(plain, "short"), 179.0)
        # owner: "ek m he karni hai, time 2.5 min" — one Short with all twelve signs and the birthday special
        one = edition["short"]
        self.assertEqual([s["kind"] for s in one], ["hook"] + ["sign"] * 12 + ["birthday", "end"])
        # the lucky Short is still there behind its switch
        self.assertEqual([x["file"] for x in edition["parts"]], ["short.mp4", "lucky.mp4", "rashi1.mp4", "rashi2.mp4"])
        # owner: a short "आज की 3 भाग्यशाली राशियाँ" Short beside the full one — only signs both rules call शुभ
        lucky = edition["lucky"]
        best = [x["file"] and x["signs"] for x in edition["parts"] if x.get("lucky")][0]
        self.assertTrue(1 <= len(best) <= 3)
        self.assertEqual(sorted(best), sorted(rashifal.lucky_signs(rashifal.writer_prompt("2026-12-06")[0])))   # 23 Dec: the same signs
        self.assertEqual([s["kind"] for s in lucky], ["hook"] + ["sign"] * len(best) + ["end"])
        self.assertEqual([s["sign"] for s in lucky if s["kind"] == "sign"], best)
        for s in lucky[1:-1]:
            full = next(x for x in one if x.get("sign") == s["sign"])
            # owner (15 Dec): the lucky Short ≤ 55 s — the sign name, the good news and the upay; "बचें" only in the full video
            self.assertTrue(s["brief"])
            self.assertEqual(s["spoken"][0], f"{s['sign']} वालों,"); self.assertEqual(s["spoken"][2], full["spoken"][3])
            self.assertNotIn(s["sky"], s["text"])                                 # the planets stay on the card only
            self.assertNotIn(full["spoken"][2], s["text"])
            self.assertLess(len(s["text"]), len(full["text"]))
        self.assertIn("भाग्यशाली", lucky[0]["text"]); self.assertIn("कमेंट", lucky[-1]["text"]); self.assertNotIn("सब्सक्राइब", lucky[-1]["text"])
        self.assertTrue(all(x["image"].startswith("@lucky-") for x in lucky))
        for text in [", ".join(best), *lucky[0]["head"], lucky[0]["title"], *lucky[-1]["rows"], lucky[-1]["title"]]:
            self.assertEqual(rashifal.missing_glyphs(text), [], text)      # every card text can be drawn
        self.assertEqual([s["sign"] for s in one if s["kind"] == "sign"], rashifal.SIGNS)
        self.assertNotIn("भाग एक", one[0]["text"] + one[-1]["text"])
        self.assertIn("आज रवि प्रदोष!", one[0]["text"]); self.assertEqual(one[0]["title"], "स्वाति नक्षत्र")   # 23 Dec: nakshatra on the card
        mesh = one[1]
        self.assertEqual(mesh["spoken"][1:3], ["सुबह में नई खुशी मिल सकती है,", "बस सुबह की जल्दबाज़ी से बचना।"])
        self.assertEqual(mesh["spoken"][3], f"उपाय है {rashifal.upay_for('मेष', __import__('datetime').date(2026, 12, 6))}।")
        self.assertEqual(mesh["text"], " ".join(mesh["spoken"])); self.assertEqual(mesh["graha"], "मंगल")
        self.assertIn("कल फिर मिलते हैं", one[-1]["text"])
        self.assertEqual((one[-2]["title"], one[-2]["line"]), ("आज आपका जन्मदिन है?", "करियर में नए लक्ष्य तय कीजिए।"))
        self.assertEqual(one[-2]["short_text"], "जन्मदिन की हार्दिक शुभकामनाएँ!")
        self.assertIn("🎂 जन्मदिन विशेष", edition["description"]); self.assertIn("संतुलन का आधार", edition["description"])
        self.assertEqual({s["nak"] for s in one if s["kind"] == "sign"}, {"स्वाति"})
        self.assertTrue(all(s["bhav"] in rashifal.TONES for s in one if s["kind"] == "sign"))
        self.assertIn("क्या आप जानते हैं? स्वाति नक्षत्र के देवता वायु देव हैं", edition["description"])
        self.assertIn("6 दिसंबर 2026", edition["title"]); self.assertIn("कमेंट", edition["pinned_comment"])
        self.assertEqual(edition["readings"]["मेष"], "सुबह में नई खुशी मिल सकती है। सुबह की जल्दबाज़ी से")
        import panchang
        self.assertEqual((len(panchang.NAK_LORD), len(panchang.NAK_DEVTA)), (27, 27))
        self.assertEqual(rashifal.nak_fact({"nakshatra": "उत्तराभाद्रपद", "nak_lord": "शनि", "nak_devta": None}),
                         "उत्तराभाद्रपद नक्षत्र के स्वामी ग्रह शनि हैं।")   # unconfirmed devta: only the swami
        with patch.dict(os.environ, {"SARVAM_API_KEY":"test"}, clear=True), patch.object(rashifal.writer, "sarvam", return_value=(self.daily_reply(birthday="आपको पक्का धन लाभ होगा"), [])):
            fallback = rashifal.plan("2026-12-06")
        self.assertIn(fallback["short"][-2]["line"], rashifal.BIRTHDAY_LINES)          # a guarantee in the wish → safe fixed line
        with TemporaryDirectory() as tmp:
            rashifal.draw_cards(tmp, edition, "short")
            for scene in one:
                self.assertTrue(Path(independent.media.image_file(tmp, scene["image"])).is_file())
        for scene in one:
            for value in [scene.get(k) for k in ("title", "sub", "line", "upay", "khas", "bache", "balance", "nak")] + scene.get("rows", []) + [t for t, _ in scene.get("strip", [])]:
                if value:
                    self.assertEqual(rashifal.missing_glyphs(value), [], value)
        # a reply with no readings fails the run after one call — no retry loop spending the quota
        with patch.dict(os.environ, {"SARVAM_API_KEY":"test"}, clear=True), patch.object(rashifal.writer, "sarvam", return_value=(self.daily_reply(rashi={}), [])) as ai:
            with self.assertRaises(ValueError):
                rashifal.plan("2026-12-06")
            self.assertEqual(ai.call_count, 1)
        def bad(edit):
            reply = json.loads(self.daily_reply()); edit(reply["rashi"]); return reply
        cases = [(lambda r: r["मेष"].update(khas="पुखराज रत्न से धन लाभ ज़रूर मिलेगा"), "मेष"),
                 (lambda r: r["मेष"].update(bache=""), "मेष"),
                 (lambda r: [v.update(khas=r["मेष"]["khas"]) for v in r.values()], "own reading"),
                 (lambda r: [v.update(khas=f"{'क' * (k + 1)} में सफलता मिलेगी") for k, v in enumerate(r.values())], "promises")]
        for edit, msg in cases:
            with self.assertRaisesRegex(ValueError, msg):
                rashifal._check(bad(edit))
        reply = json.loads(self.daily_reply())
        with self.assertRaisesRegex(ValueError, "yesterday"):
            rashifal._check(reply, previous={"मेष": rashifal._reading(reply["rashi"]["मेष"])})
        self.assertIsNone(rashifal._check(reply, previous={"जन्मदिन": reply["birthday"]})[1])   # yesterday's wish is not reused

    def test_rashifal_writer_backup_is_cloudflare(self):
        # Gemini busy → Cloudflare Workers AI (existing image account) → only then the paid Sarvam
        import rashifal
        env = {"CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "t", "SARVAM_API_KEY": "s"}
        with patch.dict(os.environ, env, clear=True), patch.object(rashifal.writer, "cloudflare", return_value=(self.daily_reply(), "@cf/x")) as cf, \
                patch.object(rashifal.writer, "sarvam") as sv:
            self.assertIn("rashi", rashifal._ask("x"))
        self.assertEqual((cf.call_count, sv.call_count), (1, 0))
        with patch.dict(os.environ, env, clear=True), patch.object(rashifal.writer, "cloudflare", side_effect=RuntimeError("quota")), \
                patch.object(rashifal.writer, "sarvam", return_value=(self.daily_reply(), [])) as sv:
            rashifal._ask("x")
        self.assertEqual(sv.call_count, 1)
        reply = {"result": {"response": self.daily_reply()}, "success": True}
        with patch.object(rashifal.writer, "_post", return_value=reply) as post:
            text, model = rashifal.writer.cloudflare("x", "acc", "tok")
        self.assertIn("rashi", text); self.assertIn("/accounts/acc/ai/run/@cf/", post.call_args[0][0])

    def test_rashifal_repairs_only_bad_readings(self):
        # a writer that misses the word limit for one sign is asked to rewrite just that sign
        import rashifal
        reply = json.loads(self.daily_reply())
        reply["rashi"]["मेष"]["khas"] = "आज बहुत अच्छा दिन है " * 5
        fix = json.dumps({"rashi": {"मेष": [{"khas": "x", "bache": "y"}, {"khas": "साहस से रुका काम बन सकता है", "bache": "बेवजह बहस से"}]}}, ensure_ascii=False)
        with patch.dict(os.environ, {"SARVAM_API_KEY": "s"}, clear=True), \
                patch.object(rashifal.writer, "sarvam", side_effect=[(json.dumps(reply, ensure_ascii=False), []), (fix, [])]) as sv:
            edition = rashifal.plan("2026-12-06")
        self.assertEqual(sv.call_count, 2); self.assertIn("25 शब्द", sv.call_args[0][0])
        self.assertEqual(edition["readings"]["मेष"], "साहस से रुका काम बन सकता है। बेवजह बहस से")
        # a bare repair reply (Llama drops the outer key) is still understood
        self.assertEqual(rashifal._json_rashi('{"मेष": [{"khas": "x"}]}'), {"rashi": {"मेष": [{"khas": "x"}]}})
        # Gemini's daily quota (429) is not waited for: straight to the backup
        rashifal._GEMINI_DOWN = False
        with patch.dict(os.environ, {"GEMINI_API_KEY": "g", "SARVAM_API_KEY": "s"}, clear=True), \
                patch.object(rashifal.writer, "gemini_plain", side_effect=rashifal.writer.ApiError("generativelanguage.googleapis.com error 429: quota", 429)) as gm, \
                patch.object(rashifal.writer, "sarvam", return_value=(self.daily_reply(), [])), patch("time.sleep") as nap:
            rashifal._ask("x"); rashifal._ask("y")
        self.assertEqual((gm.call_count, nap.call_count), (1, 0))
        rashifal._GEMINI_DOWN = False
        # Gemini for Rashifal: one request, no Google Search; a 429 on the asked and the light model is raised at once
        ok = {"candidates": [{"content": {"parts": [{"text": self.daily_reply()}]}}]}
        with patch.object(rashifal.writer, "_post", return_value=ok) as post:
            text, model = rashifal.writer.gemini_plain("x", "k")
        self.assertEqual(post.call_count, 1); self.assertNotIn("tools", post.call_args[0][1]); self.assertEqual(model, "gemini-flash-latest")
        with patch.object(rashifal.writer, "_post", side_effect=rashifal.writer.ApiError("429", 429)) as post:
            with self.assertRaises(rashifal.writer.ApiError):
                rashifal.writer.gemini_plain("x", "k")
        # 24 Dec: the light model has its own free limit, so it is asked once before the 429 is raised
        self.assertEqual(["flash-lite" in c.args[0] for c in post.call_args_list], [False, True])

    def test_style_example_is_attached_and_never_copied(self):
        # owner: "ek script bnao aur use gemini m attached kr dena" — the hand-written day guides the style
        import rashifal
        ex = rashifal.example()
        self.assertEqual(rashifal._check(ex)[1], ex["birthday"])             # the example itself passes every rule
        _, _, _, prompt = rashifal.writer_prompt("2026-12-10")
        self.assertIn(ex["rashi"]["मेष"]["khas"], prompt); self.assertIn("मत दोहराइए", prompt)
        self.assertNotIn(ex["rashi"]["मेष"]["upay"], prompt)                 # upay come from code, not the writer
        copied = json.loads(self.daily_reply())
        copied["rashi"]["मेष"] = {k: ex["rashi"]["मेष"][k] for k in ("khas", "bache")}
        against = rashifal._against("2026-12-10", {})
        self.assertIn("नमूने", rashifal._bad_signs(copied, against)["मेष"])
        with self.assertRaisesRegex(ValueError, "style example"):
            rashifal._check(copied, against)
        self.assertEqual(rashifal._against("2026-12-09", {}), {})            # on its own day it is the script itself

    def test_example_day_uses_the_hand_written_script(self):
        # owner: "Meri likhi script se" — 9 Dec is made from the approved script, zero AI calls
        import rashifal
        ex = rashifal.example()
        with patch.object(rashifal, "_ask", side_effect=AssertionError("no AI call")), \
             patch.object(rashifal, "_repair", side_effect=AssertionError("no AI call")), \
             patch.object(rashifal, "turn", lambda *a, **k: 0):                    # the original way of saying it
            out = rashifal.plan(ex["date"])
        self.assertEqual(out["writer"], "hand-written")
        signs = [s for s in out["short"] if s["kind"] == "sign"]
        for s in signs:
            self.assertEqual((s["khas"], s["bache"], s["upay"]), tuple(ex["rashi"][s["sign"]][k] for k in ("khas", "bache", "upay")))
        self.assertEqual(signs[0]["text"], "मेष वालों, चंद्र आठवें, मंगल पाँचवें। नई सोच काम आ सकती है, बस अचानक फ़ैसलों से बचना। "
                                           "उपाय है हनुमान जी को गुड़-चना।")
        self.assertEqual(signs[2]["text"].split("।")[0], "मिथुन वालों, चंद्र और बुध छठे भाव में")
        self.assertIn("सहकर्मियों से बेहस से बचना", signs[2]["text"])        # spoken spelling (natural "बेहस")
        self.assertEqual(signs[2]["bache"], "सहकर्मियों से बहस")                # the screen keeps the normal word
        self.assertEqual(rashifal.say("मेहनत, मेहरबान, सेहत, बहसबाज़"), "मेह्नत, मेह्रबान, सेह्त, बहसबाज़")
        self.assertEqual(out["short"][-1]["text"], "तो आज चंद्रमा मेह्रबान है — कन्या, मकर और कुंभ पर! " + rashifal.CLOSE_TAIL)

    def test_each_day_is_said_and_drawn_differently(self):
        # owner: "har baar alag tarike se bataen, thumbnail aur background bhi alag" — never the same as yesterday,
        # and every way still says the same true facts
        import numpy as np
        import panchang, rashifal, rashifal_3d
        days = [panchang.compute(f"2026-12-{d:02d}") for d in range(10, 15)]
        hooks = [rashifal.hook_line(p)[0] for p in days]
        for p, text in zip(days, hooks):
            self.assertEqual(rashifal.hook_line(p)[1][0], p["nakshatra"] + " नक्षत्र")   # 23 Dec: on the card, not spoken
            self.assertIn(rashifal.headline(p)[2], text)
        for p, text in zip(days, hooks):                                           # curiosity first, never a greeting
            self.assertTrue(text.startswith(rashifal.headline(p)[2]))
            self.assertFalse(any(text.startswith(g) for g in rashifal.GREETINGS))
            self.assertFalse(any(w in text for w in rashifal.FORBIDDEN))
        self.assertTrue(all(a != b for a, b in zip(hooks, hooks[1:])))            # never the same opening two days running
        designs = []
        for p in days:
            rashifal_3d.set_day(p["date"])
            designs.append(rashifal_3d.design())
            frame = rashifal_3d.day_frame(1.0)
            self.assertEqual(frame.size, (1080, 1920))
        self.assertTrue(all(a != b for a, b in zip(designs, designs[1:])))
        rashifal_3d.set_day(days[-1]["date"])
        start = rashifal_3d.DAY["n"]
        week = []
        for n in range(start, start + len(rashifal_3d.DESIGNS)):                 # every shape once in six days
            rashifal_3d.set_day(n)
            week.append(rashifal_3d.design())
            self.assertEqual(rashifal_3d.day_frame(0.5).size, (1080, 1920))
        self.assertEqual(sorted(week), sorted(rashifal_3d.DESIGNS))
        tails = [rashifal.close_tail(p) for p in days]
        self.assertTrue(all(a != b for a, b in zip(tails, tails[1:])))
        ways = [rashifal.turn(p, len(rashifal.SIGN_WAYS), 0) for p in days]
        self.assertTrue(all(a != b for a, b in zip(ways, ways[1:])))
        for way in rashifal.SIGN_WAYS:                                             # all four parts, the facts kept
            parts = way("मेष", "चंद्र आठवें", "नई सोच काम आ सकती है", "जल्दबाज़ी", "गुड़-चना")
            self.assertEqual(len(parts), 4)
            self.assertIn("मेष", parts[0]); self.assertIn("जल्दबाज़ी से", parts[2]); self.assertIn("गुड़-चना", parts[3])
        looks = [rashifal_3d.set_day(p["date"]) for p in days]
        self.assertTrue(all(a != b for a, b in zip(looks, looks[1:])))
        rashifal_3d.set_day("2026-12-10")
        one = np.asarray(rashifal_3d.wheel_frame(0.0).convert("RGB"), dtype=float)
        rashifal_3d.set_day("2026-12-11")
        two = np.asarray(rashifal_3d.wheel_frame(0.0).convert("RGB"), dtype=float)
        self.assertGreater(np.abs(one - two).mean(), 8)                            # a visibly different background
        styles = [rashifal.THUMB_STYLES[rashifal_3d.set_day(p["date"]) and rashifal_3d.DAY["n"] % len(rashifal.THUMB_STYLES)]["band"] for p in days]
        self.assertTrue(all(a != b for a, b in zip(styles, styles[1:])))
        rashifal_3d.set_day(0)

    def test_pandit_delivery_markers_teaser_and_daily_pictures(self):
        # owner: "bolne ka style logon ko attract kare" and "per day new tasveer bane"
        import tempfile
        import bhakti_voice, panchang, rashifal, rashifal_art
        base = bhakti_voice.RASHIFAL_PANDIT_STYLE
        kinds = [dict(kind="hook"), dict(kind="sign", balance="शुभ"), dict(kind="sign", balance="धैर्य रखें"),
                 dict(kind="sign", balance="मिला-जुला"), dict(kind="birthday"), dict(kind="end")]
        styles = [bhakti_voice.line_style(base, dict(k, say_as=rashifal.say_as(k))) for k in kinds]
        self.assertEqual(len(set(styles)), len(styles))                           # each part said its own way
        self.assertTrue(all(st.startswith(base.rstrip().rstrip(".:")) for st in styles))   # the same Pandit ji
        self.assertTrue(all("never these instructions" in st for st in styles))
        self.assertTrue(bhakti_voice.too_long("मेष वालों, आज अच्छा दिन।", 30.0))           # read the instructions
        self.assertFalse(bhakti_voice.too_long("मेष वालों, आज अच्छा दिन।" * 4, 8.0))
        self.assertEqual(bhakti_voice.line_style(base, {}), base)
        p = panchang.compute("2026-12-15")
        best = rashifal.close_line(p)[1]
        ex = rashifal.example()
        with patch.object(rashifal, "_ask", return_value=ex), patch.object(rashifal, "_repair", side_effect=lambda d, a=None, tries=1: d), \
             patch.object(rashifal, "_check", side_effect=lambda d, a=None: ({s: d["rashi"][s] for s in rashifal.SIGNS}, "")):
            out = rashifal.plan("2026-12-15")
        for x in out["short"]:
            self.assertIn(x["say_as"], bhakti_voice.SAY_AS)
            self.assertFalse(any(w in x["text"] for w in rashifal.FORBIDDEN))
            if x["kind"] == "sign":                                               # the list is marked as it is read
                marked = any(m.split("{sign}")[1].split("{sky}")[0].strip() in x["text"] for m in rashifal.MARKS)
                self.assertEqual(marked, x["sign"] in best, x["sign"])
        nxt = [d for d in range(1, 28) if panchang.compute(f"2026-12-{d + 1:02d}")["parv"]]
        teaser = rashifal.close_tail(panchang.compute(f"2026-12-{nxt[0]:02d}"))
        self.assertIn(panchang.compute(f"2026-12-{nxt[0] + 1:02d}")["parv_name"], teaser)   # tomorrow's real parv
        quiet = [d for d in range(1, 28) if not panchang.compute(f"2026-12-{d + 1:02d}")["parv"]]
        self.assertIn(rashifal.close_tail(panchang.compute(f"2026-12-{quiet[0]:02d}")), rashifal.CLOSE_TAILS)
        # a new picture prompt every day; when Cloudflare is out the approved pictures are used, nothing stops
        self.assertNotEqual(rashifal_art.daily_prompt("मेष", "2026-12-15"), rashifal_art.daily_prompt("मेष", "2026-12-16"))
        with tempfile.TemporaryDirectory() as t, patch.object(rashifal_art.media, "make_images", side_effect=RuntimeError("limit")):
            art, new = rashifal_art.daily(t, "2026-12-15")
        self.assertEqual(new, 0)
        self.assertEqual(art, {s: rashifal_art.asset(s) for s in rashifal.SIGNS})

    def test_one_sign_shorts(self):
        # 23 Dec channel review: one-sign 15–25 s Shorts win on channels like ours; two a day, a good and a careful one
        import rashifal
        ex = rashifal.example()
        pairs = []
        for day in ("2026-12-15", "2026-12-23", "2026-12-24"):
            with patch.object(rashifal, "_ask", return_value=ex), patch.object(rashifal, "_repair", side_effect=lambda d, a=None, tries=1: d), \
                 patch.object(rashifal, "_check", side_effect=lambda d, a=None: ({s: d["rashi"][s] for s in rashifal.SIGNS}, "")):
                out = rashifal.plan(day)
            parts = {x["key"]: x for x in out["parts"]}
            self.assertIn("rashi1", parts); self.assertIn("rashi2", parts)
            pair = [parts["rashi1"]["signs"][0], parts["rashi2"]["signs"][0]]
            self.assertNotEqual(pair[0], pair[1]); pairs.append(pair)
            for k in ("rashi1", "rashi2"):
                scenes, part = out[k], parts[k]
                self.assertEqual([x["kind"] for x in scenes], ["hook", "sign", "end"])
                self.assertTrue(part["title"].startswith(part["signs"][0] + " राशि"))
                self.assertIn(part["signs"][0], scenes[0]["text"])
                self.assertTrue(scenes[1]["text"].startswith("चंद्र"))       # no "अब मेष…" bridge from the full video
                self.assertIn("कमेंट", scenes[-1]["text"]); self.assertNotIn("सब्सक्राइब", scenes[-1]["text"])
                self.assertLessEqual(len(" ".join(x["text"] for x in scenes)), 230)   # about 20 s of voice
                self.assertTrue(all(x["image"].startswith(f"@{k}-") for x in scenes))
                self.assertEqual(independent.part_max(out, k), rashifal.RASHI_MAX)
        self.assertNotEqual(pairs[1], pairs[2])                                # not yesterday's pair

    def test_no_picture_held_over_8s_and_a_short_lucky_end(self):
        # owner (22 Dec): every sign sat on one picture for 9–16 s; each sign now changes to its graha part-way
        import full_review, panchang, rashifal
        ex = rashifal.example()
        for day in ("2026-12-15", "2026-12-23"):
            with patch.object(rashifal, "_ask", return_value=ex), patch.object(rashifal, "_repair", side_effect=lambda d, a=None, tries=1: d), \
                 patch.object(rashifal, "_check", side_effect=lambda d, a=None: ({s: d["rashi"][s] for s in rashifal.SIGNS}, "")):
                out = rashifal.plan(day)
            signs = [x for x in out["short"] if x["kind"] == "sign"]
            self.assertTrue(all(x["image2"] != x["image"] and x["switches"] and len(x["text"]) / (len(x["switches"]) + 1) <= rashifal.PICTURE_CHARS for x in signs), day)
            self.assertEqual(full_review.holds(out, rashifal.MAX_SECONDS), [], day)
            self.assertNotEqual(full_review.holds({"short": [dict(x, image2=None) for x in out["short"]]}, rashifal.MAX_SECONDS), [])
            lucky = out.get("lucky") or []
            if lucky:
                self.assertEqual(lucky[-1]["slot"], rashifal.LUCKY_END_SLOT)
                self.assertLessEqual(len(lucky[-1]["text"].split()), 10)   # about 3.5 s even with a three-word jaykara
                self.assertEqual(lucky[1]["image2"], "@lucky-1-two")          # 23 Dec v12: the lucky sign shows its graha too

    def test_short_opening_short_end_same_signs_bigger_text(self):
        # 23 Dec full watch: ॐ card 7 s / 6 s at the start, a 6 s lucky end, 4 signs vs 3, small बचें/उपाय
        import rashifal
        ex = rashifal.example()
        for day in ("2026-12-15", "2026-12-23"):
            with patch.object(rashifal, "_ask", return_value=ex), patch.object(rashifal, "_repair", side_effect=lambda d, a=None, tries=1: d), \
                 patch.object(rashifal, "_check", side_effect=lambda d, a=None: ({s: d["rashi"][s] for s in rashifal.SIGNS}, "")):
                out = rashifal.plan(day)
            p = rashifal.panchang.compute(rashifal.date.fromisoformat(day))
            hook = out["short"][0]
            self.assertLessEqual(len(hook["text"]), 60, day)
            self.assertTrue(hook.get("switches") and hook["image2"] != hook["image"], day)
            lucky = out.get("lucky") or []
            if lucky:
                self.assertLessEqual(len(lucky[0]["text"]), 40, day)
                self.assertTrue(lucky[0].get("switches"), day)
                end_row = out["short"][-1]["rows"][0]
                same = [s for s in rashifal.SIGNS if s in rashifal.lucky_signs(p)]
                self.assertEqual(end_row, "आज ख़ास: " + rashifal._join(same), day)
                self.assertEqual(sorted(x["sign"] for x in lucky if x["kind"] == "sign"), sorted(same), day)
        for line in rashifal.LUCKY_END:
            self.assertLessEqual(len(line.replace("{jay}", "").split()), 5)
        self.assertGreaterEqual(rashifal.BACHE_PX[1], 36)
        self.assertGreaterEqual(rashifal.UPAY_PX[1], 34)
        sign = next(x for x in out["short"] if x["kind"] == "sign")
        layers = dict(rashifal.sign_overlay_parts(dict(sign, upay="ॐ नमो भगवते वासुदेवाय का जप", bache="अनावश्यक बहस से"), "23 दिसंबर 2026", "बुधवार"))
        for name in ("khas", "bache", "upay"):
            box = layers[name].getchannel("A").getbbox()
            self.assertLessEqual(box[3], 1545, name)
        self.assertLess(layers["khas"].getchannel("A").getbbox()[3], layers["bache"].getchannel("A").getbbox()[1] + 4)

    def test_bache_names_a_thing_to_avoid(self):
        # 23 Dec (Groq) review: bache with verbs or good advice became "… रहें से बचना" / "बचें: समय का सदुपयोग"
        import rashifal
        for bad in ("समय का सदुपयोग", "संतुलन बनाए रखें", "धैर्य", "अतिरिक्त ऋण से दूर रहें", "अधिक भरोसे से बचें", "बहस न करें"):
            self.assertIsNotNone(rashifal._bache_problem(bad), bad)
        for good in ("जल्दबाज़ी", "कड़वी बातें", "अनावश्यक बहस से", "उधार का लेन-देन", "अधीर निर्णय से", "झूठी सलाह से", "मेहनत की जल्दबाज़ी से", "ध्यान भटकने से"):
            self.assertIsNone(rashifal._bache_problem(good), good)
        ex = rashifal.example()
        self.assertTrue(all(rashifal._bache_problem(ex["rashi"][s]["bache"]) is None for s in rashifal.SIGNS))
        # 23 Dec v4 (Gemini 4/10): "धीरे बढ़ से बचें", "विवादों में उलझना से बचें"; khas cut short before "है"
        for bad in ("धीरे बढ़", "परिवारिक विवादों में उलझना", "अत्यधिक बचत की कोशिश"):
            self.assertIsNotNone(rashifal._bache_problem(bad), bad)
        for good in ("विवादों में उलझने", "अधिक अधिकार जताने", "किसी घटना से"):
            self.assertIsNone(rashifal._bache_problem(good), good)
        got = rashifal._json_rashi('{"rashi": {"मेष": {"khas": "छोटे\u2011छोटे काम\u00a0आसान", "bache": "x"}}}')
        self.assertEqual(got["rashi"]["मेष"]["khas"], "छोटे-छोटे काम आसान")        # 23 Dec v10: card font
        self.assertEqual(rashifal.whole_khas("लाभ का अवसर मिल सकता।"), "लाभ का अवसर मिल सकता है")
        self.assertEqual(rashifal.bache_spoken("बिना कारण झगड़ा"), "बिना कारण झगड़े से बचना")      # 23 Dec v11
        for bookish in ({"khas": "विवेचनशील विचारों से समाधान संभव है", "bache": "जल्दबाज़ी"},
                        {"khas": "मेहनत से लाभ संभव है", "bache": "असंगतता"}):          # 23 Dec v12
            self.assertIn("कठिन", rashifal._sign_problem(bookish))
        ex = rashifal.example()
        self.assertTrue(all(rashifal._sign_problem(ex["rashi"][s]) is None for s in rashifal.SIGNS))
        self.assertEqual(rashifal.bache_spoken("कड़वी बातें", "बचें"), "कड़वी बातों से बचें")
        self.assertEqual(rashifal.bache_spoken("छोटी ग़लतियाँ"), "छोटी ग़लतियों से बचना")
        self.assertEqual(rashifal.bache_spoken("अचानक फ़ैसलों से"), "अचानक फ़ैसलों से बचना")
        self.assertEqual(rashifal.bache_spoken("जल्दबाज़ी"), "जल्दबाज़ी से बचना")
        self.assertEqual(rashifal.whole_khas("तरक्की संभव"), "तरक्की संभव है")
        self.assertEqual(rashifal.whole_khas("धर्मिक कार्यों में सहयोग की संभावना"), "धार्मिक कार्यों में सहयोग की संभावना है")
        for bad in ("बिना संवाद के", "बिना समझौते के"):        # 23 Dec v5
            self.assertIsNotNone(rashifal._bache_problem(bad), bad)

    def test_hindi_editor_reads_before_voicing(self):
        import rashifal
        data = {"rashi": {s: {"khas": "मित्रों से लाभ मिल सकता है", "bache": "कड़वी बातें"} for s in rashifal.SIGNS}}
        data["rashi"]["मेष"]["bache"] = "बिना जरूरत के बाधा"
        import writer
        asked = []
        def groq(prompt, key):
            asked.append(prompt)
            return json.dumps({"rashi": {s: ("अर्थ साफ़ नहीं" if s == "मेष" else "ठीक") for s in rashifal.SIGNS}},
                              ensure_ascii=False), "m"
        with patch.dict(os.environ, {"GROQ_API_KEY": "K"}), patch.object(rashifal, "_GROQ_DOWN", False):
            with patch.object(writer, "groq", side_effect=groq):
                self.assertEqual(list(rashifal._proofread(data, sleep=lambda s: None)), ["मेष"])
            with patch.object(writer, "groq", side_effect=RuntimeError("down")):      # unread is never "fine"
                self.assertIsNone(rashifal._proofread(data, sleep=lambda s: None))
        with patch.dict(os.environ, {"GROQ_API_KEY": "K"}), patch.object(rashifal, "_GROQ_DOWN", True):
            self.assertIsNone(rashifal._proofread(data, sleep=lambda s: None))      # 23 Dec v6: skipped is unread
        self.assertIn("'बस … से बचना' बोलचाल का सही", asked[0])
        self.assertIn("बस बिना जरूरत के बाधा से बचना।", asked[0])
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            self.assertEqual(rashifal._proofread(data), {})          # no free editor: never the paid writer
        # the editor's own correction is taken; a bare complaint goes to one rewrite, then is read again
        answers = iter([{"वृषभ": {"khas": "मेहनत से तरक्की संभव है", "bache": "अति उत्साह"}, "मेष": "संपादक: अर्थ साफ़ नहीं"}, {}])
        rewrite = {"rashi": {"मेष": [{"khas": "नए विचारों से आय संभव है", "bache": "अचानक ख़र्च"}]}}
        with patch.object(rashifal, "_proofread", side_effect=lambda d: next(answers)), \
             patch.object(rashifal, "_ask", return_value=rewrite):
            out = rashifal._edit(json.loads(json.dumps(data, ensure_ascii=False)))
        self.assertEqual((out["rashi"]["वृषभ"]["bache"], out["rashi"]["मेष"]["bache"]), ("अति उत्साह", "अचानक ख़र्च"))
        # 23 Dec v9: still flagged or unread → the video is still made, the lines are marked for the reviewer
        with patch.object(rashifal, "_proofread", return_value={"मेष": "संपादक: ग़लत"}), \
             patch.object(rashifal, "_ask", return_value={"rashi": {}}):
            self.assertIn("मेष", rashifal._edit(json.loads(json.dumps(data, ensure_ascii=False)))["rashi"])
        with patch.object(rashifal, "_proofread", return_value=None):
            self.assertIs(rashifal._edit(data), data)
        fix = {"rashi": {"मेष": [{"khas": "नए विचारों से आय संभव है", "bache": "अचानक ख़र्च"}]}}
        with patch.object(rashifal, "_ask", return_value=fix):
            out = rashifal._repair(data, extra={"मेष": "संपादक: अर्थ साफ़ नहीं"})
        self.assertEqual(out["rashi"]["मेष"]["bache"], "अचानक ख़र्च")

    def test_rashifal_cache_follows_the_writer_code(self):
        import rashifal
        from pathlib import Path
        topic = rashifal.PREFIX + "2026-12-23"
        one = independent.cache_identity("sanatan", topic, "short")
        with patch.object(Path, "read_bytes", return_value=b"changed writer"):
            self.assertNotEqual(independent.cache_identity("sanatan", topic, "short"), one)

    def test_copy_reason_shows_the_sentence_to_avoid(self):
        import rashifal
        v = {"khas": "मित्रों के साथ लाभ का योग बन सकता है", "bache": "कड़वी बातें"}
        data = {"rashi": {s: dict(v, khas=f"{s} में नए काम से लाभ संभव है {i}") for i, s in enumerate(rashifal.SIGNS)}}
        data["rashi"]["मीन"] = v
        bad = rashifal._bad_signs(data, {"मीन": [rashifal._reading(v)]})
        self.assertIn("मित्रों के साथ लाभ", bad["मीन"])                 # 23 Dec v13: the writer sees what not to repeat

    def test_groq_waits_out_a_minute_limit_once(self):
        import writer
        waits, calls = [], []
        def post(url, body, headers):
            calls.append(body["model"])
            if len(calls) == 1:
                raise writer.ApiError('api.groq.com error 429: {"error":{"message":"Rate limit ... tokens per minute (TPM): '
                                      'Limit 8000, Used 6519. Please try again in 12.5s."}}', 429)
            return {"choices": [{"message": {"content": "ok"}}]}
        self.assertEqual(writer.groq("p", "K", post=post, models=["a", "b"], sleep=waits.append), ("ok", "a"))
        self.assertEqual((calls, waits), (["a", "a"], [13.5]))
        self.assertIsNone(writer.groq_wait(writer.ApiError("429 tokens per day (TPD)", 429)))
        self.assertIsNone(writer.groq_wait(OSError("x")))
        bodies = []
        def empty_then_ok(url, body, headers):          # 23 Dec v8: gpt-oss thought away every token
            bodies.append(body)
            return {"choices": [{"message": {"content": "" if len(bodies) == 1 else "ok"}}]}
        self.assertEqual(writer.groq("p", "K", post=empty_then_ok, models=["openai/gpt-oss-120b"], sleep=waits.append),
                         ("ok", "openai/gpt-oss-120b"))
        self.assertEqual((bodies[0]["reasoning_effort"], bodies[0]["include_reasoning"]), ("low", False))

    def test_year_rashifal_in_the_3d_look(self):
        # owner (22 Dec): "rashifal 2027 banao" — no drawn people (faces changed), no picture held over 3.5 s
        self.assertEqual(independent.varsh_sign("वर्ष राशिफल: कर्क 2027"), ("कर्क", "2027"))
        self.assertEqual(independent.varsh_sign("मासिक राशिफल: मेष जनवरी 2027"), ("मेष", "2027"))
        self.assertEqual(independent.varsh_graha("मार्च से शनि और फिर गुरु", "कर्क"), "शनि")
        self.assertEqual(independent.varsh_graha("राहु का असर", "कर्क"), "चंद्र")      # no 3D राहु: the sign's lord
        layer = independent.varsh_layer("कर्क राशि वालों, 2027 में आपकी किस्मत का सबसे बड़ा मोड़ कब आएगा?", "कर्क", "2027")
        box = layer.getchannel("A").getbbox()
        self.assertTrue(160 <= box[1] and box[3] <= 1545, box)                        # inside the Shorts safe zone
        calls = []
        with patch("rashifal_3d.wheel_segment", side_effect=lambda *a, **k: calls.append(("wheel", k["switches"]))), \
             patch("rashifal_3d.sign_segment", side_effect=lambda *a, **k: calls.append(("sign", k["switches"]))):
            for i in range(3):
                independent.varsh_clip({"text": "शनि का असर"}, "a.wav", 7.5, "c.mp4", i, 3, "कर्क", "2027", 0.0)
        self.assertEqual([c[0] for c in calls], ["wheel", "sign", "wheel"])
        self.assertTrue(all(len(sw) == 2 for _, sw in calls))                          # 7.5 s → three pictures

    def test_groq_writes_first_and_falls_through(self):
        import writer, rashifal
        have = {"data": [{"id": "llama-3.3-70b-versatile"}, {"id": "whisper-large-v3"}, {"id": "openai/gpt-oss-120b"}]}
        self.assertEqual(writer.groq_models("K", get=lambda url: have), ["openai/gpt-oss-120b", "llama-3.3-70b-versatile"])
        calls = []
        def post(url, body, headers):
            calls.append(body["model"])
            assert headers["Authorization"] == "Bearer K" and url.endswith("/chat/completions")
            if body["model"] == "a":
                raise OSError("busy")
            return {"choices": [{"message": {"content": '{"ok": 1}'}}]}
        self.assertEqual(writer.groq("p", "K", post=post, models=["a", "b"]), ('{"ok": 1}', "b"))
        self.assertEqual(calls, ["a", "b"])
        with self.assertRaises(RuntimeError):
            writer.groq("p", "K", post=post, models=[])
        # Rashifal asks Groq before Gemini when the key is there
        old = (writer.groq, writer.gemini_plain, os.environ.get("GROQ_API_KEY"), rashifal._GROQ_DOWN, rashifal._GEMINI_DOWN)
        try:
            os.environ["GROQ_API_KEY"] = "K"
            rashifal._GROQ_DOWN = rashifal._GEMINI_DOWN = False
            writer.groq = lambda prompt, key: ('{"मेष": "x"}', "m")
            writer.gemini_plain = lambda *a, **k: self.fail("Gemini must not be asked when Groq answers")
            self.assertIn("मेष", json.dumps(rashifal._ask("p"), ensure_ascii=False))
        finally:
            writer.groq, writer.gemini_plain = old[0], old[1]
            rashifal._GROQ_DOWN, rashifal._GEMINI_DOWN = old[3], old[4]
            if old[2] is None:
                os.environ.pop("GROQ_API_KEY", None)
            else:
                os.environ["GROQ_API_KEY"] = old[2]

    def test_year_short_script_shows_its_picture_changes(self):
        import full_review, rashi_varsh
        p = {"short": [{"image": f"@s-{i}", "text": "मेष राशि 2027 का सबसे बड़ा बदलाव जून में शनि के पहले भाव में प्रवेश से आएगा।"} for i in range(8)]}
        self.assertNotEqual(full_review.holds({"short": [dict(x) for x in p["short"][:1]] * 1}, 30), [])
        independent.varsh_marks(p)
        self.assertEqual(full_review.holds(p, 51.3), [])
        self.assertIn("मान्यता है कि", rashi_varsh.RULES)

    def test_bridges_keep_people_listening_and_go_first_when_time_is_tight(self):
        # owner: "log dhyan se sunen shuru se last tak" — two true bridges in the full Short, none in the lucky one
        import bhakti_voice, panchang, rashifal
        p = panchang.compute("2026-12-15")
        best = rashifal.close_line(p)[1]
        ex = rashifal.example()
        with patch.object(rashifal, "_ask", return_value=ex), patch.object(rashifal, "_repair", side_effect=lambda d, a=None, tries=1: d), \
             patch.object(rashifal, "_check", side_effect=lambda d, a=None: ({s: d["rashi"][s] for s in rashifal.SIGNS}, "")):
            with patch.object(rashifal, "LUCKY", True):
                out = rashifal.plan("2026-12-15")
        signs = [x for x in out["short"] if x["kind"] == "sign"]
        bridged = [i for i, x in enumerate(signs) if x.get("bridge")]
        self.assertEqual(bridged, list(rashifal.BRIDGE_AT))
        for i in bridged:
            x = signs[i]
            left = [s for s in rashifal.SIGNS[i:] if s in best]
            if left:                                                     # the count is the real one
                self.assertIn(rashifal.NUMBER[len(left) - 1], x["bridge"])
            self.assertTrue(x["spoken"][0].startswith(x["bridge"]))
            self.assertEqual(len(x["spoken"]), 4)                        # the cards still reveal with the voice
            self.assertFalse(any(w in x["text"] for w in rashifal.FORBIDDEN))
        self.assertFalse(any(x.get("bridge") for x in out["lucky"]))
        self.assertNotEqual(rashifal.bridge(p, 4, best), rashifal.bridge(panchang.compute("2026-12-16"), 4, best))
        self.assertEqual(rashifal.bridge(p, 3, best), "")
        # time is tight: the Pandit voice keeps going without the bridges, before giving up on Pandit ji
        every = [l for k in ("short",) for l in out[k]]
        calls = []

        def voices(folder, lines, profile, **kw):
            calls.append((profile, sum(1 for l in lines if l.get("bridge"))))
            bhakti_voice.LAST_PROVIDER = "gemini-algenib-pandit"
            return [("v.wav", 1.0)] * len(lines)
        fits = iter([ValueError("long"), None])

        def fit(*a, **kw):
            r = next(fits)
            if r:
                raise r
        with patch.object(independent.bhakti_voice, "make_voices", side_effect=voices), \
             patch.object(independent.rashifal, "fit_slots", side_effect=fit):
            _, profile = independent.rashifal_voices(Path("/tmp"), out, ["short"], every)
        self.assertEqual(profile, "pandit-rashifal")
        self.assertEqual(calls, [("pandit-rashifal", 2), ("pandit-rashifal", 0)])
        self.assertFalse(any(x.get("bridge") for x in out["short"]))
        self.assertTrue(all(x["kind"] != "sign" or rashifal.say(x["spoken"][0]) in x["text"] for x in out["short"]))
        # still too long for 179 s (16 Dec: 190 s even at Madhur's fastest): the planets go to the cards, the Pandit
        # voice stays, every reading is still spoken in full
        calls.clear()
        fits = iter([ValueError("long"), None])
        with patch.object(independent.bhakti_voice, "make_voices", side_effect=voices), \
             patch.object(independent.rashifal, "fit_slots", side_effect=fit):
            _, profile = independent.rashifal_voices(Path("/tmp"), out, ["short"], every)
        self.assertEqual(profile, "pandit-rashifal")
        self.assertEqual([c[0] for c in calls], ["pandit-rashifal"] * 2)
        signs = [x for x in out["short"] if x["kind"] == "sign"]
        for x in signs:
            self.assertTrue(x["sky_dropped"]); self.assertEqual(x["spoken"][0], f"{x['sign']} वालों,")
            self.assertEqual(len(x["spoken"]), 4)
            self.assertTrue(x["sky"]); self.assertNotIn(x["sky"], x["text"])   # the card keeps the sky; not spoken
        self.assertEqual(rashifal.drop_sky(out["short"]), 0)                                          # only once

    def test_sign_chakra_changes_by_day(self):
        import numpy as np
        import rashifal_3d
        old = dict(rashifal_3d.DAY)
        try:
            rashifal_3d.set_day("2026-12-15")
            a = np.asarray(rashifal_3d.chakra(3, "#4a5f9a"), dtype=float)
            rashifal_3d.set_day("2026-12-16")
            b = np.asarray(rashifal_3d.chakra(3, "#4a5f9a"), dtype=float)
        finally:
            rashifal_3d.DAY.update(old)
        self.assertGreater(np.abs(a - b).mean(), 2)

    def test_kaggle_gets_small_pictures_and_says_why_it_refused(self):
        # 13 Dec: Kaggle refused (400) a script carrying full-size sign pictures, and the log never said why
        import io
        import gpu_clip, gpu_pool
        from PIL import Image
        import numpy as np
        rng = np.random.default_rng(1)
        buf = io.BytesIO()
        Image.fromarray(rng.integers(0, 255, (1024, 1024, 3), dtype=np.uint8)).save(buf, "JPEG", quality=95)
        big = buf.getvalue()
        self.assertGreater(len(big), 500_000)
        src = gpu_clip.kernel_source([(f"rashi-{k:02d}", big, "p") for k in range(8)], width=576, height=576)
        self.assertLess(len(src), gpu_clip.MAX_SOURCE + 5000)
        self.assertIn("rashi-00", src)
        self.assertEqual(Image.open(io.BytesIO(gpu_clip.small(big, 576, 576))).size, (576, 576))
        verbose = ("---------------------Request----------------------\nPOST https://api.kaggle.com/x\n"
                   "Authorization: Bearer SECRET\n\n{\"text\": \"...\"}\n--------------------------------------------------\n"
                   "---------------------Response---------------------\n400\nContent-Type: application/json\n\n"
                   "{\"code\": 400, \"message\": \"Kernel source too large\"}\n"
                   "--------------------------------------------------\n400 Client Error: Bad Request for url: x\n")
        said = gpu_clip.readable(verbose)
        self.assertNotIn("SECRET", said)
        self.assertNotIn("Content-Type", said)
        self.assertIn("Kernel source too large", said)
        # a provider that refused outright is not asked again in the same run; its reason reaches the report
        log = []

        def refused(jobs, out, deadline):
            log.append(len(jobs))
            return {"ok": False, "state": "push-failed", "error": "Kaggle push failed: too large"}
        found = [gpu_pool.provider("kaggle", refused, 0, 1, 8)]
        with TemporaryDirectory() as d:
            r = gpu_pool.run([(f"s{k}", b"", "p") for k in range(3)], Path(d), __import__("time").monotonic() + 60, found=found)
        self.assertEqual(log, [3])
        self.assertIn("too large", r["kaggle"]["error"])
        with patch.object(gpu_pool.hf_clip, "available", return_value=True), \
             patch.object(gpu_pool.hf_clip, "capacity", return_value=0), \
             patch.object(gpu_pool.gpu_clip, "credentials", return_value=None):
            self.assertEqual(gpu_pool.providers(), [])
        self.assertIn("used up", gpu_pool.SKIPPED["huggingface"])
        # owner: Rashifal on Kaggle only, Hugging Face's free minutes kept for the story videos
        capacity = MagicMock(return_value=5)
        with patch.object(gpu_pool.hf_clip, "available", return_value=True), \
             patch.object(gpu_pool.hf_clip, "capacity", capacity), \
             patch.object(gpu_pool.gpu_clip, "credentials", return_value=("u", "k")):
            self.assertEqual([p["name"] for p in gpu_pool.providers(size=(576, 576), only=("kaggle",))], ["kaggle"])
        capacity.assert_not_called()                     # HF's quota is not even asked
        self.assertIn("not used", gpu_pool.SKIPPED["huggingface"])

    def test_depth_camera_moves_near_things_more_than_far_ones(self):
        # owner: "camera ka angle theek ho, movement achhe se kare, realistic cinematic lage"
        import numpy as np
        import depth_camera
        from PIL import Image
        try:
            import cv2  # noqa: F401
        except ImportError:
            self.skipTest("opencv not installed")
        w, h = 400, 300
        rng = np.random.default_rng(3)
        img = Image.fromarray(rng.integers(0, 255, (h, w, 3), dtype=np.uint8))
        d = np.zeros((h, w), np.float32)
        d[:, : w // 2] = 1.0                                  # left half near, right half far
        flat = depth_camera.Shot(img, (w, h), "truck-left", np.full((h, w), .5, np.float32))
        deep = depth_camera.Shot(img, (w, h), "truck-left", d)
        a0, a1 = (np.asarray(deep.frame(u), float) for u in (0, 1))
        f0, f1 = (np.asarray(flat.frame(u), float) for u in (0, 1))
        near = np.abs(a1[:, 40:150] - a0[:, 40:150]).mean()
        self.assertGreater(np.abs(a1 - a0).mean(), 5)          # it moves
        self.assertFalse(np.allclose(a1, f1))                   # and not like a flat picture
        self.assertEqual(deep.frame(.5).size, (w, h))
        for name in depth_camera.SHOTS:                         # every shot starts and ends inside the picture
            depth_camera.Shot(img, (w, h), name, d).frame(1.0)
        self.assertEqual(len({depth_camera.shot_for(k, 3) for k in range(8)}), 8)
        self.assertNotEqual(depth_camera.shot_for(0, 1), depth_camera.shot_for(0, 2))
        g = depth_camera.grade(Image.new("RGB", (320, 180), "gray"), letterbox=True)
        self.assertEqual(g.getpixel((10, 2)), (0, 0, 0))        # 2.39:1 bars on the 16:9 story frame
        self.assertGreater(near, 0)
        os.environ["DEPTH_CAMERA"] = "off"
        self.assertFalse(depth_camera.available())             # off (or no model): the plain camera, nothing stops

    def test_gpu_clip_plays_in_the_sign_picture_and_never_blocks(self):
        # owner: "ab free GPU hai, uske hisaab se banao" — the sign's picture moves for real when a clip came in time
        import tempfile, subprocess
        import numpy as np
        import independent, rashifal, rashifal_3d, rashifal_art, gpu_pool
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            clip = t / "c.mp4"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x320:rate=16",
                            "-t", "2", "-pix_fmt", "yuv420p", str(clip)], check=True)
            ca = rashifal_3d.ClipArt(clip)
            self.assertGreaterEqual(len(ca.frames), 2 * 30)                     # 30 fps and slowed, no repeated frames
            a, b = (np.asarray(ca.art(x).convert("RGB"), dtype=float) for x in (0.2, 1.2))
            self.assertGreater(np.abs(a - b).mean(), 1)                         # it really moves
            self.assertEqual(ca.art(60).size, (1180, 1180))                     # held on the last frame afterwards
            # the pool gets the day's ख़ास-लिस्ट signs first; a slow or missing GPU never stops the video
            pic = t / "p.jpg"
            Image.new("RGB", (64, 64), "gold").save(pic)
            art = {s: pic for s in rashifal.SIGNS}
            seen = {}
            def fake_run(jobs, out, deadline, found=None):
                seen["names"] = [j[0] for j in jobs]
                Path(out).mkdir(parents=True, exist_ok=True)
                (Path(out) / jobs[0][0]).with_suffix(".mp4").write_bytes(clip.read_bytes())
                return {"state": "done", "by": {jobs[0][0]: "huggingface"}}
            with patch.object(gpu_pool, "run", fake_run), patch.object(gpu_pool, "providers", return_value=[]):
                made, report = independent.rashifal_clips(t, art, {"date": "2026-12-15"})()
            best = rashifal.close_line(rashifal.panchang.compute("2026-12-15"))[1]
            self.assertEqual(seen["names"][0], f"rashi-{rashifal.SIGNS.index(best[0]) + 1:02d}")
            self.assertEqual(list(made), [best[0]])
            with patch.object(gpu_pool, "run", side_effect=RuntimeError("down")), patch.object(gpu_pool, "providers", return_value=[]):
                made, report = independent.rashifal_clips(t / "x", art, {"date": "2026-12-15"})()
            self.assertEqual((made, report["state"]), ({}, "error"))
            jobs = rashifal_art.clip_jobs(art, ["मेष"])
            self.assertIn("ram", jobs[0][2])

    def test_slots_follow_the_voice(self):
        # every part is as long as its voice plus a breath, never under its floor, at most MAX_SECONDS in whole frames
        import rashifal
        kinds = ["hook"] + ["sign"] * 12 + ["birthday", "end"]
        for seconds in ([6.5] + [10.0] * 12 + [4.0, 7.0], [2.0] + [5.0] * 12 + [3.0, 4.0], [6.0] + [11.0] * 12 + [4.0, 7.0]):
            lines = [dict(kind=k) for k in kinds]
            slots = rashifal.fit_slots(lines, seconds)
            self.assertLessEqual(round(sum(slots) * 30), round(rashifal.MAX_SECONDS * 30))
            for l, v, s in zip(lines, seconds, slots):
                self.assertEqual(round(s * 30), s * 30)
                self.assertGreaterEqual(s, rashifal.FLOOR[l["kind"]] - 1e-9)
                if sum(max(rashifal.FLOOR[k], x + rashifal.BREATH) for k, x in zip(kinds, seconds)) <= rashifal.MAX_SECONDS:
                    self.assertGreaterEqual(s, v + rashifal.BREATH - .01)
            if sum(max(rashifal.FLOOR[k], x + rashifal.BREATH) for k, x in zip(kinds, seconds)) > rashifal.MAX_SECONDS:
                self.assertEqual(round(sum(slots) * 30), round(rashifal.MAX_SECONDS * 30))
                self.assertTrue(all(11.0 / (s - .15) <= 1.08 for s in slots[1:13]))   # the speed-up stays within 8 %
        with self.assertRaisesRegex(ValueError, "too long for 179s"):                  # far too long: stop, say which lines
            rashifal.fit_slots([dict(kind=k) for k in kinds], [8.0] + [14.5] * 12 + [6.0, 9.0])

    def test_rashifal_segment_is_exact(self):
        # a 3D sign scene is exactly its slot at 30 fps, and its text stays left of the Shorts buttons
        import numpy as np, subprocess, rashifal, rashifal_3d
        sc = dict(kind="sign", sign="मकर", graha="शनि", khas="मित्रों से लाभ मिल सकता है", bache="काम टालने से", upay="पीपल के नीचे सरसों तेल का दीपक",
                  strip=[("चंद्र: 11वाँ भाव", True), ("शनि: 3रा भाव", True)], balance="शुभ",
                  spoken=["मकर राशि, चंद्रमा ग्यारहवें भाव में।", "ख़ास: मित्रों से लाभ मिल सकता है।", "बचें: काम टालने से।", "उपाय: पीपल के नीचे सरसों तेल का दीपक।"])
        overlay = rashifal.sign_overlay(sc, "9 दिसंबर 2026", "बुधवार")
        alpha = np.asarray(overlay.getchannel("A"))
        self.assertEqual(int(alpha[:1000, 960:].max()), 0)       # nothing on the right column above the shade
        at = rashifal.reveal_times(sc, 10.0)
        self.assertEqual(len(at), 5); self.assertEqual(at, sorted(at)); self.assertLess(at[-1], 10.0)
        bday = dict(kind="birthday", title=rashifal.BIRTHDAY_OPEN, sub=rashifal.BIRTHDAY_WISH, line="मन शांत रहे, जीवन मधुर बने।")
        for _, layer in rashifal.birthday_parts(bday, "9 दिसंबर 2026", "बुधवार"):
            self.assertEqual(int(np.asarray(layer.getchannel("A"))[:, 960:].max()), 0)
        # text appears in the voice's order: fades in, then stays
        from PIL import Image
        parts = dict(rashifal.sign_overlay_parts(sc, "9 दिसंबर 2026", "बुधवार"))
        reveal = rashifal_3d.Reveal(parts["upay"], 5.0)
        def alpha_at(t):
            im = Image.new("RGBA", (1080, 1920)); reveal.draw(im, t); return int(np.asarray(im.getchannel("A")).max())
        self.assertEqual(alpha_at(4.9), 0); self.assertLess(alpha_at(5.1), alpha_at(6.5)); self.assertGreater(alpha_at(6.5), 200)
        # twelve different camera moves, none showing an empty edge
        self.assertEqual(len(set(rashifal_3d.MOVE_ORDER)), 12)
        layer = Image.new("RGB", (1080, 1920), (90, 60, 30))
        for move in rashifal_3d.MOVE_ORDER:
            for t in (0, 4.2, 8.5):
                frame = np.asarray(rashifal_3d._camera(layer, t, 8.5, move))
                self.assertGreater(min(frame[0].min(), frame[-1].min(), frame[:, 0].min(), frame[:, -1].min()), 20, move)
        import independent_quality
        sample = "[Parsed_ebur128_0 @ x] Summary:\n\n  Integrated loudness:\n    I:         -15.1 LUFS\n    Threshold: -25.4 LUFS\n\n  True peak:\n    Peak:       -1.4 dBFS"
        self.assertEqual(independent_quality.parse_loudness(sample), (-15.1, -1.4))
        with TemporaryDirectory() as d:
            wav = Path(d) / "v.wav"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1", "-ar", "24000", str(wav)], check=True)
            hook = dict(kind="hook", title="स्वाति नक्षत्र", sub="कृष्ण त्रयोदशी | चंद्रमा तुला राशि में")
            parts = rashifal.wheel_parts(hook, "6 दिसंबर 2026", "रविवार")
            for layer, _ in parts:      # hook/close text stays in the Shorts safe zone
                x0, y0, x1, y1 = layer.getchannel("A").point(lambda a: 255 if a > 200 else 0).getbbox()
                self.assertTrue(x0 >= 60 and x1 <= 940 and y0 >= 150 and y1 <= 1560, (x0, y0, x1, y1))
            dst = rashifal_3d.wheel_segment([(l, s) for l, s in parts], wav, 1.0, Path(d) / "s.mp4", grahas=["मंगल", "राहु"])
            frames = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v",
                                              "-show_entries", "stream=nb_read_frames,r_frame_rate", "-of", "csv=p=0", str(dst)], text=True).strip()
            self.assertEqual(frames, "30/1,30")

    def test_pravachan_voice(self):
        import numpy as np
        import independent_voice as voice
        self.assertEqual(voice.pravachan_text("आज 6 दिसंबर। ॐ नमः शिवाय — 11 बार। मेष राशि वालों, चंद्रमा… त्रयोदशी"),
                         "आज छह दिसंबर। ओम नमः शिवाय, ग्यारह बार। मेष राशी वालों, चन्द्रमा, त्रयो दशी")
        calls = []
        class Fake:
            def create(self, text, voice, lang, speed):
                calls.append((text, voice, round(speed, 2)))
                return np.zeros(2400, dtype=np.float32), 24000
        long = "प्रिय भक्तों, " + " ".join(["आज"] * 20) + "। दूसरा वाक्य।"
        with patch.object(voice, "load_voice", return_value=Fake()), TemporaryDirectory() as d:
            (path, duration), = voice.make_voices(d, [{"text": long, "mood": "normal"}], profile="pravachan")
            self.assertTrue(Path(path).is_file())
        self.assertEqual([c[0] for c in calls], ["प्रिय भक्तों,", " ".join(["आज"] * 20) + "।", "दूसरा वाक्य।"])
        self.assertTrue(all(c[1] == "hm_psi" and .8 <= c[2] <= .92 for c in calls))
        # Katha: a pause at every comma and longer rests between sentences ("thoda thahrav")
        calls.clear()
        with patch.object(voice, "load_voice", return_value=Fake()), TemporaryDirectory() as d:
            (kpath, kdur), = voice.make_voices(d, [{"text": "राम वन गए, सीता साथ गईं, लक्ष्मण भी चले। अयोध्या रो पड़ी।", "mood": "normal"}], profile="katha")
            (ppath, pdur), = voice.make_voices(d, [{"text": "राम वन गए, सीता साथ गईं, लक्ष्मण भी चले। अयोध्या रो पड़ी।", "mood": "normal"}], profile="pravachan")
        self.assertEqual([c[0] for c in calls[:4]], ["राम वन गए,", "सीता साथ गईं,", "लक्ष्मण भी चले।", "अयोध्या रो पड़ी।"])
        self.assertGreater(kdur, pdur + 1.0)
        self.assertNotEqual(Path(kpath).name, Path(ppath).name)

    def test_youtube_text_per_channel(self):
        daily = {"title":"5 दिसंबर 2026 का राशिफल","short_title":"आज की 12 राशियाँ","description":"मनोरंजन के लिए काल्पनिक दैनिक राशिफल।\n\n🎂 जन्मदिन","disclosure":"मनोरंजन के लिए काल्पनिक दैनिक राशिफल; ज्योतिषीय दावा नहीं।","sources":[]}
        t = independent.youtube_text("sanatan", daily, ["short"], daily=True, topic="दैनिक राशिफल 2026-12-05")
        self.assertEqual(t.count("ज्योतिषीय दावा नहीं"), 1)
        self.assertIn("#Shorts", t); self.assertIn("#राशिफल", t); self.assertNotIn("स्रोत", t)
        katha = {"title":"राम कथा भाग 2","short_title":"x","description":"कथा","sources":[{"name":"रामचरितमानस","url":"https://example.org"}]}
        t = independent.youtube_text("sanatan", katha, ["long"], series=True)
        self.assertNotIn("Short", t); self.assertIn("#रामकथा", t); self.assertIn("स्रोत", t)
        t = independent.youtube_text("sanatan", katha, ["short", "long"], series=True)
        self.assertIn("Short का शीर्षक", t); self.assertIn("Related video", t)
        self.assertEqual(t.count("Altered or synthetic content"), 1)   # AI disclosure reminder, once
        room = {"title":"छोटा कमरा","short_title":"नया कमरा","description":"बदलाव","sources":[]}
        t = independent.youtube_text("makeover", room, ["short", "long"], topic="छोटा बेडरूम")
        self.assertIn("#नयारूप", t); self.assertIn("AI-निर्मित काल्पनिक डिजाइन", t); self.assertNotIn("स्रोत", t); self.assertIn("बेडरूम", t)

    def test_katha_teaser_reuses_episode(self):
        spec = {"number": 2}
        lines = [{"text":"कथा","image":f"@scene-{i}","mood":"normal"} for i in range(30)]
        voices = [(f"v{i}.wav", 12.0) for i in range(30)]
        with TemporaryDirectory() as d, patch.object(independent.bhakti_voice, "make_voices", return_value=[("close.wav", 4.0)]) as voice, \
                patch.object(independent, "make_scene") as scene, patch.object(independent, "run"), \
                patch.object(independent.quality, "finish_audio"), patch.object(independent.quality, "verify_video", side_effect=lambda p, w, h, t: {"duration_seconds": t}):
            r = independent.make_teaser(Path(d), Path(d), lines, voices, spec)
        self.assertTrue(25 <= r["duration_seconds"] <= 35)  # 30-second Short incl. the 2 s hum lead-in
        self.assertIn("भाग 002", voice.call_args.args[1][0]["text"])
        self.assertEqual({c.args[0].rsplit("/", 1)[-1] for c in scene.call_args_list}, {"scene-0.jpg", "scene-1.jpg"})
        self.assertTrue(all(c.args[4:6] == (1080, 1920) for c in scene.call_args_list))

    def test_makeover_voice_retry_then_sarvam(self):
        import makeover_voice as mv
        line = [{"text":"नया कमरा","mood":"normal"}]
        with TemporaryDirectory() as d, patch.object(mv, "synthesize", side_effect=ConnectionError("closed")), patch.object(mv.time, "sleep") as sleep, \
                patch.dict(os.environ, {"SARVAM_API_KEY":"x"}, clear=True), patch.object(mv.media, "make_voices", return_value=[("s.wav", 2.0)]) as sarvam:
            self.assertEqual(mv.make_voices(d, line), [("s.wav", 2.0)])
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [5, 10, 20])
        self.assertEqual(sarvam.call_args.kwargs["speaker"], "shubh")
        self.assertEqual(mv.LAST_PROVIDER, "sarvam-bulbul-v3-shubh")
        with TemporaryDirectory() as d, patch.object(mv, "synthesize", side_effect=ConnectionError("closed")), patch.object(mv.time, "sleep"), patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "MAKEOVER_VOICE_UNAVAILABLE"):
                mv.make_voices(d, line)

    def test_room_layout_and_voice_profiles(self):
        import independent_room as room
        import independent_voice as voice
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(640,360),"red").save(d/"room.jpg")
            room.compose(d/"room.jpg",d/"layout.jpg",1080,1920,room.PREVIEW[0],0,4)
            with Image.open(d/"layout.jpg") as im:
                self.assertEqual(im.size,(1080,1920))
                self.assertGreater(im.getpixel((100,500))[0],150)
                self.assertGreater(im.getpixel((980,500))[0],150)
            with self.assertRaises(ValueError):
                room.validate_layout([["बिस्तर",90,80,30,40]])
        self.assertEqual(voice.phrases("मेष राशि। आज धैर्य रखें।"),["मेष राशि।","आज धैर्य रखें।"])
        self.assertLess(voice.PROFILES["rashifal"][0],voice.PROFILES["sanatan"][0])
        self.assertGreaterEqual(voice.PROFILES["rashifal"][2],1.0)
    def test_real_pause_samples(self):
        import numpy as np
        import soundfile
        import independent_voice as voice
        from unittest.mock import Mock
        model=Mock()
        model.create.return_value=(np.full(2400,.2,dtype=np.float32),24000)
        with TemporaryDirectory() as d, patch.object(voice,"load_voice",return_value=model):
            files=voice.make_voices(d,[{"text":"मेष राशि। आज धैर्य रखें।","mood":"normal"}],profile="rashifal")
            samples,rate=soundfile.read(files[0][0])
            self.assertEqual(model.create.call_count,2)
            self.assertAlmostEqual(files[0][1],.2+.48+1.15,places=2)
            self.assertTrue(np.all(samples[-rate:]==0))
            self.assertEqual(model.create.call_args.kwargs["speed"],.81)
    def test_katha_order_and_daily_idempotency(self):
        from daily_katha import choose, ASSETS
        from katha_catalog import specification
        day="2026-12-04"
        def completed(n, series="ram", date="2026-12-03"):
            return {"tag_name":specification(series,n)["tag"],"draft":False,"body":"Edition-day: "+date,
                    "assets":[{"name":x,"state":"uploaded","size":1} for x in ASSETS]}
        self.assertEqual(choose("ram",[],day)["number"],1)
        self.assertEqual(choose("ram",[completed(1)],day)["number"],2)
        self.assertIsNone(choose("ram",[completed(1,date=day)],day))
        self.assertEqual(choose("krishna",[completed(1)],day)["number"],1)
        self.assertEqual(choose("ram",[{"tag_name":specification("ram",1)["tag"],"draft":True}],day)["number"],1)
        self.assertEqual(choose("ram",[completed(2)],day)["number"],1)  # fill the earliest missing episode
        with self.assertRaises(ValueError): choose("ram",[{"tag_name":specification("ram",1)["tag"],"draft":False}],day)
    def test_makeover_full_screen_pan(self):
        import numpy as np, subprocess
        from PIL import Image
        g = np.tile(np.linspace(0, 255, 512, dtype=np.uint8), (512, 1))
        with TemporaryDirectory() as d:
            d = Path(d)
            Image.fromarray(np.stack([g, g, g], -1)).save(d / "room.jpg")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "2", str(d / "v.wav")], check=True)
            def frame(path, t):
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", str(path), "-frames:v", "1", str(d / "f.png")], check=True)
                return np.asarray(Image.open(d / "f.png").convert("RGB")).astype(int)
            for i in (0, 1):
                independent.make_scene(d / "room.jpg", d / "v.wav", 2, d / f"s{i}.mp4", 270, 480, "", "makeover", i, None)
                a, b = frame(d / f"s{i}.mp4", 0.05), frame(d / f"s{i}.mp4", 1.9)
                self.assertEqual(a.shape, (480, 270, 3))
                # no padding bars: top and bottom rows are the picture, not the old 0x152b32 fill
                for row in (a[2], a[-3]):
                    self.assertGreater(np.abs(row - [0x15, 0x2b, 0x32]).sum(axis=1).mean(), 40)
                moved = b.mean() - a.mean()
                self.assertGreater(abs(moved), 40)
                self.assertEqual(moved > 0, i == 0)  # direction alternates scene to scene
        cap = independent.quality
        with TemporaryDirectory() as d:
            cap.write_captions(Path(d) / "c.ass", "पुरानी अलमारी थी, जिससे कमरा और भी तंग लगता था।", 6, 1080, 1920, "makeover")
            lines = [l.rsplit(",,", 1)[-1].strip() for l in (Path(d) / "c.ass").read_text(encoding="utf-8").splitlines() if l.startswith("Dialogue")]
        self.assertTrue(all(not l.startswith("जिससे") or l == lines[1] for l in lines))
        self.assertEqual(lines[0], "पुरानी अलमारी थी,")
        self.assertIn("pulled back", independent.BRANDS["makeover"][2])
        self.assertIn("never a frontal close-up", independent.BRANDS["makeover"][2])

    def test_katha_continues_from_previous_ending(self):
        from daily_katha import choose, previous_context, ASSETS
        from katha_catalog import specification
        prev = {"continuity": "Respectful traditional Indian devotional illustration, warm muted gold.",
                "long": [{"text": f"दृश्य {i} की कथा।"} for i in range(28)] + [{"text": "अगले भाग में राम नाम की महिमा समझेंगे।"}, {"text": "जय श्रीराम।"}]}
        rel = {"tag_name": specification("ram", 1)["tag"], "draft": False, "body": "Edition-day: 2026-12-05",
               "assets": [{"name": x, "state": "uploaded", "size": 1, "id": 7} for x in ASSETS]}
        spec = choose("ram", [rel], "2026-12-06")
        self.assertEqual(spec["number"], 2)
        spec = previous_context(spec, [rel], fetch=lambda a: json.dumps(prev, ensure_ascii=False))
        self.assertTrue(spec["previous_ending"].endswith("जय श्रीराम।"))
        self.assertIn("दृश्य 27", spec["previous_ending"])
        self.assertEqual(spec["previous_continuity"], prev["continuity"])
        # missing or broken previous script never blocks the next episode
        bare = previous_context(choose("ram", [rel], "2026-12-06"), [rel], fetch=lambda a: (_ for _ in ()).throw(OSError("net")))
        self.assertEqual(bare["number"], 2); self.assertNotIn("previous_ending", bare)
        self.assertNotIn("previous_ending", previous_context(specification("ram", 1), []))
        # prompt carries the ending; copied opening → one retry; anchor kept from part 1
        ending = "इसी मंगल भावना के साथ आज का पहला भाग यहीं समाप्त करते हैं और आगे बढ़ते हैं"
        spec2 = dict(specification("ram", 2), previous_ending=ending, previous_continuity=prev["continuity"])
        p = fixture(); p["short"] = []; p["continuity"] = "A different new art style for characters and settings in this episode."
        good = [{"text": " ".join(["कथा"] * 40), "image": "Illustration " + str(i // 3), "mood": "normal"} for i in range(30)]
        bad = [dict(good[0], text=ending + " " + " ".join(["कथा"] * 12))] + good[1:]
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                side_effect=[(json.dumps(dict(p, long=bad), ensure_ascii=False), [], "m"), (json.dumps(dict(p, long=good), ensure_ascii=False), [], "m")]) as ai:
            result = independent.plan("sanatan", spec2["topic"], "long", spec2)
        self.assertEqual(ai.call_count, 2)
        self.assertIn("CONTINUE FROM PREVIOUS EPISODE", ai.call_args_list[0].args[0])
        self.assertIn(ending, ai.call_args_list[0].args[0])
        self.assertEqual(result["continuity"], independent.katha_catalog.RAM_LOOK)  # one fixed look for every Ram part
        self.assertIn(independent.katha_catalog.RAM_LOOK, ai.call_args_list[0].args[0])
        t = independent.youtube_text("sanatan", result, ["long"], series=True)
        self.assertIn("पिछला भाग: भाग 001 — मंगलाचरण और गुरु वंदना", t)
        self.assertIn("अगला भाग: भाग 003", t)

    def test_katha_long_plan(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=fixture()
        p["short"]=[]
        p["continuity"]="Temple manuscript and devotional storytelling"
        p["long"]=[{"text":" ".join(["कथा"]*40),"image":"Illustration "+str(i//3),"mood":"normal"} for i in range(30)]
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"}),patch.object(independent.writer,"gemini",return_value=(json.dumps(p),[],"mock")) as ai:
            result=independent.plan("sanatan",spec["topic"],"long",spec)
        self.assertEqual(result["episode"]["number"],1)
        # the episode's hook first, then the series and part (19 Dec review)
        self.assertEqual(result["title"],"परीक्षण | "+spec["series_name"]+" भाग 1")
        self.assertIn("SERIAL EPISODE",ai.call_args.args[0])
        self.assertIn("emotional hook about this episode",ai.call_args.args[0])
        self.assertEqual(result["sources"][0]["url"],spec["source_url"])
        with TemporaryDirectory() as d,patch.object(independent,"plan",return_value=result),patch.object(independent.bhakti_voice,"make_voices",return_value=[("fake",1)]*30),patch.object(independent.ImageProviders,"make_images") as images:
            with self.assertRaisesRegex(ValueError,"outside 10–12 minutes"):
                independent.produce("sanatan",spec["topic"],Path(d)/"out","long",series_spec=spec)
            images.assert_not_called()
    def test_katha_bounded_length_retry(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=fixture()
        p["short"]=[]
        p["continuity"]="Temple manuscript and devotional storytelling"
        def response(words):
            return (json.dumps(dict(p,long=[{"text":" ".join(["कथा"]*words),"image":"Illustration "+str(i//3),"mood":"normal"} for i in range(30)])),[],"mock")
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",side_effect=[response(28),response(40)]) as ai:   # 840 words gave a 7.4-minute episode on 6 Dec
            result=independent.plan("sanatan",spec["topic"],"long",spec)
            self.assertEqual(ai.call_count,2)
            self.assertIn("LENGTH CORRECTION",ai.call_args.args[0])
            self.assertIn("36 scenes",ai.call_args.args[0])
            self.assertNotIn("Write 30 narration scenes",ai.call_args_list[0].args[0])
            self.assertEqual(sum(len(x["text"].split()) for x in result["long"]),1200)
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",return_value=response(48)) as ai:
            with self.assertRaisesRegex(ValueError,"narration length outside bounds"):
                independent.plan("sanatan",spec["topic"],"long",spec)
            self.assertEqual(ai.call_count,2)
    def test_katha_continuity_retry(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=fixture()
        p["short"]=[]
        p["long"]=[{"text":" ".join(["कथा"]*40),"image":"Illustration "+str(i//3),"mood":"normal"} for i in range(30)]
        good=dict(p,continuity="Temple manuscript, consistent traditional Indian devotional illustration")
        def response(x):
            return (json.dumps(x),[],"mock")
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",side_effect=[response(dict(p,continuity={})),response(good)]) as ai:
            self.assertEqual(independent.plan("sanatan",spec["topic"],"long",spec)["continuity"],independent.katha_catalog.RAM_LOOK)
            self.assertEqual(ai.call_count,2)
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",return_value=response(dict(p,continuity="x"*601))) as ai:
            with self.assertRaisesRegex(ValueError,"continuity anchor"):
                independent.plan("sanatan",spec["topic"],"long",spec)
            self.assertEqual(ai.call_count,2)
    def test_writer_text_is_made_plain_for_the_card_font(self):
        out = independent.plain_text({"short": [{"text": "जनवरी\u2011फ़रवरी में", "image": "a\u00a0b"}], "n": 3})
        self.assertEqual(out["short"][0]["text"], "जनवरी-फ़रवरी में")
        self.assertEqual(out["short"][0]["image"], "a b")
        self.assertEqual(out["n"], 3)

    def test_daily_anchor_is_fitted_not_fatal(self):
        long = "Same old sage with white beard and saffron robe. " * 20
        out = independent.fit_anchor(long, "sanatan")
        self.assertLessEqual(len(out), 600)
        self.assertTrue(out.endswith("."))
        self.assertIn("same face", independent.fit_anchor(None, "sanatan"))
        self.assertEqual(independent.fit_anchor(" short anchor ", "sanatan"), "short anchor")
    def test_curated_ram_opening_and_timing(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=independent.curated_ram_opening(spec)
        self.assertEqual(p["episode"],spec)
        self.assertEqual(p["script_origin"],"curated_original_retelling")
        self.assertTrue(1000 <= sum(len(x["text"].split()) for x in p["long"]) <= 1250)
        self.assertIsNone(independent.curated_ram_opening(specification("ram",2)))
        self.assertIsNone(independent.curated_ram_opening(specification("krishna",1)))
        with TemporaryDirectory() as d:
            d=Path(d)
            with patch.object(independent,"run") as run:
                voices,tempo=independent.fit_ram_narration([("fake",444.6)],d)
                self.assertEqual(tempo,1)
                run.assert_not_called()
            independent.run("-f","lavfi","-i","sine=frequency=440:sample_rate=8000:duration=620",d/"sample.wav")
            voices,tempo=independent.fit_ram_narration([(str(d/"sample.wav"),620)],d)
            self.assertTrue(.88 <= tempo <= 1.12)
            self.assertTrue(655 <= voices[0][1] <= 665)  # 11 minutes (10–12 allowed)
    def test_both_brands(self):
        for channel in independent.BRANDS:
            with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(fixture()), [], "mock")) as ai:
                plan=independent.plan(channel,"test")
                self.assertEqual(len(plan["short"]),6)
                self.assertIn(independent.BRANDS[channel][0], ai.call_args.args[0])
                self.assertEqual(plan["sources"],[])
    def test_cache_isolation_and_corruption(self):
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            (d/"img").mkdir()
            (d/"voice").mkdir()
            (d/"img"/"bad.jpg").write_bytes(b"broken")
            (d/"voice"/"bad.wav").write_bytes(b"broken")
            Image.new("RGB",(32,32)).save(d/"img"/"good.jpg")
            independent.repair_media(d)
            self.assertFalse((d/"img"/"bad.jpg").exists())
            self.assertFalse((d/"voice"/"bad.wav").exists())
            self.assertTrue((d/"img"/"good.jpg").exists())
            self.assertNotEqual(independent.cache_identity("makeover","topic","short"),independent.cache_identity("sanatan","topic","short"))
            self.assertNotEqual(independent.cache_identity("makeover","topic","short"),independent.cache_identity("makeover","topic","both"))
    def test_image_provider_quota(self):
        from independent_providers import ImageProviders
        from independent import media
        with TemporaryDirectory() as d, patch.dict(os.environ, {"INDEPENDENT_HF_TOKEN":"mock"}):
            lines=[{"image":"one"},{"image":"two"}]
            with patch.object(media,"make_images",side_effect=RuntimeError("Cloudflare daily free picture limit is used up.")) as cf:
                router=ImageProviders(0)
                with self.assertRaisesRegex(RuntimeError,"IMAGE_QUOTA_PAUSED"):
                    router.make_images(d,lines,"")
                self.assertEqual(router.attempts,0)
                router=ImageProviders(1)
                with patch.object(router,"hf_image") as hf:
                    with self.assertRaisesRegex(RuntimeError,"IMAGE_QUOTA_PAUSED"):
                        router.make_images(d,lines,"")
                    self.assertEqual(hf.call_count,1)
                    self.assertEqual(cf.call_count,2)
            with patch.object(media,"make_images",side_effect=RuntimeError("Invalid credentials")):
                router=ImageProviders(1)
                with self.assertRaisesRegex(RuntimeError,"Invalid credentials"):
                    router.make_images(d,lines,"")
                self.assertEqual(router.attempts,0)
    def test_short_only(self):
        p=fixture()
        p["long"]=[]
        with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(p), [], "mock")) as ai:
            result=independent.plan("makeover","test","short")
            self.assertEqual(len(result["short"]),6)
            self.assertIn("Generate only the short",ai.call_args.args[0])
    def test_reject_image_reference(self):
        p=fixture()
        p["short"][0]["image"]="@../escape"
        with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(p), [], "mock")):
            with self.assertRaises(ValueError): independent.plan("makeover","test")
    def test_makeover_pan_reaches_both_edges(self):
        import subprocess
        from PIL import Image, ImageDraw
        with TemporaryDirectory() as d:
            d=Path(d)
            im=Image.new("RGB",(320,320),"white")
            draw=ImageDraw.Draw(im)
            draw.rectangle((0,0,30,319),fill="red")
            draw.rectangle((289,0,319,319),fill="blue")
            im.save(d/"room.png")
            independent.run("-f","lavfi","-i","sine=frequency=440:duration=2",d/"voice.wav")
            dst=d/"room.mp4"
            independent.make_scene(d/"room.png",d/"voice.wav",2,dst,180,320,channel="makeover")
            def frame(t):
                raw=subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",str(dst),"-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"])
                return Image.frombytes("RGB",(180,320),raw)
            # the whole room is seen during the scene: left wall at the start, right wall at the end
            left,right=frame(0).getpixel((3,160)),frame(1.95).getpixel((176,160))
            self.assertGreater(left[0],left[2]+80)
            self.assertGreater(right[2],right[0]+80)
    def test_real_ffmpeg_scene(self):
        import subprocess
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(320,240),"white").save(d/"test.jpg")
            independent.run("-f","lavfi","-i","sine=frequency=440:duration=1",d/"voice.wav")
            independent.make_scene(d/"test.jpg",d/"voice.wav",1,d/"video.mp4",320,240,"नया कमरा")
            independent.quality.finish_audio(d/"video.mp4",d/"final.mp4","makeover")
            self.assertEqual(independent.quality.verify_video(d/"final.mp4",320,240,1)["audio"],"aac")
            independent.quality.make_thumbnail(d/"test.jpg",d/"test.jpg",d/"thumb.jpg","makeover")
            self.assertTrue((d/"thumb.jpg").is_file())
            result=subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(d/"video.mp4")])
            self.assertEqual({s["codec_type"] for s in json.loads(result)["streams"]},{"audio","video"})

    def test_transitions_and_voice_gate(self):
        import subprocess
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(320,240),"red").save(d/"old.jpg")
            Image.new("RGB",(320,240),"blue").save(d/"new.jpg")
            independent.run("-f","lavfi","-i","sine=frequency=440:duration=2",d/"voice.wav")
            for brand in independent.BRANDS:
                dst=d/(brand+".mp4")
                independent.make_scene(d/"new.jpg",d/"voice.wav",2,dst,320,240,"नया दृश्य",brand,1,d/"old.jpg")
                independent.quality.verify_video(dst,320,240,2)
                independent.quality.verify_narration(dst)
                def pixel(time):
                    raw=subprocess.check_output(["ffmpeg","-v","error","-ss",str(time),"-i",str(dst),"-frames:v","1","-vf","crop=2:2:0:0","-pix_fmt","rgb24","-f","rawvideo","-"])
                    return tuple(raw[:3])
                first,last=pixel(0),pixel(1.5)
                self.assertGreater(first[0],first[2])  # every studio now dissolves from the previous scene
                self.assertGreater(last[2],last[0])
            independent.run("-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","2",d/"silent.wav")
            with self.assertRaises(ValueError):
                independent.quality.verify_narration(d/"silent.wav")

    def test_lucky_signs_are_only_shubh_never_padded(self):
        import rashifal
        from datetime import date, timedelta
        for k in range(40):
            p = rashifal.writer_prompt((date(2026, 12, 1) + timedelta(k)).isoformat())[0]
            best = rashifal.lucky_signs(p)
            shubh = [s for s in rashifal.SIGNS if rashifal.balance(p["houses"][s], p["moon_sign"])[0] == "शुभ"]
            self.assertLessEqual(len(best), 3)
            self.assertEqual(len(best), min(3, len(shubh)))
            self.assertTrue(set(best) <= set(shubh))
        # a day with no शुभ sign: no lucky Short at all
        out = dict(parts=[])
        with patch.object(rashifal, "lucky_signs", return_value=[]):
            rashifal.lucky_part(out, {}, {}, "", "")
        self.assertEqual(out["parts"], [])
        # the lucky Short stays within 50 s (owner, 15 Dec)
        lines = [dict(kind=k) for k in ["hook", "sign", "sign", "sign", "end"]]
        slots = rashifal.fit_slots(lines, [6.0, 10.0, 10.0, 10.0, 7.0], max_seconds=rashifal.LUCKY_MAX)
        self.assertLessEqual(sum(slots), rashifal.LUCKY_MAX + 1e-6)
        with self.assertRaises(ValueError):
            rashifal.fit_slots([dict(l) for l in lines], [6.0, 19.0, 19.0, 19.0, 7.0], max_seconds=rashifal.LUCKY_MAX)

    def test_rashifal_pandit_voice_first_madhur_when_out_or_too_slow(self):
        import bhakti_voice
        part = [dict(kind="hook", text="क")] + [dict(kind="sign", sign="मेष", text="ख", spoken=["मेष वालों, चंद्र दसवें।", "ख", "ग", "घ"])
                                                for _ in range(6)] + [dict(kind="end", text="ग")]
        p = {"p1": part, "p2": [dict(l) for l in part]}
        every = p["p1"] + p["p2"]
        seen = []

        def fake(directory, lines, profile="pravachan", budget=None, slots=None):
            seen.append(profile)
            bhakti_voice.LAST_PROVIDER = "gemini-algenib-pandit" if profile == "pandit-rashifal" and pace["ok"] else "microsoft-madhur"
            sec = pace["sec"] if profile == "pandit-rashifal" else pace.get(profile, 12.0)
            return [("x.wav", sec)] * len(lines)
        with patch.object(bhakti_voice, "make_voices", fake):
            pace = dict(ok=True, sec=12.0)                       # pandit voice fits: 8 lines of ~12 s per Short
            self.assertEqual(independent.rashifal_voices(Path("/tmp"), p, ["p1", "p2"], every)[1], "pandit-rashifal")
            self.assertEqual(seen, ["pandit-rashifal"])
            seen.clear(); pace = dict(ok=True, sec=40.0)         # far too slow: planets to the cards, then Madhur
            self.assertEqual(independent.rashifal_voices(Path("/tmp"), p, ["p1", "p2"], every)[1], "rashifal")
            self.assertEqual(seen, ["pandit-rashifal", "pandit-rashifal", "rashifal"])
            self.assertTrue(all(l["spoken"][0] == "मेष वालों," for l in every if l["kind"] == "sign"))
            seen.clear(); pace = dict(ok=False, sec=12.0)        # Gemini out: make_voices already fell back
            self.assertEqual(independent.rashifal_voices(Path("/tmp"), p, ["p1", "p2"], every)[1], "rashifal")
            self.assertEqual(seen, ["pandit-rashifal"])
            # a long day (14 Dec: 188 s at Madhur's usual pace): the same Madhur voice a little faster, readings kept
            seen.clear(); pace = {"ok": False, "sec": 40.0, "rashifal": 40.0, "rashifal-fast": 12.0}
            voices, profile = independent.rashifal_voices(Path("/tmp"), p, ["p1", "p2"], every)
            self.assertEqual((profile, seen), ("rashifal", ["pandit-rashifal", "rashifal-fast"]))
            self.assertEqual({s for _, s in voices}, {12.0})
            self.assertEqual(bhakti_voice.PAUSE["rashifal-fast"], bhakti_voice.PAUSE["rashifal"])
            self.assertGreater(bhakti_voice.PACE_RATE["rashifal-fast"], bhakti_voice.PACE_RATE["rashifal"])
            # 15 Dec: 185 s even at the fast pace → one more step, still the same Madhur voice
            seen.clear(); pace = {"ok": False, "sec": 40.0, "rashifal": 40.0, "rashifal-fast": 40.0, "rashifal-faster": 12.0}
            voices, profile = independent.rashifal_voices(Path("/tmp"), p, ["p1", "p2"], every)
            self.assertEqual(seen, ["pandit-rashifal", "rashifal-fast", "rashifal-faster"])
            self.assertEqual({s for _, s in voices}, {12.0})
            self.assertGreater(bhakti_voice.PACE_RATE["rashifal-faster"], bhakti_voice.PACE_RATE["rashifal-fast"])
            seen.clear(); pace = {"ok": False, "sec": 40.0, "rashifal": 40.0, "rashifal-fast": 40.0, "rashifal-faster": 40.0}
            with self.assertRaises(ValueError):                   # never cut a reading
                independent.rashifal_voices(Path("/tmp"), p, ["p1", "p2"], every)

    def test_rashifal_pandit_profile_uses_its_own_style_and_rashifal_backup(self):
        import bhakti_voice
        styles, paces = [], []

        def fake_gemini(text, who, dst, key, style=None, voice=None):
            styles.append((voice, style))
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", str(dst)], check=True)

        def broken(*a, **k):
            raise RuntimeError("quota")

        def fake_edge(folder, lines, who, pace, budget=None, slots=None):
            paces.append(pace)
            return [("x.wav", 1.0)] * len(lines)
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"GEMINI_API_KEY": "test"}):
            with patch.object(bhakti_voice, "gemini_line", fake_gemini):
                bhakti_voice.make_voices(tmp, [{"text": "मेष वालों, आज अच्छा दिन।"}], profile="pandit-rashifal")
            self.assertEqual(bhakti_voice.LAST_PROVIDER, "gemini-algenib-pandit")
            with patch.object(bhakti_voice, "gemini_line", broken), patch.object(bhakti_voice, "_edge_all", fake_edge):
                bhakti_voice.make_voices(tmp + "/b", [{"text": "क"}], profile="pandit-rashifal")
        self.assertEqual(styles, [("Algenib", bhakti_voice.RASHIFAL_PANDIT_STYLE)])
        self.assertIn("brisk", bhakti_voice.RASHIFAL_PANDIT_STYLE)
        self.assertEqual((paces, bhakti_voice.LAST_PROVIDER), (["rashifal"], "microsoft-madhur"))

class KathaMusicTest(unittest.TestCase):
    def test_bhakti_bed_is_audible_between_sentences(self):
        import numpy as np
        import subprocess
        import tempfile
        import music_bed
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            music_bed.make(d/"bed.wav",8)
            data,rate=__import__("soundfile").read(str(d/"bed.wav"))
            self.assertEqual(rate,48000); self.assertAlmostEqual(len(data)/rate,8,delta=.01)
            self.assertLessEqual(np.abs(data).max(),.51)
            # voice only in the first two seconds, then silence: the finished track must still carry music
            independent.run("-f","lavfi","-i","color=c=black:s=320x240:d=8:r=24","-f","lavfi","-i","sine=f=220:d=2:r=24000",
                            "-af","apad","-t","8","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",d/"raw.mp4")
            independent.quality.finish_audio(d/"raw.mp4",d/"done.mp4","katha")
            pcm=subprocess.check_output(["ffmpeg","-v","error","-ss","4","-t","3","-i",str(d/"done.mp4"),"-ac","1","-f","s16le","-"])
            quiet=np.frombuffer(pcm,dtype=np.int16).astype(float)/32768
            self.assertGreater(np.sqrt((quiet**2).mean()),.01)   # clearly audible bansuri/veena, not just a faint hum
            independent.quality.verify_video(d/"done.mp4",320,240,8)

class BhaktiVoiceTest(unittest.TestCase):
    def test_turns_fallbacks_and_one_provider_per_video(self):
        import numpy as np
        import soundfile
        import bhakti_voice as bv
        lines = [{"text": f"ॐ नमः शिवाय… भाग {i}", "mood": "normal"} for i in range(4)]
        self.assertEqual(bv.speakers(lines, "katha"), ["man", "woman", "man", "woman"])
        self.assertEqual(bv.speakers(lines, "pravachan"), ["man"] * 4)
        self.assertEqual(bv.spoken("ॐ नमः शिवाय… जय"), "ओम नमः शिवाय, जय")
        def fake(text, who, dst, *rest):
            soundfile.write(str(dst), np.zeros(24000, dtype=np.float32), 24000, subtype="PCM_16")
            calls.append(who)
        tones = []
        def edge(text, who, mp3, tone=None, faster=0):   # 2 s of "speech", two words with a sentence end between them
            tones.append(tone)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=2", "-ar", "24000", str(mp3)], check=True)
            Path(mp3).with_suffix(".json").write_text(json.dumps([["ओम", 0.1, 0.8], ["नमः", 1.0, 1.9]]))
            calls.append(who)
        # Microsoft works: Madhur and Swara take turns
        calls = []
        with TemporaryDirectory() as d, patch.object(bv, "edge_raw", side_effect=edge):
            out = bv.make_voices(d, [{"text": "ॐ। नमः", "mood": "normal"}] * 2 + lines[2:], "katha")
        self.assertEqual(calls, ["man", "woman", "man", "woman"]); self.assertEqual(len(out), 4)
        self.assertEqual(bv.LAST_PROVIDER, "microsoft-madhur+swara")
        self.assertAlmostEqual(out[0][1], 2 + 1.0 + 1.0, delta=0.05)     # full 1 s rest after "ॐ।" plus the scene tail
        # a Short with a budget: the rests shrink evenly so the narration fits
        calls = []
        with TemporaryDirectory() as d, patch.object(bv, "edge_raw", side_effect=edge):
            short = bv.make_voices(d, [{"text": "ॐ। नमः", "mood": "normal"}] * 4, "pravachan", budget=11.0)
        self.assertTrue(10.5 <= sum(x for _, x in short) <= 11.0)   # never over the budget
        # module 17: a caution line is read a little slower and lower; a plain line keeps the default voice
        tones.clear()
        with TemporaryDirectory() as d, patch.object(bv, "edge_raw", side_effect=edge):
            bv.make_voices(d, [{"text": "ॐ। नमः", "mood": "normal", "bhav": "गंभीरता"}, {"text": "ॐ। जय", "mood": "normal", "bhav": "अपनापन"}], "pravachan")
        self.assertEqual(tones, ["गंभीरता", None]); self.assertEqual(bv.TONE["गंभीरता"], ("-9%", "-5Hz"))
        # Microsoft fails on line 3: the whole video is re-voiced by Gemini (no mix)
        calls = []
        def flaky(text, who, dst, *rest):
            if len(calls) == 2: raise RuntimeError("down")
            edge(text, who, dst)
        with TemporaryDirectory() as d, patch.dict(os.environ, {"GEMINI_API_KEY": "x"}), \
                patch.object(bv, "edge_raw", side_effect=flaky), patch.object(bv, "gemini_line", side_effect=fake) as g:
            out = bv.make_voices(d, lines, "pravachan")
        self.assertEqual(g.call_count, 4); self.assertEqual(bv.LAST_PROVIDER, "gemini-charon")
        self.assertTrue(all("/gemini/" in path for path, _ in out))
        # both fail: local Kokoro
        with TemporaryDirectory() as d, patch.dict(os.environ, {"GEMINI_API_KEY": "x"}), \
                patch.object(bv, "edge_raw", side_effect=RuntimeError("down")), patch.object(bv, "gemini_line", side_effect=RuntimeError("quota")), \
                patch("independent_voice.make_voices", return_value=[("k.wav", 1.0)] * 4) as kokoro:
            self.assertEqual(bv.make_voices(d, lines, "katha"), [("k.wav", 1.0)] * 4)
        self.assertEqual(kokoro.call_args.kwargs["profile"], "katha"); self.assertEqual(bv.LAST_PROVIDER, "kokoro-katha")

    def test_pauses_at_sentences_and_commas(self):
        import numpy as np
        import soundfile
        import bhakti_voice as bv
        text = "राम वन गए, सीता साथ थीं। लक्ष्मण भी चले।"
        self.assertEqual([k for _, k in bv.pause_marks(text)], [None, None, "comma", None, None, "sentence", None, None, "sentence"])
        words = [(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate(["राम", "वन", "गए", "सीता", "साथ", "थीं", "लक्ष्मण", "भी", "चले"])]
        katha, rashi = bv.pause_points(text, words, bv.PAUSE["katha"]), bv.pause_points(text, words, bv.PAUSE["pravachan"])
        self.assertEqual([round(a, 2) for a, _ in katha], [1.45, 2.95])          # midway between words, never after the last
        self.assertEqual([g for _, g in katha], [0.3, 1.0]); self.assertEqual([g for _, g in rashi], [0.3, 1.0])
        self.assertEqual(bv.pause_points(text, [("x", 0, .4), ("y", .5, .9)], bv.PAUSE["katha"]), [])   # nothing lines up: no pauses
        with TemporaryDirectory() as d:
            src, dst = Path(d) / "s.wav", Path(d) / "o.wav"
            soundfile.write(str(src), (np.random.default_rng(1).standard_normal(24000 * 5) * .1).astype(np.float32), 24000, subtype="PCM_16")
            bv._cut(src, dst, katha, 1.0)
            self.assertAlmostEqual(bv._seconds(dst), 5 + 0.3 + 1.0 + 1.0, delta=0.02)

    def test_gemini_wav_reply_is_trimmed(self):
        import io
        import numpy as np
        import soundfile
        import bhakti_voice as bv
        buf = io.BytesIO(); soundfile.write(buf, np.full(24000, .3, dtype=np.float32), 24000, format="WAV", subtype="PCM_16")
        with TemporaryDirectory() as d, patch.object(bv, "gemini_audio", return_value=(buf.getvalue(), True, "24000")):
            dst = Path(d) / "a.wav"
            bv.gemini_line("नमस्ते", "man", dst, "k")
            self.assertAlmostEqual(bv._seconds(dst), 1 - .09 + bv.TAIL, delta=.02)

class RashifalCoverTest(unittest.TestCase):
    def test_cover_with_date(self):
        import rashifal, panchang
        from PIL import Image
        self.assertTrue(rashifal.COVER.is_file())
        p = panchang.compute("2026-12-08")
        self.assertEqual(rashifal.missing_glyphs(f"{p['label']} — {p['vaar']}"), [])
        with TemporaryDirectory() as d:
            path = rashifal.draw_cover(Path(d) / "cover.jpg", p["label"], p["vaar"])
            with Image.open(path) as im:
                self.assertEqual(im.size, (1080, 1920))

class RashifalBeatTest(unittest.TestCase):
    def test_push_in_on_each_reveal(self):
        import rashifal_3d as r3
        from PIL import Image
        starts = [0.0, 1.0, 4.5, 8.0]
        self.assertEqual(r3._punch(0.5, starts), 1.0)              # the first layer (t=0) is no beat
        self.assertEqual(r3._punch(3.0, starts), 1.0)              # between reveals: still
        self.assertAlmostEqual(r3._punch(4.5 + r3.PUNCH_IN, starts), 1 + r3.PUNCH)
        self.assertEqual(r3._punch(4.5 + 1.6, starts), 1.0)        # settled within 1.5 s
        layer = Image.new("RGB", (r3.W + 200, r3.H + 200), "white")
        self.assertEqual(r3._camera(layer, 1.0, 10.0, (1.0, 1.1), 1.05).size, (r3.W, r3.H))

class PanditDriftTest(unittest.TestCase):
    def test_drifting_line_is_redone_then_whole_video_falls_back(self):
        # 19 Dec: Parv Short at 160 s; its lines have no say_as, so drift was never checked
        import bhakti_voice
        text = "गीता जयंती पर आज शुभ संयोग है।"
        made = []
        with TemporaryDirectory() as d:
            dst = Path(d) / "x.wav"
            with patch.object(bhakti_voice, "gemini_line", side_effect=lambda *a, **k: made.append(k["style"])), \
                 patch.object(bhakti_voice, "_seconds", side_effect=[40.0, 3.0]):
                bhakti_voice._pandit_line({"text": text}, "pandit", dst, "k", "STYLE", "Algenib")
            self.assertEqual(len(made), 2)                       # drift caught and redone without say_as
            with patch.object(bhakti_voice, "gemini_line"), patch.object(bhakti_voice, "_seconds", return_value=40.0):
                with self.assertRaisesRegex(RuntimeError, "still too long"):
                    bhakti_voice._pandit_line({"text": text}, "pandit", dst, "k", "STYLE", "Algenib")

class RashifalSoundTest(unittest.TestCase):
    def test_om_is_soft_behind_the_voice(self):
        import numpy as np
        import subprocess
        import tempfile
        import music_bed
        om = music_bed.om(1.9)
        rate = music_bed.RATE
        self.assertGreater(np.sqrt((om[int(.3 * rate):int(1.5 * rate)] ** 2).mean()), .2)   # steady, no beating dips
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            # 2 s of silence (the hum-only opening), then voice; the finished track must carry a clear ॐ in the opening
            independent.run("-f","lavfi","-i","color=c=black:s=320x240:d=10:r=24","-f","lavfi","-i","sine=f=220:d=6:r=24000",
                            "-filter_complex","[1:a]adelay=2000,apad[a]","-map","0:v","-map","[a]","-t","10",
                            "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",d/"raw.mp4")
            independent.quality.finish_audio(d/"raw.mp4",d/"done.mp4","rashifal")
            def rms(at, length):
                pcm=subprocess.check_output(["ffmpeg","-v","error","-ss",str(at),"-t",str(length),"-i",str(d/"done.mp4"),"-ac","1","-f","s16le","-"])
                x=np.frombuffer(pcm,dtype=np.int16).astype(float)/32768
                return np.sqrt((x**2).mean())
            opening, voice = rms(.4, 1.2), rms(3, 4)
            self.assertGreater(opening, .003)            # ॐ is there, softly
            self.assertLess(opening, voice / 4)          # owner: at least 12 dB under the voice, never over it
            independent.quality.verify_video(d/"done.mp4",320,240,10)

class MakeoverStagesTest(unittest.TestCase):
    def test_one_room_stages_wipe_and_upbeat_music(self):
        import subprocess
        import tempfile
        import numpy as np
        from PIL import Image
        import makeover_stages as ms
        import music_bed
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(64,96),(200,0,0)).save(d/"before.jpg"); Image.new("RGB",(64,96),(0,0,200)).save(d/"after.jpg")
            px=lambda name:Image.open(d/name).convert("RGB").getpixel((32,5))
            for stage in ms.STAGES: ms.compose(d/"before.jpg",d/"after.jpg",stage,d/f"{stage}.jpg")
            self.assertGreater(px("before.jpg")[0],150); self.assertGreater(px("after.jpg")[2],150)
            self.assertGreater(px("walls.jpg")[2],150)           # walls/ceiling already new
            floor=lambda name:Image.open(d/name).convert("RGB").getpixel((32,93))
            self.assertGreater(floor("walls.jpg")[0],150); self.assertGreater(floor("floor.jpg")[2],150)
            plan={"after_image":"a bright finished modern living room","short":[{"stage":s} for s in ("before","walls","floor","after")]}
            self.assertTrue(ms.valid(plan,"short"))
            plan["short"][1]["stage"]="after"; plan["short"][2]["stage"]="walls"
            self.assertFalse(ms.valid(plan,"short"))                # never goes back to an older stage
            clips=ms.reveal_clip(d,d/"before.jpg",d/"after.jpg",d/"r.mp4",320,240,25,independent.run,independent.room.FONT)
            total=sum(float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(c)])) for c in clips)
            self.assertAlmostEqual(total,ms.REVEAL_SECONDS,delta=.15)
            music_bed.make_upbeat(d/"up.wav",6)
            data,rate=__import__("soundfile").read(str(d/"up.wav"))
            self.assertAlmostEqual(len(data)/rate,6,delta=.01); self.assertGreater(np.sqrt((data**2).mean()),.02)

class MakeoverEditTest(unittest.TestCase):
    def test_geometry_keeps_room_shape_only(self):
        import makeover_stages as ms
        g=ms.geometry("Rectangular living room, two tall windows on the left wall, wooden door on the right, cream sofa, "
                      "camera from the far corner; warm LED cove lighting")
        self.assertIn("two tall windows",g); self.assertIn("camera from the far corner",g)
        self.assertNotIn("sofa",g); self.assertNotIn("LED",g)

    def test_edit_tries_models_in_turn_and_decodes_json(self):
        import base64
        import io
        import tempfile
        from unittest import mock
        from PIL import Image
        import makeover_stages as ms
        buf=io.BytesIO(); Image.new("RGB",(8,8),(1,2,3)).save(buf,"PNG")
        sent=[]
        class Reply:
            headers={"Content-Type":"application/json"}
            def __init__(self,data): self.data=data
            def read(self): return self.data
            def __enter__(self): return self
            def __exit__(self,*a): return False
        def fake(req,timeout=0):
            sent.append((req.full_url,req.headers.get("Content-type",""),req.data))
            if "flux-2-dev" in req.full_url:
                raise ms.urllib.error.HTTPError(req.full_url,403,"no",{},io.BytesIO(b'{"code":5018}'))
            return Reply(json.dumps({"result":{"image":base64.b64encode(buf.getvalue()).decode()}}).encode())
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"CF_ACCOUNT_ID":"a","CF_API_TOKEN":"t"}), \
             patch.object(ms.urllib.request,"urlopen",fake):
            src=Path(d)/"after.jpg"; Image.new("RGB",(32,32)).save(src)
            self.assertEqual(ms.edit_from_after(src,Path(d)/"before.jpg",log=lambda *_:None),"black-forest-labs/flux-2-klein-4b")
            self.assertEqual(Image.open(Path(d)/"before.jpg").size,(8,8))
        self.assertTrue(sent[1][1].startswith("multipart/form-data; boundary="))
        self.assertIn(b'name="input_image_0"',sent[1][2]); self.assertIn(b"same walls, windows",sent[1][2])

class MakeoverChainTest(unittest.TestCase):
    def test_each_step_edits_the_previous_picture(self):
        import tempfile
        from unittest import mock
        from PIL import Image
        import makeover_stages as ms
        calls=[]
        def fake_flux(prompt,seed,dst): Image.new("RGB",(16,16),(0,0,0)).save(dst); return dst
        def fake_edit(src,prompt,dst,log=print):
            calls.append((Path(src).name,prompt)); shade=len(calls)*40
            Image.new("RGB",(16,16),(shade,shade,shade)).save(dst); return "black-forest-labs/flux-2-dev"
        plan={"before_image":"an old dusty bedroom with cracked walls","continuity":"two windows on the left wall",
              "short":[{"text":"क","image":"x","change":""},{"text":"ख","image":"x","change":"paint all walls warm white"},
                       {"text":"ग","image":"x","change":"lay light oak wooden flooring"},{"text":"घ","image":"x","change":"add a new double bed"},
                       {"text":"ङ","image":"x","change":"add plants and soft lamps"}]}
        self.assertTrue(ms.valid_chain(plan,"short"))
        with tempfile.TemporaryDirectory() as d, patch.object(ms,"flux",fake_flux), patch.object(ms,"edit",fake_edit):
            lines=ms.build_chain(d,plan,"short",plan["short"],"",log=lambda *_:None)
            self.assertEqual(len(calls),4)
            for (src,_),line in zip(calls[1:],lines[1:-1]):
                self.assertEqual(src,line["image"][1:]+".jpg")     # each edit starts from the previous step
            self.assertTrue(all("Only change this: " in c[1] for c in calls))
            self.assertEqual((lines[0]["image"],lines[-1]["image"]),("@mk-before","@mk-after"))
            first=[l["image"] for l in lines]
            plan["short"][2]["change"]="lay grey marble flooring"
            calls.clear(); lines=ms.build_chain(d,plan,"short",plan["short"],"",log=lambda *_:None)
            self.assertEqual(len(calls),3)                          # step 1 reused, later steps redone
            self.assertEqual(lines[1]["image"],first[1]); self.assertNotEqual(lines[2]["image"],first[2])
        plan["short"][1]["change"]=""
        self.assertFalse(ms.valid_chain(plan,"short"))

class ClipMakeoverTest(unittest.TestCase):
    def test_magic_makeover_steps_guide_the_narration(self):
        from unittest import mock
        import clip_makeover as cm
        steps=cm.planned_steps("bedroom")
        self.assertEqual(len(steps),5)
        self.assertIsNone(cm.planned_steps(""))
        with self.assertRaises(ValueError):
            cm.planned_steps("garage")
        reply='{"title":"नया कमरा","lines":[{"text":"वाह"}]}'
        with patch.dict(os.environ,{"GEMINI_API_KEY":"x"}), patch.object(cm.writer,"gemini_with_images",return_value=reply) as ask, TemporaryDirectory() as d:
            f=Path(d)/"a.jpg"; f.write_bytes(b"x")
            cm.ask_gemini("बेडरूम",[f],[8.0],steps)
            self.assertIn("Step 2: "+steps[1],ask.call_args[0][0])
            cm.ask_gemini("बेडरूम",[f],[8.0])
            self.assertNotIn("Step 1:",ask.call_args[0][0])

    def test_owner_clips_become_one_landscape_video(self):
        import tempfile
        import wave
        from unittest import mock
        import clip_makeover as cm
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); clips=[]
            for i,(sec,color) in enumerate(((4,"red"),(3,"green"),(4,"blue"))):
                c=d/f"clip-{i+1:02d}.mp4"
                independent.run("-f","lavfi","-i",f"color=c={color}:s=640x360:d={sec}:r=24","-f","lavfi","-i",f"anoisesrc=d={sec}",
                                "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",c)
                clips.append(c)
            def voices(folder,lines):
                out=[]
                Path(folder).mkdir(parents=True,exist_ok=True)
                for i,l in enumerate(lines):
                    independent.media.voice_file(folder,l,"x")      # the real voice needs text and mood
                    w=Path(folder)/f"{i}.wav"; sec=5 if i==1 else 2   # clip 2 is shorter than its line: it must hold
                    independent.run("-f","lavfi","-i",f"sine=f=220:d={sec}:r=24000","-c:a","pcm_s16le",w)
                    out.append((str(w),sec))
                return out
            script={"title":"पुराना कमरा, नया रूप","description":"देखिए।","lines":[{"text":"यह कमरा देखिए"},{"text":"दीवारें बदल गईं"},{"text":"वाह, नया कमरा"}]}
            with patch.object(cm.makeover_voice,"make_voices",voices):
                report=cm.make(clips,"पुराने कमरे का नया रूप",d/"out",d/"work",script=script)
            self.assertEqual((report["width"],report["height"]),(1920,1080))
            expected=independent.HUM_SECONDS+4+5.4+4+cm.makeover_stages.REVEAL_SECONDS
            self.assertAlmostEqual(report["duration_seconds"],expected,delta=.4)
            for name in ("long.mp4","thumbnail.jpg","youtube.txt","script.json","quality.json"):
                self.assertTrue((d/"out"/name).stat().st_size>0)
            with self.assertRaises(ValueError):
                cm.check({"lines":[{"text":"hello"}]*3},3)          # Hindi required
            reply='Here you go:\n```json\n{"title": "नया कमरा", "lines": [{"text": "देखिए"},],}\n```'
            self.assertEqual(cm.json_lines(reply)["lines"][0]["text"],"देखिए")
            with self.assertRaises(ValueError):
                cm.make(clips[:2],"x",d/"o2",d/"w2",script=script)    # at least 3 clips

class WriterTimeoutTest(unittest.TestCase):
    def test_hanging_model_moves_to_next_model(self):
        import writer
        calls=[]
        def post(url, body, headers):
            calls.append(url.split("/")[-1].split(":")[0])
            if "busy" in url:
                raise TimeoutError("The read operation timed out")
            return {"candidates":[{"content":{"parts":[{"text":"ठीक"}]}}]}
        with patch.object(writer,"gemini_models",return_value=["gemini-busy","gemini-ok"]), patch.object(writer,"_post",post):
            text,_,used=writer.gemini("x","k")
        self.assertEqual(text,"ठीक"); self.assertEqual(calls,["gemini-busy","gemini-ok"]); self.assertIn("gemini-ok",used)

class EarlyGpuJobTest(unittest.TestCase):
    """Owner: "pehle bhejo, baad mein jodo" — Kaggle gets the job a day early, the video collects the clips."""

    def test_send_then_collect_only_matching_pictures(self):
        import time
        import gpu_prep
        jobs = [("rashi-01", b"pic-one", "p"), ("rashi-02", b"pic-two", "p")]
        pushed = []
        with TemporaryDirectory() as d:
            root = Path(d) / "prep"
            note = gpu_prep.send("rashifal", "2026-12-16", jobs, (576, 576), gpu_prep.folder("rashifal", "2026-12-16", root),
                                 user="u", push=lambda j, s, u, **k: pushed.append((s, len(j), k)))
            self.assertEqual(note["state"], "sent")
            self.assertEqual(pushed, [("sanatan-rashifal-2026-12-16", 2, {"timeout": 3600, "width": 576, "height": 576, "frames": 41, "steps": 16})])

            def fetch(handle, out, user):
                out.mkdir(parents=True, exist_ok=True)
                for n in ("rashi-01", "rashi-02"):
                    (out / f"{n}.mp4").write_bytes(b"x" * 5000)
                return {"gpu": "Tesla T4"}
            statuses = iter(["queued", "running", "complete"])
            out = Path(d) / "gpu"
            today = [("rashi-01", b"pic-one", "p"), ("rashi-02", b"a different picture", "p")]
            rep = gpu_prep.collect("rashifal", "2026-12-16", today, out, time.monotonic() + 60, root=root, user="u",
                                   status=lambda h: next(statuses), fetch=fetch, sleep=lambda s: None)
            self.assertEqual(rep["state"], "done")
            self.assertTrue(rep["early"])
            self.assertEqual(rep["by"], {"rashi-01": "kaggle"})
            self.assertFalse((out / "rashi-02.mp4").exists())     # made from another picture: would jump

            # still in Kaggle's queue when the time is up: no new job, no clips, the video goes on
            rep = gpu_prep.collect("rashifal", "2026-12-16", today, Path(d) / "gpu2", time.monotonic() - 1, root=root,
                                   user="u", status=lambda h: "queued", fetch=fetch, sleep=lambda s: None)
            self.assertEqual((rep["state"], rep["by"]), ("not in time", {}))

            # nothing sent early (another date, Kaggle never heard of it, or the push failed): the caller sends itself
            self.assertIsNone(gpu_prep.collect("rashifal", "2026-12-17", today, out, time.monotonic() + 9, root=root, user="u"))
            self.assertIsNone(gpu_prep.collect("rashifal", "2026-12-16", today, out, time.monotonic() + 9, root=root,
                                               user="u", status=lambda h: ""))
            gpu_prep.send("parv", "2026-12-17", jobs, (832, 480), gpu_prep.folder("parv", "2026-12-17", root), user="u",
                          push=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Kaggle push failed: 400")))
            self.assertIsNone(gpu_prep.collect("parv", "2026-12-17", jobs, out, time.monotonic() + 9, root=root, user="u"))

    def test_festival_clips_take_the_early_job(self):
        from PIL import Image
        import festival_video
        with TemporaryDirectory() as d:
            paths = []
            for k in range(4):
                paths.append(Path(d) / f"{k}.jpg")
                Image.new("RGB", (1024, 1024), (40 * k, 90, 60)).save(paths[-1])

            def collect(kind, day, jobs, folder, deadline):
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "parv-3.mp4").write_bytes(b"x" * 5000)
                return {"state": "done", "early": True, "by": {"parv-3": "kaggle"}, "clips": {}}
            wait = festival_video.start_clips(paths, "ram", Path(d), run=lambda *a: self.fail("sent again"), minutes=1,
                                              day="2026-12-17", collect=collect)
            made, rep = wait()
        self.assertEqual(list(made), [2])
        self.assertTrue(rep["early"])

    def test_pictures_made_early_are_reused(self):
        import gpu_prep
        with TemporaryDirectory() as d:
            root = Path(d) / "prep"
            src = gpu_prep.folder("rashifal", "2026-12-16", root) / "art" / "img"
            src.mkdir(parents=True)
            (src / "abc.jpg").write_bytes(b"early")
            dest = Path(d) / "work" / "art" / "img"
            dest.mkdir(parents=True)
            (dest / "own.jpg").write_bytes(b"own")
            self.assertEqual(gpu_prep.reuse("rashifal", "2026-12-16", "art/img", dest, root), 1)
            self.assertEqual((dest / "abc.jpg").read_bytes(), b"early")
            self.assertEqual(gpu_prep.reuse("rashifal", "2026-12-18", "art/img", dest, root), 0)

    def test_rashifal_clips_take_the_early_job(self):
        import gpu_prep
        seen = []
        early = {"state": "done", "early": True, "by": {}, "clips": {}}
        with TemporaryDirectory() as d, \
                patch.object(gpu_prep, "collect", side_effect=lambda *a, **k: seen.append(a[:2]) or early), \
                patch("gpu_pool.run", side_effect=AssertionError("no new Kaggle job when the early one is there")):
            art = {}
            for s in independent.rashifal.SIGNS:
                art[s] = Path(d) / f"{len(art)}.jpg"
                art[s].write_bytes(b"x")
            clips = independent.rashifal_clips(Path(d), art, {"date": "2026-12-16"})
            made, rep = clips()
        self.assertEqual(seen, [("rashifal", "2026-12-16")])
        self.assertTrue(rep["early"])
        self.assertEqual(made, {})

class KhojiDailyTest(unittest.TestCase):
    """Owner: "Roz ka Khoji Short banao"; 14 Dec: "Sach Samjho", fully automatic from what viewers search most."""

    def test_daily_topic_is_made_at_once_and_never_repeats(self):
        import khoj
        with TemporaryDirectory() as d:
            with patch.object(khoj, "TOPICS", d), patch.object(khoj, "DAILY", os.path.join(d, "daily.json")):
                os.makedirs(os.path.join(d, "old"))
                Path(d, "old", "script.md").write_text("# रेल की पटरी पर पत्थर क्यों?\n", encoding="utf-8")
                answers = iter(['{"topic": "रेल की पटरी पर पत्थर क्यों?"}', 'not json',
                                '{"topic": "दूध उबलकर बाहर क्यों गिरता है?"}'])
                asked = []

                def ask(prompt):
                    asked.append(prompt)
                    return next(answers)
                made = []
                want = [{"q": "doodh kyon ubalta hai", "score": 30, "where": "YT"}]
                got = khoj.cmd_daily("2026-12-14", ask=ask, script=lambda t: made.append(t) or "doodh-ubal", want=want)
                self.assertEqual(got, ("doodh-ubal", "both"))                          # 14 Dec is a Monday: long too
                self.assertIn("doodh kyon ubalta hai", asked[0])                       # told what people search
                self.assertEqual(made, ["दूध उबलकर बाहर क्यों गिरता है?"])          # the repeat was refused
                self.assertIn("रेल की पटरी पर पत्थर क्यों?", asked[0])                 # told what is already made
                item = khoj.daily_list()[0]
                self.assertEqual((item["date"], item["state"], item["which"]), ("2026-12-14", "approved", "both"))
                self.assertIsNone(khoj.cmd_daily("2026-12-14", ask=ask, script=lambda t: self.fail("twice"), want=[]))
                khoj.cmd_mark("doodh-ubal", "made")
                self.assertEqual(khoj.daily_list()[0]["state"], "made")
                # the category changes every day
                n_cat = len(khoj.CATEGORIES)
                cats = {khoj.CATEGORIES[__import__("datetime").date(2026, 12, n).toordinal() % n_cat][0]
                        for n in range(14, 14 + n_cat)}
                self.assertEqual(len(cats), n_cat)
                self.assertTrue({"घर की सुरक्षा", "क्या सच में", "नए नियम"} <= cats)

    def test_madhur_when_sarvam_has_no_credit_and_no_english(self):
        import khoj
        calls = []

        def sarvam(cache, lines, log=None, language="hi-IN"):
            calls.append(("sarvam", language))
            raise RuntimeError("SARVAM_UNAVAILABLE: HTTP 403")

        def madhur(cache, lines, log=None):
            calls.append(("madhur", "hi-IN"))
            return [("a.wav", 2.0)]
        khoj.VOICE["provider"] = None
        self.assertEqual(khoj.voices([{"text": "x"}], "hi-IN", sarvam, madhur), [("a.wav", 2.0)])
        with self.assertRaises(RuntimeError):
            khoj.voices([{"text": "x"}], "en-IN", sarvam, madhur)                # English needs Sarvam
        self.assertEqual(calls, [("sarvam", "hi-IN"), ("madhur", "hi-IN")])      # Sarvam not asked again
        khoj.VOICE["provider"] = None
        ok = lambda cache, lines, log=None, language="hi-IN": [("s.wav", 1.0)]
        self.assertEqual(khoj.voices([{"text": "x"}], "en-IN", ok, madhur), [("s.wav", 1.0)])   # with credit: Sarvam
        khoj.VOICE["provider"] = None

    def test_review_reply_with_a_line_without_words(self):
        import writer
        line = lambda t: {"text": t, "image": "x", "mood": "normal"}
        draft = {"slug": "a", "topic": "t", "short": [line(f"शॉर्ट {i}") for i in range(6)],
                 "long": [line(f"लंबी {i}") for i in range(40)], "sources": []}
        reply = dict(draft, short=[{"image": "only a picture"}] + draft["short"], notes=[])
        with patch.object(writer, "gemini", return_value=(json.dumps(reply, ensure_ascii=False), [], "Gemini")):
            self.assertEqual(len(writer.review(dict(draft), "k", None)["short"]), 6)   # 13 Dec: crashed with 'text'

    def test_kaggle_clips_for_the_first_pictures_only(self):
        from PIL import Image
        import khoj
        with TemporaryDirectory() as d:
            imgs = []
            for k in range(4):
                imgs.append(os.path.join(d, f"{k}.jpg"))
                Image.new("RGB", (1024, 1024), (50 * k, 80, 90)).save(imgs[-1])
            lines = [{"image": f"scene {k}"} for k in range(5)]
            seen = []

            def run(jobs, out, deadline):
                seen.extend((n, len(b) > 1000, pr) for n, b, pr in jobs)
                os.makedirs(out, exist_ok=True)
                Path(out, "khoji-2.mp4").write_bytes(b"x" * 5000)
                return {"state": "done"}
            clips = khoj.start_clips(d, lines, imgs + [imgs[0]], run=run, minutes=1)()
            self.assertEqual([n for n, _, _ in seen], ["khoji-1", "khoji-2", "khoji-3", "khoji-4"])   # hook first
            self.assertTrue(all(ok for _, ok, _ in seen))
            self.assertIn("Realistic natural motion", seen[0][2])
            self.assertEqual(clips, {imgs[1]: os.path.join(d, "gpu", "khoji-2.mp4")})
            gone = khoj.start_clips(d, lines, imgs, run=lambda *a: (_ for _ in ()).throw(RuntimeError("Kaggle down")),
                                    minutes=1)()
            self.assertEqual(set(gone), {imgs[3]})          # khoji-2 is now the closing picture; the Short goes on

    def test_kaggle_clips_where_it_matters_and_no_khoji(self):
        """Owner (15 Dec): "Khoji hta do aur screen badi kar do ... khai khai pr kegal k gpu"."""
        import khoj, render, media
        with TemporaryDirectory() as d:
            imgs = [os.path.join(d, f"{k}.jpg") for k in range(5)]
            for p in imgs:
                Path(p).write_bytes(b"x")
            lines = [{}, {}, {"badge": "25,000 V"}, {}, {}]
            self.assertEqual(khoj.clip_order(lines, imgs)[:3], [imgs[0], imgs[2], imgs[4]])   # hook, key fact, result
        self.assertFalse(render.KHOJI)
        self.assertEqual((render.layout("long")["PW"], render.layout("long")["PH"]), (1280, 720))       # full screen
        self.assertGreaterEqual(render.layout("short")["PH"], 1400)
        segs, _ = render.timeline([{"mood": "normal", "text": "x"}] * 6, [2.0] * 6, 2, True)
        self.assertEqual({sg["move"] for sg in segs}, {""})                                       # no jumps without Khoji
        self.assertEqual(media.MADHUR_QUICKER, 10)

    def test_madhur_voice_file(self):
        import media
        import shutil as sh
        if not sh.which("ffmpeg"):
            self.skipTest("ffmpeg")

        def synth(text, rate, path):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=1.2", path], check=True)
        with TemporaryDirectory() as d:
            out = media.madhur_voices(d, [{"text": "नमस्ते", "mood": "happy"}], log=lambda *a: None, synth=synth)
            self.assertGreater(out[0][1], 1.2)
            again = media.madhur_voices(d, [{"text": "नमस्ते", "mood": "happy"}], log=lambda *a: None,
                                        synth=lambda *a: self.fail("cached"))
            self.assertEqual(out, again)

class PanditWaitTest(unittest.TestCase):
    """Owner: "Pandit ji wali voice" — a cron started early or late must not turn the video into Madhur."""

    def test_waits_only_while_there_is_time(self):
        import datetime as dt
        ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
        out = lambda: False
        with self.assertRaises(independent.PanditLater):            # 08:04 IST the day before (15 Dec case)
            independent.pandit_wait("2026-12-15", dt.datetime(2026, 12, 14, 8, 4, tzinfo=ist), out)
        independent.pandit_wait("2026-12-15", dt.datetime(2026, 12, 14, 20, 31, tzinfo=ist), out)   # last chance: Madhur
        independent.pandit_wait("2026-12-15", dt.datetime(2026, 12, 15, 9, 0, tzinfo=ist), out)     # the day itself
        independent.pandit_wait("2026-12-15", dt.datetime(2026, 12, 14, 8, 4, tzinfo=ist), lambda: True)

    def test_probe_waits_only_on_a_refusal(self):
        import urllib.error
        def refuse(code):
            def audio(*a):
                raise urllib.error.HTTPError("u", code, "x", {}, None)
            return audio
        self.assertFalse(bhakti_voice.pandit_ready("k", refuse(429)))
        self.assertTrue(bhakti_voice.pandit_ready("k", refuse(500)))
        self.assertTrue(bhakti_voice.pandit_ready("k", lambda *a: (b"", True, "24000")))
        with patch.dict(os.environ, {}, clear=True):
            self.assertTrue(bhakti_voice.pandit_ready())

    def test_no_picture_is_made_when_waiting(self):
        p = {"panchang": {"date": "2099-01-02"}}
        with patch.object(bhakti_voice, "pandit_ready", return_value=False), \
             patch.object(independent.rashifal_art, "daily", side_effect=AssertionError("picture made")):
            with self.assertRaises(independent.PanditLater):
                independent.produce_daily(p, Path("/nonexistent"), Path("/nonexistent"), "sanatan", "x")


class SachSamjhoTest(unittest.TestCase):
    """Owner: "automatic youtube watch kare, phir jo sabse jyada search ... uski automatic short or long video"."""

    def test_demand_from_suggestions_and_popular_videos(self):
        import json as j
        import yt_topics

        def get(url):
            if "suggestqueries" in url:
                return j.dumps(["q", ["चीनी कैसे बनती है", "ice cream kaise banti hai"]])
            if "/search?" in url:
                return j.dumps({"items": [{"id": {"videoId": "a"}}, {"id": {"videoId": "b"}}]})
            return j.dumps({"items": [
                {"snippet": {"title": "Factory में पेंसिल कैसे बनती है", "publishedAt": "2026-12-10T00:00:00Z"}, "statistics": {"viewCount": "900000"}},
                {"snippet": {"title": "small", "publishedAt": "2026-12-10T00:00:00Z"}, "statistics": {"viewCount": "10"}}]})
        top = yt_topics.demand("चीज़ें कैसे बनती हैं", key="k", get=get)
        self.assertEqual(top[0]["q"], "Factory में पेंसिल कैसे बनती है")                    # most watched first
        self.assertIn("चीनी कैसे बनती है", [x["q"] for x in top])
        self.assertEqual(yt_topics.demand("चीज़ें कैसे बनती हैं", key="", get=lambda u: 1 / 0), [])  # offline: nothing

    def test_long_video_twice_a_week(self):
        import khoj
        days = {f"2026-12-{n}": khoj.which_for(f"2026-12-{n}") for n in range(14, 21)}
        self.assertEqual([d for d, w in days.items() if w == "both"], ["2026-12-14", "2026-12-17"])

    def test_failed_script_makes_no_video_and_a_deleted_topic_is_never_reused(self):
        import khoj
        with TemporaryDirectory() as d:
            with patch.object(khoj, "TOPICS", d), patch.object(khoj, "DAILY", os.path.join(d, "daily.json")):
                ask = lambda p: '{"topic": "बादल क्यों गरजते हैं?", "demand": "badal kyon garajte"}'
                def bad(t):
                    raise RuntimeError("review failed")
                self.assertIsNone(khoj.cmd_daily("2026-12-15", ask=ask, script=bad, want=[]))
                self.assertEqual(khoj.daily_list()[0]["state"], "failed")
                khoj.save_daily([dict(khoj.daily_list()[0], state="deleted", slug="badal")])
                with self.assertRaises(RuntimeError):                                   # never offered again
                    khoj.pick_topic("2026-12-16", ask=ask, want=[])

    def test_channel_name_and_hopeful_ending(self):
        import khoj, writer
        self.assertIn("सच समझो", khoj.TOPIC_RULES)
        self.assertIn("hopeful", writer.RULES)
        self.assertIn("curious", writer.RULES)


class SachSamjhoFixesTest(unittest.TestCase):
    """Owner (14 Dec): "Haan, teeno sudhaar aur Short 45–55 sec karo"."""

    def test_short_is_kept_when_the_long_video_fails(self):
        import khoj
        with TemporaryDirectory() as d:
            topic = Path(d, "t"); topic.mkdir()
            (topic / "script.md").write_text("x", encoding="utf-8")
            s = {"short": [{"image": "a"}], "long": [{"image": "b"}], "sources": [], "title": "t", "topic": "t",
                 "description": "", "tags": []}
            made = []
            def fake(fmt, *_):
                if fmt == "long":
                    raise RuntimeError("Madhur voice failed 6 times for line 12")
                made.append(fmt)
            with patch.object(khoj, "TOPICS", d), patch.object(khoj.scriptmd, "parse", return_value=s), \
                 patch.object(khoj, "make_format", side_effect=fake), patch.object(khoj, "finish") as fin:
                with self.assertRaises(khoj.PartlyMade):
                    khoj.cmd_make("t", "both")
            self.assertEqual(made, ["short"])
            self.assertEqual(fin.call_args[0][3], ["short"])            # youtube.txt + thumbnail from the Short

    def test_madhur_tries_six_times(self):
        import media
        calls = []
        def flaky(n):
            def synth(text, rate, path):
                calls.append(rate)
                if len(calls) <= n:
                    raise ConnectionError("closed")
                Path(path).write_bytes(b"")
            return synth
        with TemporaryDirectory() as d, patch.object(media.time, "sleep"), \
             patch("subprocess.run", side_effect=lambda cmd, check: Path(cmd[-1]).write_bytes(_wav_bytes(1.0))):
            out = media.madhur_voices(d, [{"text": "नमस्ते", "mood": "normal"}], log=lambda *a: None, synth=flaky(5))
            self.assertEqual(len(calls), 6)
            self.assertAlmostEqual(out[0][1], 1.0, places=1)
            calls.clear()
            with self.assertRaises(RuntimeError):
                media.madhur_voices(d, [{"text": "दूसरा", "mood": "normal"}], log=lambda *a: None, synth=flaky(6))
            self.assertEqual(media.madhur_voices.__defaults__[-1], 0)

    def test_short_voice_made_faster_when_over_55_seconds(self):
        import khoj
        lines = [{"text": "x"}] * 7
        long_voice = [("a.wav", 25.0)] * 7      # 177 s: over the 170 s Sach Samjho limit
        asked = []
        def again(k):
            asked.append(k)
            return [("b.wav", 22.0)] * 7
        with patch.dict(khoj.VOICE, {"provider": "madhur"}), patch.object(khoj, "short_seconds",
                side_effect=lambda l, vf: sum(x for _, x in vf) + 2.3):
            vf = khoj.fit_short(lines, long_voice, "hi-IN", again)
        self.assertEqual(asked, [10])
        self.assertLessEqual(sum(x for _, x in vf) + 2.3, khoj.SHORT_MAX)

    def test_writer_asks_for_a_1_to_3_minute_short(self):
        import writer
        self.assertIn("90-150 seconds", writer.RULES)


def _wav_bytes(seconds):
    import io, wave as w
    buf = io.BytesIO()
    with w.open(buf, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(24000)
        f.writeframes(b"\0\0" * int(24000 * seconds))
    return buf.getvalue()


class FreeLimitsWatchdogTest(unittest.TestCase):
    """Owner (15 Dec): free limits in the app, skipped runs started by themselves, Kaggle clips that arrive in time."""

    def setUp(self):
        import limits
        limits._seen.clear()

    def notes(self, fn):
        import io, contextlib
        buf = io.StringIO()
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), contextlib.redirect_stdout(buf):
            fn()
        return [l for l in buf.getvalue().splitlines() if l.startswith("::notice title=free-limit::")]

    def test_note_once_and_parse(self):
        import limits, io, contextlib
        got = self.notes(lambda: [limits.note("gemini", "used-up", "Gemini said 429") for _ in range(3)])
        self.assertEqual(got, ["::notice title=free-limit::gemini=used-up Gemini said 429"])
        self.assertEqual(limits.parse("gemini=used-up Gemini said 429"), ("gemini", "used-up", "Gemini said 429"))
        self.assertIsNone(limits.parse("weather=ok"))
        buf = io.StringIO()
        with patch.dict(os.environ, {"GITHUB_ACTIONS": ""}), contextlib.redirect_stdout(buf):
            limits.note("kaggle", "ok")
        self.assertEqual(buf.getvalue(), "")              # tests and local runs stay quiet

    def test_cloudflare_limit_is_noted(self):
        import media, urllib.error, io
        err = urllib.error.HTTPError("u", 429, "limit", {}, io.BytesIO(b"daily neurons used"))
        with TemporaryDirectory() as d, patch.dict(os.environ, {"CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "t"}), \
                patch.object(media, "_post", side_effect=err):
            got = self.notes(lambda: self.assertRaises(RuntimeError, media.make_images, d, [{"image": "a temple"}], lambda *_: None))
        self.assertEqual(got, ["::notice title=free-limit::cloudflare=used-up 0 of 1 pictures made"])

    def test_pandit_probe_notes_gemini(self):
        import urllib.error, io
        def refuse(*_):
            raise urllib.error.HTTPError("u", 429, "quota", {}, io.BytesIO(b""))
        got = self.notes(lambda: self.assertFalse(bhakti_voice.pandit_ready("k", refuse)))
        self.assertEqual(got, ["::notice title=free-limit::gemini=used-up Gemini said 429"])

    def test_kaggle_clip_is_light_enough_to_arrive(self):
        import gpu_pool, gpu_clip
        self.assertEqual(gpu_pool.kaggle_size((832, 480)), (640, 352))
        self.assertEqual(gpu_pool.kaggle_size((576, 576)), (576, 576))
        for w, h in (gpu_pool.kaggle_size((832, 480)), gpu_pool.kaggle_size((480, 832))):
            self.assertEqual((w % 32, h % 32), (0, 0))
        # the old request (832x480, 49 frames, 30 steps) was ~8x the measured 200 s clip; the new one ~2x
        self.assertGreater(gpu_pool.kaggle_seconds(832, 480, 49, 30), 1500)
        self.assertLess(gpu_pool.kaggle_seconds(640, 352), 450)
        with patch.object(gpu_clip, "credentials", return_value="u"), patch.object(gpu_pool.hf_clip, "available", return_value=False), \
                patch.object(gpu_clip, "run", return_value={}) as run:
            (kaggle,) = gpu_pool.providers(size=(832, 480), only=("kaggle",))
            kaggle["run"]([("a", b"x", "p")], "out", 0)
        self.assertEqual(run.call_args.kwargs, {"width": 640, "height": 352, "frames": 41, "steps": 16})
        self.assertEqual(kaggle["per_clip"], gpu_pool.kaggle_seconds(640, 352))
        # 35 minutes for a Short: about 4 clips fit, not 8
        self.assertLessEqual(len(gpu_pool.share([(str(i), b"", "") for i in range(8)], [kaggle], 35 * 60)["kaggle"]), 4)

    def test_kaggle_notebook_stops_when_we_stop_waiting(self):
        import gpu_clip, time as t
        with patch.object(gpu_clip, "accounts", return_value=[("u", {})]), \
                patch.object(gpu_clip, "submit", side_effect=RuntimeError("Kaggle push failed: Maximum batch GPU session count of 2 reached")) as sub:
            got = self.notes(lambda: gpu_clip.run([("a", b"x", "p")], "s", "o", t.monotonic() + 1800, width=64, height=64))
        self.assertTrue(1800 <= sub.call_args.kwargs["timeout"] <= 1925)
        self.assertEqual(got, ["::notice title=free-limit::kaggle=failed both free GPU sessions are busy (old notebooks running)"])

    def test_early_job_fits_the_hour(self):
        import gpu_prep
        sent = {}
        def push(jobs, slug, user, **kw):
            sent.update(kw, n=len(jobs))
        with TemporaryDirectory() as d:
            note = gpu_prep.send("rashifal", "2026-12-17", [(str(i), b"x", "p") for i in range(12)], (576, 576), d, user="u", push=push)
        self.assertEqual(note["state"], "sent")
        self.assertEqual((sent["timeout"], sent["frames"], sent["steps"]), (3600, 41, 16))
        self.assertLess(sent["n"], 12)
        self.assertEqual(note["clips_sent"], sent["n"])

    def ist(self, day, hm):
        import datetime as dt, watchdog
        return dt.datetime.fromisoformat(f"{day}T{hm}:00").replace(tzinfo=watchdog.IST)

    def test_rashifal_watch_hours(self):
        import watchdog, datetime as dt
        self.assertEqual(watchdog.rashifal_day(self.ist("2026-12-15", "18:00")), dt.date(2026, 12, 16))
        self.assertEqual(watchdog.rashifal_day(self.ist("2026-12-16", "06:00")), dt.date(2026, 12, 16))
        self.assertIsNone(watchdog.rashifal_day(self.ist("2026-12-15", "12:00")))

    def test_free_space_draws_when_cloudflare_is_used_up(self):
        import hf_image, media, tempfile, urllib.error, io
        from PIL import Image
        def used_up(url, *a, **k):
            raise urllib.error.HTTPError(url, 429, "limit", {}, io.BytesIO(b"daily neurons limit"))
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "x.png"; Image.new("RGB", (8, 8), "red").save(src)
            asked = []
            class Space:
                def __init__(self, good): self.good = good
                def predict(self, **k):
                    asked.append(k["prompt"])
                    if not self.good: raise RuntimeError("runs limit")
                    return (str(src), 1)
            env = {"CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "b", "HF_TOKEN_CHANNEL": "own", "HF_TOKEN": "common"}
            lines = [{"image": "one"}, {"image": "two"}]
            with patch.dict(os.environ, env, clear=True), patch.object(media, "_post", used_up), \
                 patch.object(hf_image.make, "__defaults__", (print, lambda token: Space(token == "common"))):
                media.make_images(d, lines, log=lambda *a: None, style="S ")
            self.assertEqual(asked, ["S one", "S one", "S two"])        # own account refused, the common one drew both
            self.assertTrue(all(os.path.exists(media.image_file(d, l["image"])) for l in lines))
            with patch.dict(os.environ, {"CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "b"}, clear=True), patch.object(media, "_post", used_up):
                with self.assertRaisesRegex(RuntimeError, "daily free picture limit"):          # no account: stops as before
                    media.make_images(d, [{"image": "three"}], log=lambda *a: None)

    def test_free_quota_needs_a_hub_that_can_read_it(self):
        """24 Dec: huggingface_hub <2 has no get_zero_gpu_quota, so hf_clip.left() was always 0 and no clip was made."""
        for f in Path(__file__).resolve().parents[1].glob(".github/workflows/*.yml"):
            self.assertNotRegex(f.read_text(encoding="utf-8"), r"huggingface_hub[^\"']*<2[\"']", f.name)

    def test_rashifal_action(self):
        import watchdog, datetime as dt
        d = dt.date(2026, 12, 16)
        evening, late = self.ist("2026-12-15", "18:00"), self.ist("2026-12-15", "21:00")
        old = {"status": "completed", "updated_at": "2026-12-15T11:00:00Z"}
        self.assertTrue(watchdog.rashifal_action(evening, d, False, []))                    # GitHub skipped it
        self.assertIsNone(watchdog.rashifal_action(evening, d, True, []))                   # already made
        self.assertIsNone(watchdog.rashifal_action(evening, d, False, [{"status": "in_progress"}]))
        self.assertIsNone(watchdog.rashifal_action(evening, d, False, [old]))               # deferred: next cron
        self.assertTrue(watchdog.rashifal_action(late, d, False, [old]))                    # still missing at 21:00
        self.assertIsNone(watchdog.rashifal_action(late, d, False, [old] * watchdog.MAX_RASHIFAL_RUNS))

    def test_daily_action(self):
        import watchdog
        self.assertIsNone(watchdog.daily_action(self.ist("2026-12-15", "18:00"), watchdog.KHOJ_FROM, [], "x"))
        self.assertTrue(watchdog.daily_action(self.ist("2026-12-15", "19:30"), watchdog.KHOJ_FROM, [], "x"))
        self.assertIsNone(watchdog.daily_action(self.ist("2026-12-15", "19:30"), watchdog.KHOJ_FROM, [{"id": 1}], "x"))

    def test_start_missing_dispatches_what_github_skipped(self):
        import watchdog, urllib.error, io
        posts = []
        def get(method, path, body=None):
            if method == "POST":
                posts.append((path, body)); return {}
            if path.startswith("/git/refs/tags/"):
                raise urllib.error.HTTPError(path, 404, "nf", {}, io.BytesIO(b""))
            if "khoj-daily" in path:
                return {"workflow_runs": [{"id": 9, "status": "completed"}]}
            return [] if path.startswith("/releases") else {"workflow_runs": []}
        done = watchdog.start_missing(get, self.ist("2026-12-15", "20:00"))
        self.assertEqual([x["did"] for x in done], ["पर्व 2026-12-17"])     # owner, 24 Dec: no daily Rashifal any more
        posts.clear()
        with patch.object(watchdog, "DAILY_RASHIFAL", True):
            done = watchdog.start_missing(get, self.ist("2026-12-15", "20:00"))
        self.assertEqual(posts, [
            ("/actions/workflows/independent-studios.yml/dispatches",
             {"ref": "main", "inputs": {"channel": "sanatan", "topic": "दैनिक राशिफल 2026-12-16", "which": "short"}}),
            ("/actions/workflows/festival-videos.yml/dispatches", {"ref": "main", "inputs": {"date": "2026-12-17"}})])
        self.assertEqual([x["did"] for x in done], ["राशिफल 2026-12-16", "पर्व 2026-12-17"])

    def test_collect_keeps_the_newest_note(self):
        import watchdog
        def get(method, path, body=None):
            if "/workflows/independent-studios.yml/" in path:
                return {"workflow_runs": [{"id": 1, "created_at": "2026-12-15T10:31:00Z", "updated_at": "x", "display_title": "राशिफल"}]}
            if "/workflows/khoj-video.yml/" in path:
                return {"workflow_runs": [{"id": 2, "created_at": "2026-12-15T12:41:00Z", "updated_at": "x", "display_title": "सच समझो"}]}
            if "/workflows/" in path:
                return {"workflow_runs": []}
            if path.startswith("/actions/runs/1/"):
                return {"jobs": [{"id": 11, "completed_at": "2026-12-15T11:00:00Z"}]}
            if path.startswith("/actions/runs/2/"):
                return {"jobs": [{"id": 22, "completed_at": "2026-12-15T13:00:00Z"}]}
            if path.startswith("/check-runs/11/"):
                return [{"title": "free-limit", "message": "gemini=ok Pandit voice made"},
                        {"title": "free-limit", "message": "kaggle=late 3 clips, running after 45 min"}, {"title": "other", "message": "x"}]
            return [{"title": "free-limit", "message": "kaggle=ok 2 of 3 clips in 30 min"}]
        got = watchdog.collect(get, self.ist("2026-12-15", "19:00"))
        self.assertEqual({k: v["state"] for k, v in got.items()}, {"gemini": "ok", "kaggle": "ok"})
        self.assertEqual(got["kaggle"]["run"], 2)

    def test_status_file_written_only_on_change(self):
        import watchdog
        now = self.ist("2026-12-15", "19:00")
        with TemporaryDirectory() as d:
            f = Path(d) / "status" / "limits.json"
            self.assertTrue(watchdog.write(now, {"gemini": {"state": "ok"}}, [], f))
            self.assertFalse(watchdog.write(self.ist("2026-12-15", "20:00"), {"gemini": {"state": "ok"}}, [], f))
            self.assertTrue(watchdog.write(now, {"gemini": {"state": "ok"}}, [{"at": "2026-12-15T20:00+05:30", "did": "x", "why": "y"}], f))
            self.assertEqual(len(json.loads(f.read_text())["watchdog"]), 1)
            # yesterday's log does not carry over
            self.assertTrue(watchdog.write(self.ist("2026-12-16", "09:00"), {"gemini": {"state": "ok"}}, [], f))
            self.assertEqual(json.loads(f.read_text())["watchdog"], [])


class ShortsFiftySecondsTest(unittest.TestCase):
    """Owner (15 Dec): "koi bhi short video 50 second se jyada na ho"; the full Rashifal becomes a 16:9 long video."""

    def test_limits(self):
        import rashifal, khoj, festival_video, kahani, episode, writer
        self.assertEqual(rashifal.LUCKY_MAX, 55.0)
        self.assertEqual(khoj.SHORT_MAX, 170)            # owner (19 Dec): Sach Samjho Shorts 1-3 minutes
        self.assertEqual(festival_video.SHORT_MAX, 50.0)
        self.assertLessEqual(kahani.PART_SECONDS[1], 50)
        self.assertLessEqual(episode.SHORT_SECONDS[1] + 3, 50)
        self.assertIn("90-150 seconds", writer.RULES)

    def test_sach_samjho_short_trimmed_keeping_start_and_end(self):
        import khoj
        lines = [{"text": str(i)} for i in range(8)]
        vf = [("a", 25.0)] * 8
        with patch.object(khoj, "short_seconds", lambda ls, v: sum(x[1] for x in v)), patch.object(khoj, "log", lambda *a: None):
            kept, v2, imgs = khoj.trim_short(lines, vf, [f"p{i}" for i in range(8)])
        self.assertLessEqual(sum(x[1] for x in v2), khoj.SHORT_MAX)
        self.assertEqual((kept[0]["text"], kept[-2]["text"], kept[-1]["text"]), ("0", "6", "7"))
        self.assertEqual([x["text"] for x in kept], [p[1:] for p in imgs])

    def test_rashifal_long_video_is_16_9_with_the_sign_lit(self):
        import rashifal_wide, panchang
        info = panchang.compute("2026-12-16")
        im = rashifal_wide.panel(info, "मेष")
        self.assertEqual(im.size, (1920, 1080))
        self.assertEqual(im.getpixel((960, 540))[3], 0)               # the middle is left for the video
        lit = im.getpixel((rashifal_wide.W - rashifal_wide.SIDE + 60, 250))
        dark = rashifal_wide.panel(info, None).getpixel((rashifal_wide.W - rashifal_wide.SIDE + 60, 250))
        self.assertGreater(lit[3], dark[3] + 100)                       # the box of the sign being read is solid gold
        with TemporaryDirectory() as d:
            v = Path(d) / "v.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=navy:s=1080x1920:r=30:d=3", "-f", "lavfi",
                            "-i", "sine=f=300:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(v)], check=True)
            lines = [dict(kind="hook", slot=1.0), dict(kind="sign", sign="मेष", slot=1.0), dict(kind="end", slot=1.0)]
            dst = rashifal_wide.widen(v, Path(d) / "long.mp4", lines, info, Path(d) / "w")
            import independent_quality
            meta = independent_quality.verify_video(dst, 1920, 1080, 3.0)
            self.assertEqual((meta["width"], meta["height"]), (1920, 1080))


class PaidGpuCameraTest(unittest.TestCase):
    """Owner (15 Dec): Modal paid GPU within ₹750 a month, spread over the month, only with the month's approval and
    only after the free GPUs; camera turns (roll) on the 3D photos."""
    ENV = {"MODAL_GPU_USD_PER_HOUR": "1.0", "INR_PER_USD": "90"}

    def now(self, day, hm="12:00"):
        import datetime as dt, gpu_budget
        return dt.datetime.fromisoformat(f"{day}T{hm}:00").replace(tzinfo=gpu_budget.IST)

    def test_allowance_needs_approval_price_and_spreads_the_month(self):
        import gpu_budget
        ok = {"enabled": True, "approved_month": "2026-12"}
        n = self.now("2026-12-15")
        self.assertEqual(gpu_budget.allowance(n, {}, {}, self.ENV)[0], 0)                       # not allowed this month
        self.assertEqual(gpu_budget.allowance(n, {"enabled": True, "approved_month": "2026-11"}, {}, self.ENV)[0], 0)
        self.assertEqual(gpu_budget.allowance(n, dict(ok, enabled=False), {}, self.ENV)[0], 0)  # stopped in the app
        self.assertEqual(gpu_budget.allowance(n, ok, {}, {})[0], 0)                             # no price: never guessed
        can, why = gpu_budget.allowance(n, ok, {}, self.ENV)
        self.assertAlmostEqual(can, min(750 / 17, gpu_budget.PER_VIDEO_MAX_INR), places=2)   # 17 days left in December
        led = {"month": "2026-12", "spent_inr": 705, "days": {}}
        can, why = gpu_budget.allowance(n, ok, led, self.ENV)
        self.assertAlmostEqual(can, 45 / 17, places=2); self.assertIn("90%", why)                # past 90 %: only the hook, small share
        self.assertIn("70%", gpu_budget.allowance(n, ok, dict(led, spent_inr=530), self.ENV)[1])  # 70 %: a warning
        self.assertNotIn("⚠️", gpu_budget.allowance(n, ok, dict(led, spent_inr=500), self.ENV)[1])
        led = {"month": "2026-12", "spent_inr": 740, "days": {"2026-12-15": 10}}
        self.assertEqual(gpu_budget.allowance(n, ok, led, self.ENV)[0], 0)                      # today's share already used
        led = {"month": "2026-12", "spent_inr": 750, "days": {}}
        self.assertEqual(gpu_budget.allowance(n, ok, led, self.ENV)[0], 0)                      # the month's limit
        led = {"month": "2026-11", "spent_inr": 750, "days": {}}
        self.assertGreater(gpu_budget.allowance(n, ok, led, self.ENV)[0], 0)                    # last month does not count

    def test_ledger_counts_each_spend_once_and_resets_monthly(self):
        import gpu_budget
        n = self.now("2026-12-15", "20:00")
        spends = [(1, 12.5, "2026-12-15T11:00:00Z#9-0"), (1, 12.5, "2026-12-15T11:00:00Z#9-1"), (2, 3.0, "2026-11-30T10:00:00Z#4-0")]
        led = gpu_budget.add_spends({}, spends, n)
        self.assertEqual(led["spent_inr"], 25.0)                                               # two equal spends, Nov not counted
        self.assertEqual(gpu_budget.add_spends(led, spends, n), led)                            # the next hour adds nothing
        self.assertEqual(led["days"]["2026-12-15"], 25.0)
        self.assertEqual(gpu_budget.add_spends(led, [], self.now("2027-01-01"))["spent_inr"], 0.0)

    def test_modal_makes_only_what_the_money_pays_and_charges_it(self):
        import modal_clip, gpu_budget, time as t
        calls = {}

        class Call:
            def get(self, timeout):
                calls["timeout"] = timeout
                return {"a.mp4": b"x" * 3000}

        class Fn:
            def spawn(self, src):
                calls["src"] = src
                return Call()

        class App:
            def run(self):
                import contextlib
                return contextlib.nullcontext()
        with patch.dict(os.environ, dict(self.ENV, MODAL_TOKEN_ID="ak-1", MODAL_TOKEN_SECRET="as-2")), TemporaryDirectory() as d:
            rate = gpu_budget.rupees_per_second()
            money = rate * (modal_clip.START_SECONDS + modal_clip.CLIP_SECONDS * 1.5)        # pays for one clip, not two
            rep = modal_clip.run([("a", b"img", "p"), ("b", b"img", "p")], d, t.monotonic() + 3600,
                                 allowance=(money, "ok"), make_app=lambda limit: (calls.update(limit=limit) or App(), Fn(), None))
            self.assertEqual(list(rep["clips"]), ["a"])
            self.assertTrue(rep["ok"])
            self.assertLessEqual(calls["limit"], money / rate + 1e-6)          # Modal itself stops when the money ends
            self.assertIn("rupees", rep)
            rep = modal_clip.run([("a", b"img", "p")], d, t.monotonic() + 3600, allowance=(0, "इजाज़त नहीं"))
            self.assertEqual(rep["state"], "no-budget")

    def test_pool_pays_only_for_the_hook_the_free_gpus_missed(self):
        import gpu_pool, time as t
        paid_got = []
        free = gpu_pool.provider("kaggle", lambda jobs, out, dl: {"clips": {j[0]: {"ok": j[0] != "hook"} for j in jobs}}, 1, 1, 8)
        paid = dict(gpu_pool.provider("modal", lambda jobs, out, dl: (paid_got.extend(j[0] for j in jobs),
                                                                       {"ok": True, "clips": {j[0]: {"ok": True} for j in jobs}})[1], 1, 1, 1), paid=True)
        jobs = [("hook", b"", ""), ("b", b"", ""), ("c", b"", "")]
        with patch.object(gpu_pool, "PAID_WINDOW", 0):
            rep = gpu_pool.run(jobs, "out", t.monotonic() + 600, found=[free, paid])
        self.assertEqual(paid_got, ["hook"])
        self.assertEqual(rep["by"], {"hook": "modal", "b": "kaggle", "c": "kaggle"})
        paid_got.clear()
        free_all = gpu_pool.provider("kaggle", lambda jobs, out, dl: {"clips": {j[0]: {"ok": True} for j in jobs}}, 1, 1, 8)
        with patch.object(gpu_pool, "PAID_WINDOW", 0):
            gpu_pool.run(jobs, "out", t.monotonic() + 600, found=[free_all, paid])
        self.assertEqual(paid_got, [])                                        # the free GPU made it: nothing paid

    def test_paid_gpu_only_where_a_short_asks_for_it(self):
        import gpu_pool
        with patch.object(gpu_pool.modal_clip, "available", return_value=True), \
                patch.object(gpu_pool.gpu_budget, "allowance", return_value=(20.0, "ok")), \
                patch.object(gpu_pool.gpu_clip, "credentials", return_value=None), patch.object(gpu_pool.hf_clip, "available", return_value=False):
            self.assertEqual([p["name"] for p in gpu_pool.providers()], [])
            self.assertEqual([p["name"] for p in gpu_pool.providers(only=("kaggle", "modal"))], ["modal"])

    def test_camera_turns(self):
        import depth_camera, numpy as np
        from PIL import Image
        rng = np.random.default_rng(1)
        img = Image.fromarray(rng.integers(0, 255, (512, 512, 3), dtype=np.uint8))
        for name in ("roll-in", "orbit-roll", "spiral-out"):
            self.assertIn(name, depth_camera.ORDER)
            for size in ((108, 192), (192, 108)):
                a, b = (np.asarray(depth_camera.Shot(img, size, name).frame(u), float) for u in (0, 1))
                self.assertEqual(a.shape[:2], size[::-1])
                self.assertGreater(np.abs(a - b).mean(), 5)


class Dec20ThreeChangesTest(unittest.TestCase):
    """Owner (20 Dec): "Haan teeno banao" — a new shot every 2-3 s in every Short, a Bal Hanuman Short a day,
    quick (30-60 s) body-science and temple-history Shorts for सच समझो."""

    def test_khoj_short_cuts_every_two_to_three_seconds(self):
        import render
        from PIL import Image
        self.assertEqual({render.cut_index(t, 2.0) for t in (0, 1, 1.9)}, {0})        # a short hold: no cut
        shots = [render.cut_index(t, 8.0) for t in (0, 2.0, 3.0, 5.5, 7.9)]   # 8 s → three shots of 2.7 s
        self.assertEqual(shots, [0, 0, 1, 2, 2])
        im = Image.new("RGB", (120, 160), "white")
        im.paste((255, 0, 0), (0, 0, 60, 160))                                    # left half red

        def red(x):
            return sum(1 for p in x.getdata() if p == (255, 0, 0)) / (x.width * x.height)
        self.assertIs(render.framing(im, 0), im)
        self.assertEqual(render.framing(im, 1).size, im.size)
        self.assertGreater(red(render.framing(im, 1)), red(im))                   # closer on the left part
        self.assertLess(red(render.framing(im, 2)), red(im))                      # closer on the right part
        self.assertEqual(render.framing(im, 1).tobytes(), render.framing(im, 4).tobytes())   # the parts in turn

    def test_vertical_scene_cuts_and_landscape_stays_smooth(self):
        import numpy as np
        from PIL import Image, ImageDraw
        self.assertIn("mod(floor(on/", independent.beat_zoompan(125, 25, 0, 360, 640))
        with TemporaryDirectory() as d:
            d = Path(d)
            im = Image.new("RGB", (512, 512), "navy")
            dr = ImageDraw.Draw(im)
            for i in range(0, 512, 64):
                dr.line((i, 0, i, 512), fill="yellow", width=5)
            dr.ellipse((150, 150, 360, 360), fill="orange")
            im.save(d / "p.jpg")
            independent.run("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "5", d / "a.wav")
            independent.make_scene(d / "p.jpg", d / "a.wav", 5.0, d / "v.mp4", 360, 640, channel="sanatan", index=0)

            def at(t):
                raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(d / "v.mp4"),
                                               "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"])
                return np.frombuffer(raw, np.uint8).astype(float)
            inside = np.abs(at(0.3) - at(1.8)).mean()      # the same shot, slow push-in
            cut = np.abs(at(1.8) - at(3.4)).mean()         # across the cut at 2.5 s
            self.assertGreater(cut, 3 * inside)

    def test_rashifal_art_is_cut_every_two_to_three_seconds(self):
        import rashifal_3d
        self.assertEqual(rashifal_3d._beat(1.0, 2.0), (1.0, 0, 0))
        beats = [rashifal_3d._beat(t, 10.0) for t in (0.5, 3.0, 5.5, 8.0)]
        self.assertEqual(len(set(beats)), 4)

    def test_quick_categories_get_thirty_to_sixty_second_scripts(self):
        import khoj, writer
        self.assertIn(writer.SHORT_SPEC, writer.RULES)
        for old, _ in writer.QUICK_REVIEW:
            self.assertIn(old, writer.REVIEW)
        self.assertIn("30-60 seconds", writer.QUICK_SPEC)
        names = [c[0] for c in khoj.CATEGORIES]
        self.assertTrue(khoj.QUICK <= set(names))
        self.assertIn("मंदिरों का इतिहास", khoj.TOPIC_RULES)
        import yt_topics
        self.assertTrue(all(yt_topics.SEEDS.get(n) for n in khoj.QUICK))
        prompts = []
        with patch.object(writer, "gemini", side_effect=lambda prompt, key: (prompts.append(prompt), (_ for _ in ()).throw(RuntimeError("stop")))[1]), \
                patch.dict(os.environ, {"GEMINI_API_KEY": "x", "SARVAM_API_KEY": ""}):
            with self.assertRaises(RuntimeError):
                writer.write("हिचकी क्यों आती है?", quick=True)
        self.assertIn(writer.QUICK_SPEC, prompts[0])
        self.assertNotIn(writer.SHORT_SPEC, prompts[0])
        with TemporaryDirectory() as d, patch.object(khoj, "TOPICS", d), patch.object(khoj, "DAILY", os.path.join(d, "daily.json")):
            got = []
            day = next(f"2026-12-{n}" for n in range(14, 31)
                       if khoj.CATEGORIES[__import__("datetime").date(2026, 12, n).toordinal() % len(khoj.CATEGORIES)][0] in khoj.QUICK)
            khoj.cmd_daily(day, ask=lambda p: '{"topic": "हिचकी क्यों आती है?", "demand": ""}',
                           script=lambda t, **kw: got.append(kw) or "hichki", want=[])
            self.assertEqual(got, [{"quick": True}])

    def test_picture_seed_is_sent_and_dropped_if_cloudflare_refuses_it(self):
        import io, base64, urllib.error, media
        sent = []
        png = base64.b64encode(b"jpegbytes").decode()

        def post(url, body, headers, timeout=180):
            sent.append(dict(body))
            if "seed" in body and len(sent) == 1:
                raise urllib.error.HTTPError(url, 400, "bad", {}, io.BytesIO(b'{"errors":[{"message":"seed not allowed"}]}'))
            return {"result": {"image": png}}
        with TemporaryDirectory() as d, patch.object(media, "_post", post), \
                patch.dict(os.environ, {"CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "t"}), patch.object(media.limits, "note"):
            media.make_images(d, [{"image": "one"}, {"image": "two"}], log=lambda *a: None, extra={"seed": 5})
        self.assertEqual(sent[0]["seed"], 5)                          # asked with the seed
        self.assertTrue(all("seed" not in b for b in sent[1:]))       # refused: the rest without it, none failed
        self.assertEqual(len(sent), 3)

    def test_bal_hanuman_short_is_music_only_and_15_to_25_seconds(self):
        import bal_hanuman, media, youtube_upload
        tops = [bal_hanuman.topic(f"2026-12-{n}") for n in range(20, 20 + len(bal_hanuman.SCENES))]
        self.assertEqual(len(set(tops)), len(bal_hanuman.SCENES))                 # no repeat for 10 days
        for hook, blessing, shots in bal_hanuman.SCENES:
            self.assertEqual(len(shots), 7)
            self.assertTrue(15 <= sum(bal_hanuman.timings(len(shots))) <= 25)
        for day in (f"2026-12-{n}" for n in range(20, 30)):
            for shot, text in zip(bal_hanuman.scene(day)[2], bal_hanuman.prompts(day)):
                if "{c}" in shot:                                    # the action first, then one fixed look
                    self.assertTrue(text.startswith((bal_hanuman.WIDE, "close-up")), text)
                    self.assertTrue(text.endswith(bal_hanuman.CHAR))
                    self.assertLess(text.index(bal_hanuman.NAME), text.index(bal_hanuman.CHAR))
        self.assertIn("monkey face", bal_hanuman.CHAR)
        self.assertIn("tail", bal_hanuman.CHAR)
        self.assertEqual(bal_hanuman.seed("2026-12-21"), bal_hanuman.seed("2026-12-21"))
        self.assertNotEqual(bal_hanuman.seed("2026-12-21"), bal_hanuman.seed("2026-12-22"))
        meta = youtube_upload.parse_metadata(bal_hanuman.youtube_text("2026-12-20"), "short.mp4")
        self.assertTrue(meta["title"].startswith(bal_hanuman.scene("2026-12-20")[0]))
        self.assertIn("संगीत हमारा अपना", meta["description"])
        from PIL import Image

        def pictures(work, lines):
            os.makedirs(os.path.join(work, "img"), exist_ok=True)
            for k, line in enumerate(lines):
                Image.new("RGB", (256, 256), (30 * k, 120, 200)).save(media.image_file(str(work), line["image"]))
        with TemporaryDirectory() as d:
            out = bal_hanuman.make("2026-12-20", Path(d) / "out", pictures=pictures)
            meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                                       "-of", "json", str(out)]))
            video = next(s for s in meta["streams"] if s["codec_type"] == "video")
            self.assertEqual((video["width"], video["height"]), (1080, 1920))
            self.assertTrue(15 <= float(meta["format"]["duration"]) <= 25.5)
            self.assertEqual(sorted(p.name for p in (Path(d) / "out").iterdir()),
                             ["script.json", "short.mp4", "thumbnail.jpg", "youtube.txt"])

    def test_bal_hanuman_keeps_one_face_and_moves(self):
        """23 Dec: every picture of him is drawn from the one reference; clips replace the still shots; a used-up
        picture account hands over to the common one."""
        import io
        import bal_hanuman
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (768, 1344), (90, 60, 30)).save(buf, "PNG")
        day, asked = "2026-12-23", []

        def draw(model, form):
            asked.append((os.environ["CF_ACCOUNT_ID"], "input_image_0" in form))
            if os.environ["CF_ACCOUNT_ID"] == "one":
                raise RuntimeError("HTTP 429: used up")
            return buf.getvalue()

        def run(jobs, out, deadline):
            self.assertEqual([j[0] for j in jobs][:3], ["hanuman-0", "hanuman-6", "hanuman-1"])    # opening, closing first
            os.makedirs(out, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=96x160:r=16:d=3",
                            str(Path(out) / "hanuman-0.mp4")], check=True)
        env = {"CF_ACCOUNT_ID": "one", "CF_API_TOKEN": "t", "CF_ACCOUNT_ID_2": "two", "CF_API_TOKEN_2": "t2"}
        with TemporaryDirectory() as d, patch.dict(os.environ, env):
            images = bal_hanuman.same_face_pictures(d, day, draw=draw)
            self.assertEqual(len(images), 7)
            self.assertEqual([r for a, r in asked if a == "two"], ["{c}" in s for s in bal_hanuman.scene(day)[2]])
            self.assertEqual(list(bal_hanuman.moving(images, day, d, run)), [0])
            asked.clear()                                    # a repair of shot 2: one picture, no clip made twice
            bal_hanuman.forget(d, "2")
            self.assertEqual(bal_hanuman.same_face_pictures(d, day, draw=draw), images)
            self.assertEqual(len(asked), 1)
            again = []
            bal_hanuman.moving(images, day, d, lambda jobs, out, deadline: again.extend(j[0] for j in jobs))
            self.assertNotIn("hanuman-0", again)
            text = bal_hanuman.overlay(Path(d) / "t.png", "जय हनुमान")
            bal_hanuman.moving_shot(Path(d) / "gpu" / "hanuman-0.mp4", 1.2, text, Path(d) / "s.mp4")
            size = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries",
                                            "stream=width,height,nb_read_frames", "-of", "csv=p=0", str(Path(d) / "s.mp4")])
            self.assertEqual(size.decode().strip(), "1080,1920,30")



class ReviewChecksRulesTest(unittest.TestCase):
    def test_review_checks_duties_and_garbled_words(self):
        import writer
        self.assertIn("अनिवार्य", writer.REVIEW)
        self.assertIn("official government page", writer.REVIEW)
        self.assertIn("garbled", writer.REVIEW)


class SlugEndsCleanTest(unittest.TestCase):
    def test_cut_slug_has_no_trailing_hyphen(self):
        import re, writer
        src = open(writer.__file__, encoding="utf-8").read()
        self.assertIn('[:40].rstrip("-")', src)
        slug = re.sub(r"[^a-z0-9-]+", "-", "aasman neela kyon aur suryast laal kyon ho jata").strip("-")[:40].rstrip("-")
        self.assertFalse(slug.endswith("-"))


class KhojBigCaptionsTest(unittest.TestCase):
    def test_short_cards_have_at_most_three_words(self):
        import render
        text = "हवा के छोटे-छोटे कण, यानी नाइट्रोजन और ऑक्सीजन के अणु, नीली लहरों को बिखेर देते हैं।"
        seen = [render.short_chunk(text, t / 10, 4.0, render.BIG_WORDS) for t in range(40)]
        self.assertTrue(all(len(c.split()) <= 3 for c, _ in seen))
        self.assertEqual(sorted({i for _, i in seen}), list(range(len({i for _, i in seen}))))
        self.assertGreaterEqual(render.BIG_SIZE, .1)
        self.assertEqual(render.short_caption("एक दो तीन", 0, 1), "एक दो तीन")


class RashifalFallbackVoiceTest(unittest.TestCase):
    def test_every_rashifal_pace_exists_for_kokoro(self):
        import re, independent, independent_voice
        src = open(independent.__file__, encoding="utf-8").read()
        for name in set(re.findall(r'"(rashifal(?:-[a-z]+)?)"', src)):
            self.assertTrue(name in independent_voice.PROFILES or name in getattr(independent_voice, "PACE", {}), name)
        self.assertGreater(independent_voice.PROFILES["rashifal-faster"][0], independent_voice.PROFILES["rashifal-fast"][0])
        self.assertGreater(independent_voice.PROFILES["rashifal-fast"][0], independent_voice.PROFILES["rashifal"][0])

    def test_title_never_cut_inside_a_word(self):
        import rashifal
        t = "आज 2 राशियों को धैर्य से चलना है — क्या आपकी भी? | आज का राशिफल 21 दिसंबर 2026 | भरणी नक्षत्र और कुछ और शब्द"
        cut = rashifal._cut(t, 80)
        self.assertLessEqual(len(cut), 80); self.assertTrue(t.startswith(cut)); self.assertIn(t[len(cut)], " |")


class CinematicLookTest(unittest.TestCase):
    def test_only_vertical_sanatan_scenes_get_the_film_look(self):
        import independent as I
        self.assertTrue(I.cinematic("sanatan", 1080, 1920))
        self.assertFalse(I.cinematic("sanatan", 1920, 1080))
        self.assertFalse(I.cinematic("rashifal", 1080, 1920))
        self.assertFalse(I.cinematic("makeover", 1080, 1920))
        for part in ("vignette", "noise", "colorbalance"):
            self.assertIn(part, I.GRADE)

    def test_dust_clip_loops_and_is_reused(self):
        import tempfile, subprocess, independent as I
        with tempfile.TemporaryDirectory() as d:
            a = I.dust_clip(d, 108, 192)
            self.assertTrue(a.exists()); self.assertEqual(I.dust_clip(d, 108, 192), a)
            sec = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(a)],
                                       capture_output=True, text=True).stdout)
            self.assertAlmostEqual(sec, I.DUST_SECONDS, delta=0.1)


class VarshPaceTest(unittest.TestCase):
    def test_varsh_short_speaks_at_the_story_pace(self):
        import independent
        src = open(independent.__file__, encoding="utf-8").read()
        self.assertIn('rashi_varsh.rules_for(topic):\n            profile = "katha-short"', src)
        wf = open(Path(independent.__file__).parent.parent / ".github/workflows/daily-katha.yml", encoding="utf-8").read()
        self.assertIn("pip install -q pyswisseph numpy pillow", wf)


class DepthMoveTest(unittest.TestCase):
    def test_depth_move_makes_a_moving_clip_or_steps_aside(self):
        import tempfile, numpy as np, depth_camera, independent as I
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            pic = Path(d) / "p.jpg"
            Image.new("RGB", (216, 384), (120, 80, 40)).save(pic)
            with unittest.mock.patch.object(depth_camera, "available", return_value=False):
                self.assertIsNone(I.depth_move(pic, 10, 25, 108, 192, 0, d))
            flat = lambda img: np.repeat(np.linspace(0, 1, img.size[1], dtype=np.float32)[:, None], img.size[0], 1)
            with unittest.mock.patch.object(depth_camera, "available", return_value=True), \
                 unittest.mock.patch.object(depth_camera, "depth", side_effect=flat):
                clip = I.depth_move(pic, 80, 25, 108, 192, 0, d)
            self.assertTrue(clip and clip.exists())
            n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                "stream=nb_read_frames", "-of", "csv=p=0", str(clip)], capture_output=True, text=True).stdout
            self.assertEqual(int(n), 80)


class SecondCloudflareAccountTest(unittest.TestCase):
    def test_limit_on_first_account_moves_to_the_second(self):
        import tempfile, io, base64, urllib.error, media
        used = []
        def post(url, body, headers):
            used.append(headers["Authorization"])
            if headers["Authorization"] == "Bearer t1":
                raise urllib.error.HTTPError(url, 429, "limit", {}, io.BytesIO(b"daily neurons limit"))
            return {"result": {"image": base64.b64encode(b"jpg").decode()}}
        env = {"CF_ACCOUNT_ID": "a1", "CF_API_TOKEN": "t1", "CF_ACCOUNT_ID_2": "a2", "CF_API_TOKEN_2": "t2"}
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict(os.environ, env), \
             unittest.mock.patch.object(media, "_post", side_effect=post):
            media.make_images(d, [{"image": "one"}, {"image": "two"}], log=lambda *a: None)
            self.assertEqual(used, ["Bearer t1", "Bearer t2", "Bearer t2"])
        env = {"CF_ACCOUNT_ID": "a1", "CF_API_TOKEN": "t1", "CF_ACCOUNT_ID_2": "", "CF_API_TOKEN_2": ""}
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict(os.environ, env), \
             unittest.mock.patch.object(media, "_post", side_effect=post):
            with self.assertRaisesRegex(RuntimeError, "daily free picture limit"):
                media.make_images(d, [{"image": "one"}], log=lambda *a: None)

if __name__=="__main__":
    unittest.main()
