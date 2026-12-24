"""Tests for the exam quiz channel (python studio/test_quiz.py). No network: Gemini, news and voice are faked."""
import json
import os
import shutil
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# the videos are drawn frame by frame (zoom, swipe, smooth timer); 10 fps keeps this suite as quick as it was, the
# real videos are 30 fps
os.environ.setdefault("QUIZ_FPS", "10")
import current_affairs as ca  # noqa: E402
import mcq_bank  # noqa: E402

RSS = b"""<?xml version="1.0"?><rss><channel>
<item><title>RBI keeps repo rate unchanged at 5.25 per cent - Reuters</title><source>Reuters</source>
<description>The Reserve Bank of India kept the repo rate unchanged at 5.25 per cent on Friday.</description>
<link>https://example.com/a</link><pubDate>Fri, 18 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>RBI keeps repo rate unchanged at 5.25% - The Hindu</title><source>The Hindu</source>
<description>The Monetary Policy Committee kept the repo rate unchanged at 5.25% for the third time.</description>
<link>https://example.com/b</link><pubDate>Fri, 18 Dec 2026 11:00:00 GMT</pubDate></item>
<item><title>Man arrested for rape in Delhi - The Hindu</title><source>The Hindu</source>
<description>Police arrested a man.</description><link>https://example.com/c</link>
<pubDate>Fri, 18 Dec 2026 11:00:00 GMT</pubDate></item>
<item><title>Court hearing on bail plea adjourned - Reuters</title><source>Reuters</source>
<description>A court adjourned the bail hearing.</description><link>https://example.com/d</link>
<pubDate>Fri, 18 Dec 2026 11:00:00 GMT</pubDate></item>
<item><title>Court hearing on bail plea adjourned - The Hindu</title><source>The Hindu</source>
<description>The bail hearing was adjourned.</description><link>https://example.com/e</link>
<pubDate>Fri, 18 Dec 2026 11:00:00 GMT</pubDate></item>
<item><title>Unknown blog claims new scheme launched - RandomBlog</title><source>RandomBlog</source>
<description>A blog says a scheme was launched.</description><link>https://example.com/f</link>
<pubDate>Fri, 18 Dec 2026 11:00:00 GMT</pubDate></item>
<item><title>Old story about a mission launch - Reuters</title><source>Reuters</source>
<description>Old.</description><link>https://example.com/g</link><pubDate>Mon, 01 Dec 2026 11:00:00 GMT</pubDate></item>
</channel></rss>"""
NOW = datetime(2026, 12, 19, 2, 0, tzinfo=timezone.utc)


def news():
    items = ca.parse_feed(RSS, "Google News", "aggregator")
    items = [x for x in items if ca.trusted(x) and NOW - x["when"] < ca.timedelta(hours=36)]
    stories = [ca.judge(s, ["rbi repo rate"]) for s in ca.group(items)]
    return {"stories": ca.usable(stories), "held": [], "feeds": ["✔ test"], "searches": ["rbi repo rate"]}


class NewsTest(unittest.TestCase):
    def test_two_sources_and_safety(self):
        got = news()["stories"]
        self.assertEqual(len(got), 1)                       # only the repo-rate story
        story = got[0]
        self.assertTrue(story["verified"])
        self.assertEqual(story["publishers"], ["Reuters", "The Hindu"])
        self.assertEqual(story["searched"], ["rbi repo rate"])
        items = ca.parse_feed(RSS, "Google News", "aggregator")
        self.assertNotIn("RandomBlog", {x["publisher"] for x in items if ca.trusted(x)})   # untrusted publisher
        safety = {s["title"][:10]: ca.judge(s)["safety"] for s in ca.group(items)}
        self.assertEqual(safety["Man arrest"], "block")
        self.assertEqual(safety["Court hear"], "review")

    def test_one_publisher_is_not_enough_but_an_official_one_is(self):
        one = {"title": "Mission launched", "items": [{"title": "Mission launched", "summary": "", "url": "u",
                                                       "publisher": "Reuters", "kind": "aggregator"}]}
        self.assertFalse(ca.judge(one)["verified"])
        pib = {"title": "Mission launched", "items": [{"title": "Mission launched", "summary": "", "url": "u",
                                                       "publisher": "PIB", "kind": "official"}]}
        self.assertTrue(ca.judge(pib)["verified"])

    def test_a_feed_that_fails_is_skipped(self):
        def get(url):
            if "pib" in url:
                raise OSError("down")
            return RSS
        items, report = ca.collect(get, NOW)
        self.assertTrue(any(r.startswith("✖ PIB") for r in report))
        self.assertTrue(items)


class ComputedTest(unittest.TestCase):
    def test_every_answer_comes_with_a_quick_trick_that_reaches_it(self):
        import random
        for maker in mcq_bank.MATH + mcq_bank.REASONING:
            rng = random.Random(maker.__name__)
            for _ in range(300):
                try:
                    q = maker(rng)
                except ValueError:
                    continue
                self.assertTrue(q["explain"].startswith("ट्रिक"), q)
                self.assertIn(q["options"][q["answer"]].replace(" किमी", ""), q["explain"], q)
                if maker is mcq_bank.m_percent:                       # only percentages with an easy trick
                    import re
                    pct = re.findall(r"(\d+)%", q["q"]) or re.findall(r"(\d+)%", q["options"][q["answer"]])
                    self.assertIn(pct[0], {"5", "10", "15", "20", "25", "30", "40", "50", "75"})

    def test_answers_are_computed_and_options_differ(self):
        for seed in range(150):
            for sub in ("math", "reasoning"):
                qs = mcq_bank.computed(sub, 5, seed)
                self.assertEqual(len(qs), 5)
                for q in qs:
                    self.assertEqual(len(set(q["options"])), 4, q)
                    self.assertIn(q["answer"], range(4))

    def test_some_answers_by_hand(self):
        import random
        q = mcq_bank.m_work(random.Random(1))
        a, b = [int(x) for x in __import__("re").findall(r"(\d+) दिन", q["q"])]
        self.assertEqual(int(q["options"][q["answer"]]), a * b // (a + b))
        q = mcq_bank.r_code(random.Random(2))
        self.assertIn(q["options"][q["answer"]], q["explain"])

    def test_a_reasoning_class_mixes_its_question_forms(self):
        """22 Dec: the letter-series class had 15 questions of one form; each topic now has several."""
        for maker in (mcq_bank.r_letters, mcq_bank.r_position, mcq_bank.r_code, mcq_bank.r_direction,
                      mcq_bank.r_age):
            import random
            rng, starts = random.Random(5), set()
            for _ in range(200):
                try:
                    q = maker(rng)
                    starts.add(__import__("re").sub(r"[A-Z0-9,;:.()×÷+−= ]+", " ", q["q"] + q["explain"]))
                except ValueError:
                    pass
            forms = 3 if maker in (mcq_bank.r_letters, mcq_bank.r_position) else 2
            self.assertGreaterEqual(len(starts), forms, maker.__name__)

    def test_new_reasoning_forms_by_hand(self):
        import random
        for seed in range(400):
            try:
                q = mcq_bank.r_position(random.Random(seed))
            except ValueError:
                continue
            a = q["options"][q["answer"]]
            if "विपरीत" in q["q"]:
                self.assertEqual(ord(a) - 64 + ord(q["q"].split("में ")[1][0]) - 64, 27)
            elif "दाएँ से" in q["q"]:
                n = int(q["q"].split("दाएँ से ")[1].split("वाँ")[0])
                self.assertEqual(a, chr(91 - n))

    def test_a_bare_list_reply_is_read_as_the_asked_list(self):
        reply = '[{"q": "x", "options": ["a", "b", "c", "d"], "answer": 0}]'
        self.assertEqual(mcq_bank._ask_json(lambda p: reply, "p", "questions")["questions"][0]["q"], "x")
        self.assertEqual(mcq_bank._ask_json(lambda p: reply, "p"), {})
        self.assertEqual(mcq_bank._ask_json(lambda p: "not json", "p", "ok"), {})

    def test_a_short_has_a_quick_start_and_a_quick_end(self):
        """22 Dec: the Maths Short spent 26 s on its intro and outro, which left 1 question in it."""
        import quiz_video
        q = dict(mcq_bank.computed("math", 1, "2026-12-22")[0], topic="साधारण ब्याज", lesson=["अ।", "ब।"],
                 hook={"q": "ये सवाल 10 सेकंड में?", "a": "ट्रिक से"})
        short = quiz_video.lines_for([q, dict(q)], "short", "गणित", "d")
        long_ = quiz_video.lines_for([q, dict(q)], "long", "गणित", "d")
        self.assertLess(len(short[0]["text"]), 60)
        self.assertEqual(short[-1]["text"], quiz_video.SHORT_OUTRO)
        self.assertGreater(len(long_[0]["text"]), len(short[0]["text"]) + 40)
        ca = dict(q, subject="ca", topic=None, hook=None)
        self.assertNotIn("नमस्ते", quiz_video.lines_for([ca, dict(ca)], "short", mcq_bank.SUBJECTS["ca"][0], "d")[0]["text"])

    def test_every_short_is_a_quick_quiz(self):
        """22 Dec, owner: "shorts mein jyada se jyada sawal, time 2-3 second": one news Short of many stories, never
        a Short of one or two questions."""
        import quiz as qz
        ca = [{"q": f"ख़बर {i}?", "subject": "ca", "options": [f"a{i}", "b", "c", "d"], "answer": 0} for i in range(14)]
        jobs = {name: qs for name, _, _, qs in qz.video_jobs({"date": "2026-12-22", "sets": {"ca": ca}})}
        self.assertEqual(set(jobs), {"short-ca.mp4"})
        self.assertEqual(len(jobs["short-ca.mp4"]), qz.TOP30_MAX)
        self.assertTrue(jobs["short-ca.mp4"][0]["rapid"])
        few = {name for name, *_ in qz.video_jobs({"date": "2026-12-22", "sets": {"ca": ca[:3]}})}   # today's only
        self.assertEqual(few, set())
        code = lambda w, a: {"q": f"यदि किसी कोड भाषा में X{w} को Y लिखा जाता है, तो {w} को क्या लिखा जाएगा?",
                             "subject": "reasoning", "options": [a, "b", "c", "d"], "answer": 0}
        qs = [code("CAT", "FDW"), dict(code("CAT", "FDW"), q="यदि LAMP को ODPS, तो CAT को क्या लिखा जाएगा?"),
              code("SUN", "VXQ"), code("TREE", "FDW")] + [code(f"W{i}", f"A{i}") for i in range(6)]
        got = qz.rapid_of({"date": "2020-01-01", "sets": {"reasoning": qs}}, "reasoning")
        answers = [q["options"][q["answer"]] for q in got]
        self.assertEqual(len(answers), len(set(answers)))
        self.assertEqual(len(got), 8)

    def test_a_short_gives_up_facts_before_questions(self):
        import quiz_video
        qs = [dict(q) for q in mcq_bank.computed("math", 4, "2026-12-22")]
        qs[0]["lesson"] = ["अ।", "ब।", "स।"]
        steps = []
        while qs:
            steps.append((len(qs), len(quiz_video.lesson_of(qs[0], "short"))))
            qs = quiz_video.shorter(qs)
        self.assertEqual(steps, [(4, 3), (4, 2), (4, 1), (3, 1), (2, 1), (2, 0), (1, 0)])

    def test_a_title_for_one_question_reads_right(self):
        import quiz
        self.assertEqual(quiz.of_questions("साधारण ब्याज", 1), "साधारण ब्याज का ज़रूरी सवाल")
        self.assertEqual(quiz.of_questions("साधारण ब्याज", 3), "साधारण ब्याज के 3 ज़रूरी सवाल")

    def test_same_day_same_questions(self):
        self.assertEqual(mcq_bank.computed("math", 5, "2026-12-19"), mcq_bank.computed("math", 5, "2026-12-19"))
        self.assertNotEqual(mcq_bank.computed("math", 5, "2026-12-19"), mcq_bank.computed("math", 5, "2026-12-20"))


def fake_gemini(wrong_check=False):
    """Writes questions with the right answer at 0; the blind check answers 0 (or 1 for the first, to drop it)."""
    def ask(prompt):
        if prompt.startswith("Teach the whole topic"):
            return json.dumps({"facts": [{"hi": f"तथ्य {k}", "easy": f"आसान भाषा {k}",
                                          "en": "WRONG fact" if k == 2 else f"fact {k}"} for k in range(7)],
                               "hook": {"q": "ये रोचक क्यों है?", "a": "क्योंकि तथ्य 0।"}, "hook_en": "hook question"})
        if prompt.startswith("You are a strict examiner checking a lesson"):
            return json.dumps({"ok": ["WRONG" not in l for l in prompt.splitlines() if l[:1].isdigit()]})
        if prompt.startswith("You are a strict examiner"):
            n = prompt.count(" | A) ") or prompt.count("0) ")
            n = len([l for l in prompt.splitlines() if l[:1].isdigit()])
            return json.dumps({"answers": ([1] if wrong_check else [0]) + [0] * (n - 1)})
        if "Today's verified news" in prompt:
            return json.dumps({"questions": [
                {"story": 1, "q": "RBI ने रेपो दर कितनी रखी?", "options": ["5.25%", "6%", "4%", "5%"], "answer": 0,
                 "answer_en": "5.25 per cent", "evidence": "kept the repo rate unchanged at 5.25 per cent on Friday",
                 "explain": "रेपो दर 5.25% रही। (स्रोत: Reuters)", "category": "अर्थव्यवस्था",
                 "headline": "RBI ने रेपो दर 5.25% पर बरकरार रखी"},
                {"story": 1, "q": "दूसरा सवाल उसी ख़बर से", "options": ["a", "b", "c", "d"], "answer": 0,
                 "answer_en": "a", "evidence": "x", "explain": ""},
                {"story": 1, "q": "गढ़ा हुआ तथ्य?", "options": ["1", "2", "3", "4"], "answer": 0,
                 "answer_en": "Mumbai", "evidence": "the Reserve Bank of India is headquartered in Mumbai", "explain": ""},
            ]})
        topic = prompt.split("Subject: ")[1][:8]
        return json.dumps({"questions": [{"q": f"{topic} सवाल {k}?", "options": [f"सही {k}", f"ग {k}", f"ल {k}", f"त {k}"],
                                          "answer": 0, "explain": "क्योंकि।"} for k in range(8)]})
    return ask


class WrittenTest(unittest.TestCase):
    def test_blind_check_drops_a_disputed_question_and_spreads_answers(self):
        qs = mcq_bank.written("gk", 5, fake_gemini(wrong_check=True))
        self.assertEqual(len(qs), 5)
        self.assertNotIn("सवाल 0?", " ".join(q["q"] for q in qs))   # the first one failed the blind check
        for q in qs:
            self.assertTrue(q["options"][q["answer"]].startswith("सही"))
        self.assertGreater(len({q["answer"] for q in qs}), 1)        # not always option A

    def test_lesson_keeps_only_checked_facts(self):
        topic = next(t for t in mcq_bank.SYLLABUS["gk"] if t[0] == "पर्वत और पठार")
        facts = mcq_bank.lesson(fake_gemini(), topic)
        self.assertEqual(facts, ["तथ्य 0", "तथ्य 1", "तथ्य 3", "तथ्य 4", "तथ्य 5", "तथ्य 6"])   # the wrong one dropped

        def mostly_wrong(prompt):
            if prompt.startswith("Teach the whole topic"):
                return json.dumps({"facts": [{"hi": f"तथ्य {k}", "en": f"fact {k}"} for k in range(6)]})
            return json.dumps({"ok": [True, True, False, False, False, False]})
        self.assertEqual(mcq_bank.lesson(mostly_wrong, topic), [])          # too few good facts: no lesson
        plus = mcq_bank.lesson_plus(fake_gemini(), topic)
        self.assertEqual(plus["easy"], ["आसान भाषा 0", "आसान भाषा 1", "आसान भाषा 3", "आसान भाषा 4", "आसान भाषा 5",
                                        "आसान भाषा 6"])                    # each easy explanation stays with its fact
        self.assertEqual(plus["hook"], {"q": "ये रोचक क्यों है?", "a": "क्योंकि तथ्य 0।"})
        wrong_hook = lambda p: fake_gemini()(p.replace("hook question", "WRONG hook"))
        self.assertIsNone(mcq_bank.lesson_plus(wrong_hook, topic)["hook"])  # a hook the examiner rejects is left out
        self.assertIn("NCERT", mcq_bank.LESSON)
        seen = []
        mcq_bank.written("gk", 3, lambda p: seen.append(p) or fake_gemini()(p), topic=topic, taught=["तथ्य 0"])
        self.assertIn("- तथ्य 0", seen[0])                                  # the questions test what was taught

    def test_every_maths_and_reasoning_topic_has_a_lesson(self):
        for maker in mcq_bank.MATH + mcq_bank.REASONING:
            self.assertIn(maker.__name__, mcq_bank.COMPUTED_TOPICS)
            self.assertGreaterEqual(len(mcq_bank.COMPUTED_LESSONS[maker.__name__]), 3)
        self.assertEqual(mcq_bank.lesson(None, mcq_bank.topic_of_day("math", "2026-12-19")),
                         list(mcq_bank.COMPUTED_LESSONS[mcq_bank.topic_of_day("math", "2026-12-19")[1]]))

    def test_topic_pictures_are_real_photographs(self):
        import quiz
        self.assertEqual(quiz.photo(next(t for t in mcq_bank.SYLLABUS["gk"] if t[0] == "पर्वत और पठार")[2]), "a real photograph of snowy Himalaya peaks above green hills")
        self.assertNotIn("cartoon", quiz.photo("3D render of colourful folk dancers and diyas, cartoon style"))
        self.assertIn("no cartoon", quiz.PHOTO)

    def test_lesson_comes_before_the_questions(self):
        import quiz_video
        qs = mcq_bank.computed("math", 3, "x", "m_train")
        qs[0]["lesson"] = list(mcq_bank.COMPUTED_LESSONS["m_train"])
        lines = quiz_video.lines_for(qs, "short", "गणित", "x")
        self.assertEqual(len(lines), 2 + 3 + 2 * 3)                    # a Short: its 3 main lines, then 3 questions
        self.assertEqual(lines[0]["text"], "चाल, समय और दूरी: 3 सवाल, हर सवाल पर 5 सेकंड!")   # 22 Dec: quick start
        self.assertTrue(lines[1]["text"].startswith("सबसे पहले, ये समझिए:"))
        self.assertIn("5 बटा 18", lines[2]["text"])
        self.assertTrue(lines[3]["text"].startswith("और आख़िरी बात:"))
        self.assertIn("अब इन्हीं पर सवाल", lines[4]["text"])
        self.assertNotIn("विकल्प", " ".join(l["text"] for l in lines))
        for kind in ("short", "long"):
            self.assertEqual(quiz_video.lesson_frame(kind, qs[0], lines[1]["text"], 1, 4).size, quiz_video.SIZE[kind])

    def test_current_affairs_answer_must_be_quoted_from_the_source(self):
        qs = mcq_bank.current(news()["stories"], 5, fake_gemini())
        self.assertEqual([q["q"] for q in qs], ["RBI ने रेपो दर कितनी रखी?"])   # one per story; invented fact dropped
        self.assertEqual(qs[0]["source"]["name"], "Reuters")
        self.assertEqual(qs[0]["category"], "अर्थव्यवस्था")
        self.assertEqual(qs[0]["headline"], "RBI ने रेपो दर 5.25% पर बरकरार रखी")   # it states the right option

    def test_headline_without_the_answer_is_left_out(self):
        def ask(prompt):
            if prompt.startswith("You are a strict examiner"):
                return json.dumps({"answers": [0]})
            return json.dumps({"questions": [
                {"story": 1, "q": "RBI ने रेपो दर कितनी रखी?", "options": ["5.25%", "6%", "4%", "5%"], "answer": 0,
                 "answer_en": "5.25 per cent", "evidence": "kept the repo rate unchanged at 5.25 per cent on Friday",
                 "explain": "", "category": "कुछ और", "headline": "RBI ने बड़ा फ़ैसला लिया"}]})
        qs = mcq_bank.current(news()["stories"], 5, ask)
        self.assertEqual(qs[0]["headline"], "")
        self.assertEqual(qs[0]["category"], "राष्ट्रीय")

    def test_news_style_lines_and_frames(self):
        import quiz_video
        q = {"subject": "ca", "q": "RBI ने रेपो दर कितनी रखी?", "options": ["5%", "5.25%", "6%", "4%"], "answer": 1,
             "explain": "रेपो दर 5.25% रही। (स्रोत: Reuters)", "source": {"name": "Reuters", "url": "u"},
             "category": "अर्थव्यवस्था", "headline": "RBI ने रेपो दर 5.25% पर बरकरार रखी"}
        lines = quiz_video.lines_for([q, dict(q, headline="")], "long", "करंट अफेयर्स", "x")
        self.assertIn("पहली ख़बर, अर्थव्यवस्था से", lines[1]["text"])
        self.assertIn(q["q"], lines[1]["text"])
        self.assertIn("ख़बर ये है", lines[2]["text"])
        self.assertIn("ये जानकारी Reuters से है", lines[2]["text"])
        self.assertNotIn("(स्रोत", lines[4]["text"])
        # 22 Dec: a Short keeps the question and the news line on screen and says only the lead and the answer
        short = quiz_video.lines_for([q, dict(q, headline="")], "short", "करंट अफेयर्स", "x")
        self.assertIn("पहली ख़बर, अर्थव्यवस्था से", short[1]["text"])
        self.assertNotIn(q["q"], short[1]["text"])
        self.assertIn("5.25%", short[2]["text"])
        self.assertNotIn("Reuters", short[2]["text"])
        for kind in ("short", "long"):
            for state in ("ask", "timer", "answer"):
                img = quiz_video.question_frame(kind, q, 1, 3, state, 3, 5, date_text="19 दिसंबर 2026")
                self.assertEqual(img.size, quiz_video.SIZE[kind])


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg")
class EndToEndTest(unittest.TestCase):
    def test_an_approved_day_gets_only_its_missing_subjects(self):
        import quiz
        with TemporaryDirectory() as d:
            quiz.ROOT, quiz.CACHE = os.path.join(d, "quiz"), os.path.join(d, "cache")
            quiz.cmd_daily("2026-12-19", ask=fake_gemini(), news=news())
            day = quiz.load("2026-12-19")
            day["sets"] = {k: day["sets"][k] for k in ("math", "reasoning")}        # the Gemini limit took the rest
            day["state"] = "approved"
            quiz.save(day)
            kept = json.dumps(day["sets"]["math"], ensure_ascii=False)
            again = quiz.cmd_daily("2026-12-19", ask=fake_gemini(), news=news())
            self.assertEqual(set(again["sets"]), set(quiz.ORDER))
            self.assertEqual(again["state"], "approved")
            self.assertEqual(json.dumps(quiz.load("2026-12-19")["sets"]["math"], ensure_ascii=False), kept)   # untouched
            self.assertIsNone(quiz.cmd_daily("2026-12-19", ask=fake_gemini(), news=news()))          # complete: never

    def test_daily_approve_make(self):
        import quiz
        with TemporaryDirectory() as d:
            quiz.ROOT, quiz.CACHE = os.path.join(d, "quiz"), os.path.join(d, "cache")
            made = quiz.cmd_daily("2026-12-19", ask=fake_gemini(), news=news())
            self.assertEqual(made["state"], "pending")
            self.assertEqual(set(made["sets"]), {"ca", "gk", "computer", "science", "math", "reasoning"})
            self.assertIsNone(quiz.cmd_daily("2026-12-19", ask=fake_gemini(), news=news()))     # once a day
            part = quiz.load("2026-12-19")                                    # Gemini failed: only Maths, Reasoning
            part["sets"] = {k: part["sets"][k] for k in ("math", "reasoning")}
            quiz.save(part)
            again = quiz.cmd_daily("2026-12-19", ask=fake_gemini(), news=news())           # the run again: rebuilt
            self.assertEqual(set(again["sets"]), set(quiz.ORDER))
            made = again
            with open(os.path.join(d, "quiz", "2026-12-19", "review.md"), encoding="utf-8") as f:
                text = f.read()
            self.assertIn("✅", text)
            self.assertIn("पहले ये जानकारी", text)                         # the owner checks the lesson too
            self.assertEqual(len(made["topics"]["gk"]["lesson"]), 6)
            self.assertEqual(len(made["topics"]["gk"]["easy"]), 6)
            self.assertEqual(made["topics"]["gk"]["hook"]["q"], "ये रोचक क्यों है?")
            self.assertEqual((len(made["more"]["math"]), len(made["more"]["reasoning"])), (quiz.WEB_EXTRA, quiz.WEB_EXTRA))
            self.assertTrue(made["more"]["gk"])                              # extra GK questions for the website
            video = {q["q"] for qs in made["sets"].values() for q in qs}
            self.assertFalse(video & {q["q"] for qs in made["more"].values() for q in qs})   # never the same
            self.assertIn("सिर्फ़ वेबसाइट के लिए", text)
            self.assertIn("आसान भाषा में", text)
            self.assertIn("Short की शुरुआत", text)
            self.assertEqual(len(made["topics"]["math"]["lesson"]), len(mcq_bank.COMPUTED_LESSONS[
                made["sets"]["math"][0]["topic"] and mcq_bank.topic_of_day("math", "2026-12-19")[1]]))
            for sub, qs in made["sets"].items():
                if sub != "ca":
                    self.assertEqual(len({q["topic"] for q in qs}), 1, sub)   # one topic per video
            with self.assertRaises(SystemExit):
                quiz.cmd_make("2026-12-19")                                   # not approved yet
            bank_file = os.path.join(d, "quiz", "bank.json")
            with open(bank_file, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["days"], [])                    # pending questions never go out
            quiz.cmd_decide("2026-12-19", "approved")
            with open(bank_file, encoding="utf-8") as f:
                bank = json.load(f)
            self.assertEqual((bank["updated"], len(bank["days"])), ("2026-12-19", 1))
            day = bank["days"][0]
            self.assertEqual(len(day["questions"]), sum(len(v) for v in made["sets"].values())
                             + sum(len(v) for v in made["more"].values()))          # the website's extras too
            self.assertEqual(len({x["id"] for x in day["questions"]}), len(day["questions"]))
            ca = [x for x in day["questions"] if x["s"] == "ca"][0]
            self.assertEqual(ca["src"]["name"], "Reuters")
            self.assertTrue(ca["o"][ca["a"]] and ca["h"])
            self.assertEqual(len(day["topics"]["gk"]["lesson"]), 6)
            self.assertTrue(all(x["e"].startswith("ट्रिक") for x in day["questions"] if x["s"] in ("math", "reasoning")))
            q = quiz.load("2026-12-19")
            q["sets"] = {"math": q["sets"]["math"], "reasoning": q["sets"]["reasoning"][:3]}
            quiz.save(q)

            def voices(lines):
                out = []
                for k, line in enumerate(lines):
                    p = os.path.join(d, f"v{k}.wav")
                    secs = 1.0 + len(line["text"]) / 40
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                    f"sine=f=330:d={secs:.2f}", "-ar", "24000", "-ac", "1", p], check=True)
                    out.append((p, secs))
                return out
            import media
            from PIL import Image
            drawn = []

            def make_images(art, lines, log, style=""):             # stands in for the Cloudflare pictures
                for line in lines:
                    path = media.image_file(art, line["image"])
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    Image.effect_noise((640, 640), 60).convert("RGB").save(path, quality=90)
                    drawn.append(line["image"])
            made_topics = {k: v["name"] for k, v in quiz.load("2026-12-19")["topics"].items()}
            made, failed = quiz.cmd_make("2026-12-19", voices=voices, log_=lambda *a: None, make_images=make_images)
            self.assertEqual(len(drawn), 2)                                 # one picture per topic
            self.assertEqual(failed, {})
            with open(os.path.join(d, "quiz", "2026-12-19", "review.md"), encoding="utf-8") as f:
                self.assertIn("## वीडियो की जाँच", f.read())                 # each video's check stays in the review
            self.assertEqual(set(made), {"short-reasoning.mp4", "short-math.mp4", "long-reasoning.mp4", "long-math.mp4"})
            # its topic's class, and the next subject with a lesson as a class of its own (up to 3 a day)
            out = os.path.join(d, "quiz", "2026-12-19", "out")
            check = subprocess.run([sys.executable, os.path.join(HERE, "final_check.py"), out, "--short-max", "179.5"],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            import youtube_upload
            with open(os.path.join(out, "youtube.txt"), encoding="utf-8") as f:
                text = f.read()
            meta = youtube_upload.parse_metadata(text, "short-reasoning.mp4")
            self.assertIn("#Shorts", meta["title"])
            self.assertEqual(meta["thumbnail"], "thumbnail-reasoning.jpg")
            self.assertIn("AI आवाज़", meta["description"])
            self.assertIn("https://smartfile-tools.pages.dev/hi/tools/mock-test/", meta["description"])
            self.assertIn("#ExamAdda", meta["description"])
            self.assertIn("Reasoning Questions 🔥 Part-", meta["title"])               # 22 Dec: a quick quiz
            self.assertTrue(os.path.exists(os.path.join(out, "thumbnail-long-reasoning.jpg")))
            meta = youtube_upload.parse_metadata(text, "long-reasoning.mp4")
            self.assertIn(made_topics["reasoning"], meta["title"])         # one topic, by name
            self.assertNotIn("और टॉपिक", meta["title"])
            self.assertLessEqual(len(meta["title"]), 100)
            self.assertEqual(meta["thumbnail"], "thumbnail-long-reasoning.jpg")
            self.assertEqual(quiz.load("2026-12-19")["state"], "made")
            nxt = quiz.build("2026-12-20", ask=fake_gemini(), news=news())
            for sub in ("gk", "computer", "science", "math", "reasoning"):
                if sub in nxt["topics"]:
                    self.assertNotEqual(nxt["topics"][sub]["name"], made_topics[sub], sub)   # never the same topic

    def test_four_shorts_and_one_long_class_a_day(self):
        """Owner (20 Dec), after the competitor check: a Top 30 Short, one curious Short (subjects in turn), the
        5-news Short, the top news Short; and "ek ek alag topic bnao, ek sath nahi": one long class of ONE topic,
        the curious Short's, its whole lesson then up to 15 of its questions."""
        import quiz
        q = lambda s, k: {"subject": s, "q": f"{s} {k}?", "options": [f"{s}{k}", "b", "c", "d"], "answer": 0,
                          "headline": f"ख़बर {k}" if s == "ca" else ""}
        day = {"date": "2026-12-19", "sets": {s: [q(s, k) for k in range(5)] for s in quiz.ORDER},
               "more": {s: [q(s, k) for k in range(5, 30)] for s in quiz.ORDER},
               "topics": {s: {"name": f"{s} टॉपिक", "lesson": ["तथ्य"] * 6} for s in quiz.CURIOUS}}
        jobs = {name: (kind, sub, qs) for name, kind, sub, qs in quiz.video_jobs(day)}
        # "suru m din m 2 ya 3 topics pr videos": two classes, subjects in turn from the curious Short's, which
        # leaves room for the Top 30 Short (about 5 uploads a day)
        # 22 Dec: every Short a quick quiz (the class's subject, the news, the day's next subject), 5 uploads a day
        self.assertEqual(set(jobs), {"short-reasoning.mp4", "short-ca.mp4", "short-science.mp4",
                                     "long-reasoning.mp4", "long-gk.mp4"})
        two = dict(day, topics={s: day["topics"][s] for s in ("reasoning", "gk")})
        jobs2 = {name: qs for name, _, _, qs in quiz.video_jobs(two)}
        self.assertEqual({n for n in jobs2 if n.startswith("long-")}, {"long-reasoning.mp4", "long-gk.mp4"})
        old = quiz.CLASSES_A_DAY
        try:                                                                         # three classes: two Shorts
            quiz.CLASSES_A_DAY = 3
            self.assertEqual(len([n for n, *_ in quiz.video_jobs(day) if n.startswith("short")]), 2)
        finally:
            quiz.CLASSES_A_DAY = old
        top = jobs["short-science.mp4"]
        self.assertEqual((top[1], len(top[2]), top[2][0]["rapid"]), ("science", quiz.TOP30_MAX, True))
        kind, sub, plan = jobs["long-reasoning.mp4"]
        self.assertEqual((kind, sub, len(plan)), ("long", "reasoning", 15))
        self.assertEqual({x["subject"] for x in plan}, {"reasoning"})                  # never two topics together
        self.assertEqual(len({x["q"] for x in plan}), 15)
        no_lesson = dict(day, topics={"gk": {"lesson": ["तथ्य"]}})
        self.assertEqual(quiz.topic_class(no_lesson)[0], "gk")        # a subject without a lesson is passed over
        self.assertEqual(quiz.turn("2026-12-20", quiz.CURIOUS, quiz.CURIOUS), "gk")      # the next day: the next one
        self.assertNotIn("hook", day["sets"]["ca"][0])                                 # the saved quiz is untouched
        self.assertNotIn("rapid", day["more"]["gk"][0])
        self.assertEqual(len(jobs["short-ca.mp4"][2]), quiz.TOP30_MAX)                 # the news Short: many stories
        text = quiz.youtube_text(day, {n: (sub, qs) for n, (_, sub, qs) in jobs.items()})
        self.assertIn("शीर्षक: gk टॉपिक 🔥 पूरा टॉपिक आसान भाषा में + 15 ज़रूरी सवाल", text)   # one topic per class
        top_text = quiz.youtube_text(day, {"short-science.mp4": ("science", top[2])})
        self.assertIn(f"शीर्षक: Top {quiz.TOP30_MAX} Science Questions 🔥 Part-1", top_text)
        self.assertTrue(all(len(l) <= 100 + 15 for l in text.splitlines() if "शीर्षक:" in l))
        with TemporaryDirectory() as d:                                                # an exam within a week
            old, quiz.ROOT = quiz.ROOT, d
            try:
                with open(os.path.join(d, "exams.json"), "w") as f:
                    json.dump([{"name": "RRB NTPC", "from": "2026-12-23", "to": "2026-12-31"}], f)
                self.assertEqual(quiz.exam_soon("2026-12-19"), "RRB NTPC")
                self.assertEqual(quiz.exam_soon("2026-12-10"), "")
                sub, plan = quiz.topic_class(day)
                self.assertEqual(plan[0]["exam"], "RRB NTPC")
                title = quiz.youtube_text(day, {f"long-{sub}.mp4": (sub, plan)}).splitlines()[1]
                self.assertTrue(title.startswith("शीर्षक: RRB NTPC से पहले Last Minute Revision 🔥"), title)
                for k in range(1, 31):                                              # December's news on 1 Jan
                    d2 = f"2026-12-{k:02d}"
                    os.makedirs(os.path.join(d, d2))
                    with open(os.path.join(d, d2, "quiz.json"), "w") as f:
                        json.dump({"date": d2, "state": "approved" if k != 5 else "pending",
                                   "sets": {"ca": [q("ca", f"{k}-{j}") for j in range(5)]}}, f)
                self.assertEqual(quiz.month_ca("2026-12-31"), [])                   # only on the 1st
                month = quiz.month_ca("2027-01-01")
                self.assertEqual((len(month), month[0]["month"]), (100, "दिसंबर 2026"))
                self.assertEqual(month[0]["q"], "ca 1-0?")                          # oldest first
                self.assertNotIn("ca 5-0?", [x["q"] for x in month])                # a pending day never goes out
                title = quiz.youtube_text({"date": "2027-01-01", "topics": {}}, {"long-ca-month.mp4": ("ca", month)})
                self.assertIn("शीर्षक: दिसंबर 2026 Current Affairs 🔥 TOP 100 सवाल", title)
            finally:
                quiz.ROOT = old
        self.assertEqual(quiz.thumb_name("long-gk.mp4"), "thumbnail-long-gk.jpg")
        self.assertEqual(quiz.thumb_name("short-ca-3.mp4"), "thumbnail-ca-3.jpg")
        self.assertEqual(quiz.thumb_name("short-math.mp4"), "thumbnail-math.jpg")
        import quiz_video
        one = dict(day["sets"]["ca"][0], hook={"q": "ख़बर 0।", "a": ""})
        lines = quiz_video.lines_for([one], "short", mcq_bank.SUBJECTS["ca"][0], "x")
        self.assertTrue(lines[0]["text"].startswith("आज की बड़ी ख़बर"))
        self.assertIn("ख़बर 0", lines[0]["text"])
        self.assertTrue(lines[1]["text"].startswith("तो सवाल ये है"))
        self.assertGreater(len({t[0] for t in mcq_bank.SYLLABUS["gk"]}), 50)          # weeks before a topic repeats

    def test_a_topic_is_never_made_twice(self):
        day = "2026-12-19"
        first = mcq_bank.fresh_topic("gk", day, [])
        self.assertEqual(first, mcq_bank.topic_of_day("gk", day))
        used = [(first[1], first[0], "2026-12-18")]
        self.assertNotEqual(mcq_bank.fresh_topic("gk", day, used)[0], first[0])       # made once: skipped
        everything = [(t[1], t[0], "2026-01-01") for t in mcq_bank.SYLLABUS["gk"]]
        self.assertIsNone(mcq_bank.fresh_topic("gk", day, everything))                  # all done, no Gemini: wait
        new = lambda p: json.dumps({"hi": "भारत के जलप्रपात", "en": "Waterfalls of India",
                                    "picture": "3D render of a tall waterfall in a green valley"})
        self.assertEqual(mcq_bank.fresh_topic("gk", day, everything, new)[0], "भारत के जलप्रपात")   # Gemini's new one
        again = lambda p: json.dumps({"hi": mcq_bank.SYLLABUS["gk"][0][0], "en": "x", "picture": ""})
        self.assertIsNone(mcq_bank.fresh_topic("gk", day, everything, again))           # an old one is refused
        makers = [m.__name__ for m in mcq_bank.MATH]
        done = [(m, mcq_bank.COMPUTED_TOPICS[m][0], f"2026-{i + 1:02d}-01") for i, m in enumerate(makers[:12])]
        done += [(m, mcq_bank.COMPUTED_TOPICS[m][0], f"2027-01-{i + 1:02d}") for i, m in enumerate(makers[12:])]
        self.assertEqual(mcq_bank.fresh_topic("math", day, done)[1], makers[0])          # all done: the oldest again

    def test_links_up_front(self):
        """Owner: the mock test (and the channel) easy to find: first line of every description, first in the
        pinned comment, said and shown at the end, and on top of every frame of a long video."""
        import quiz
        import quiz_video
        q = {"q": "भारत की सबसे ऊँची चोटी?", "options": ["a", "b", "c", "d"], "answer": 1, "subject": "gk", "explain": "x"}
        text = quiz.youtube_text({"date": "2026-12-20", "topics": {}}, {"long-gk.mp4": ("gk", [q])})
        lines = text.splitlines()
        self.assertEqual(lines[3], f"📝 मुफ़्त मॉक टेस्ट: {quiz.MOCK_TEST_URL}")
        self.assertIn(f"पिन करने वाला कमेंट: 📝 पूरा मॉक टेस्ट: {quiz.MOCK_TEST_URL}", text)
        self.assertIn("डिस्क्रिप्शन में सबसे ऊपर", quiz_video.lines_for([q], "long", "GK")[-1]["text"])
        old, quiz.CHANNEL_URL = quiz.CHANNEL_URL, "https://www.youtube.com/@ExamAdda"
        try:
            lines = quiz.youtube_text({"date": "2026-12-20", "topics": {}}, {"long-gk.mp4": ("gk", [q])}).splitlines()
        finally:
            quiz.CHANNEL_URL = old
        self.assertEqual(lines[4], "🔔 रोज़ नई वीडियो: https://www.youtube.com/@ExamAdda?sub_confirmation=1")

    def test_sunday_marathon_of_the_week(self):
        import quiz
        with TemporaryDirectory() as d:
            quiz.ROOT = os.path.join(d, "quiz")
            for k, day in enumerate(("2026-12-15", "2026-12-17", "2026-12-19", "2026-12-20", "2026-12-12")):
                q = lambda s, i: {"subject": s, "q": f"{day} {s} {i}?", "options": ["a", "b", "c", "d"], "answer": 0,
                                  "topic": f"{s} टॉपिक {day}"}
                state = "pending" if day == "2026-12-17" else "made"            # not approved: left out
                saved = {"date": day, "state": state, "sets": {s: [q(s, i) for i in range(5)] for s in quiz.ORDER},
                         "topics": {s: {"name": f"{s} टॉपिक {day}", "lesson": [f"बात {i}" for i in range(12)],
                                        "easy": [f"आसान {i}" for i in range(12)]} for s in quiz.ORDER if s != "ca"}}
                os.makedirs(os.path.join(quiz.ROOT, day))
                with open(os.path.join(quiz.ROOT, day, "quiz.json"), "w", encoding="utf-8") as f:
                    json.dump(saved, f, ensure_ascii=False)
            self.assertEqual(quiz.marathon("2026-12-19"), [])                    # Saturday: no marathon
            week = quiz.marathon("2026-12-20")                                   # Sunday: 15, 19 and 20 Dec
            self.assertEqual(week[0]["marathon"], 15)                            # 5 subjects × 3 days, no news
            self.assertEqual(len(week), 30)                                      # 2 questions per topic
            self.assertEqual([q["subject"] for q in week[:6]], ["gk"] * 6)       # subject by subject
            self.assertEqual(len(week[0]["lesson"]), quiz.MARATHON_FACTS)
            self.assertNotIn("2026-12-12", " ".join(q["q"] for q in week))       # older than a week
            jobs = {n: qs for n, _, _, qs in quiz.video_jobs({"date": "2026-12-20", "sets": {}})}
            self.assertIn("long-marathon.mp4", jobs)
            import quiz_video
            lines = quiz_video.lines_for(week, "long", mcq_bank.SUBJECTS["mix"][0], "x")
            self.assertIn("मैराथन रिवीजन", lines[0]["text"])
            text = quiz.youtube_text({"date": "2026-12-20", "topics": {}}, {"long-marathon.mp4": ("mix", week)})
            self.assertIn("शीर्षक: इस हफ़्ते के 15 टॉपिक एक वीडियो में 🔥 मैराथन रिवीजन", text)
        states = [t for t in mcq_bank.SYLLABUS["gk"] if ": इतिहास" in t[0]]
        self.assertEqual(len(states), len(mcq_bank.STATE_GK))                    # every state and union territory, none dropped
        self.assertEqual(len(mcq_bank.STATE_GK), 31)
        self.assertEqual(len(set(t[0] for t in mcq_bank.SYLLABUS["gk"])), 60 + 3 * 31)
        self.assertTrue(mcq_bank.SYLLABUS["gk"][1][0].endswith(": इतिहास"))

    def test_topic_photo_preview(self):
        import quiz
        import media
        from PIL import Image
        asked = []

        def make_images(art, lines, log, style=""):
            for line in lines:
                path = media.image_file(art, line["image"])
                os.makedirs(os.path.dirname(path), exist_ok=True)
                Image.effect_noise((640, 640), 60).convert("RGB").save(path, quality=90)
                asked.append(line["image"])
        with TemporaryDirectory() as d:
            quiz.ROOT = os.path.join(d, "quiz")
            made = quiz.cmd_preview("2026-12-19", os.path.join(d, "out"), make_images, lambda *a: None, "पर्वत और पठार")
            self.assertEqual(len(made), 6)
            self.assertIn("सामान्य ज्ञान: पर्वत और पठार", made)
            self.assertIn("a real photograph of snowy Himalaya peaks above green hills", asked)
            for name in ("photo-gk-5.jpg", "title-gk-5.jpg", "photo-card-gk-5.jpg", "lesson-math.jpg", "topics.txt"):
                self.assertTrue(os.path.exists(os.path.join(d, "out", name)), name)

    def test_checks_before_a_video_goes_out(self):
        """A cut-short voice line is caught; a missing photo and a sign no font draws are reported; the minus
        sign is drawn; every computed Maths answer is right in every question form."""
        import random, re
        import quiz_video as qv
        import mcq_bank
        from render import runs
        with TemporaryDirectory() as d:
            lines = [{"text": "भारत का सबसे बड़ा पठार कौन सा है? सोचिए और जवाब दीजिए।"}, {"text": "जवाब: दक्कन।"}]
            paths = []
            for k, secs in enumerate((0.15, 1.6)):                          # the first line is cut to 0.15 s
                p = os.path.join(d, f"v{k}.wav")
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=d={secs}", "-ar", "24000",
                                "-ac", "1", p], check=True)
                paths.append((p, secs))
            self.assertEqual([k for k, *_ in qv.voice_problems(lines, paths)], [0])
        self.assertIn("−", "".join(r for _, r in runs("लाभ = विक्रय मूल्य − क्रय मूल्य")))
        self.assertEqual(qv.dropped_signs("a − b √9 ✔ 🔥"), [])
        got = qv.screen_problems([{"q": "क्या ⌘ है?", "options": ["1", "2", "3", "4"], "answer": 0}])
        self.assertEqual(len(got), 2)
        self.assertIn("⌘", got[1])
        for f in mcq_bank.MATH:                                             # several forms per topic, all correct
            forms = set()
            for i in range(300):
                try:
                    q = f(random.Random(i))
                except ValueError:
                    continue
                forms.add(re.sub(r"[\d,.%]+", "#", q["q"]))
                a = q["options"][q["answer"]]
                self.assertEqual(len(set(q["options"])), 4)
                self.assertNotIn("-", a)                                    # never a negative answer
            self.assertGreaterEqual(len(forms), 2, f.__name__)

    def test_cinematic_frames(self):
        """The picture behind moves (Ken Burns) while cards and text stay; the timer drains between seconds;
        a swipe pushes the last shot out; the whoosh and the answer hit are real sounds."""
        import numpy as np
        import quiz_video as qv
        from PIL import Image
        with TemporaryDirectory() as d:
            pic = os.path.join(d, "p.jpg")
            Image.effect_noise((800, 800), 80).convert("RGB").save(pic)
            q = {"subject": "gk", "topic": "पर्वत", "picture": pic, "lesson": ["हिमालय सबसे ऊँचा है।"],
                 "q": "सबसे ऊँचा पर्वत?", "options": ["एवरेस्ट", "K2", "कंचनजंगा", "नंदा देवी"], "answer": 0}
            img = qv.lesson_frame("long", q, "हिमालय सबसे ऊँचा है।", 1, 1)
            bg = qv._BG.pop("last")
            a, b = os.path.join(d, "a.png"), os.path.join(d, "b.png")
            img.save(a)
            bg.save(b)
            shot = (a, 3.0, "in", None, None, b)
            n = 3 * qv.FPS
            first, end = (np.asarray(qv.frame_at(shot, 0, f, n), int) for f in (0, n - 1))
            drawn = np.asarray(img, int)
            card = np.abs(drawn - np.asarray(bg, int)).max(axis=2) > 0
            self.assertTrue(card.any() and (first == drawn).all())             # starts as drawn
            self.assertGreater(np.abs(first - end)[~card].mean(), 3)            # the picture behind moves
            self.assertEqual(np.abs(first - end)[card].max(), 0)                # the cards and text do not

            t = qv.question_frame("long", q, 1, 1, "timer", 5, 5)
            t.save(a)
            tick = (a, 1.0, None, None, ("long", 5, 5), None)
            ring = [np.asarray(qv.frame_at(tick, 1, f, qv.FPS), int) for f in (0, qv.FPS // 2)]
            moved = np.abs(ring[0] - ring[1]).max(axis=2) > 0
            self.assertTrue((ring[0] == np.asarray(t, int)).all())
            ys, xs = np.nonzero(moved)
            self.assertTrue(moved.any() and xs.min() > 1920 - 400 and ys.max() < 600)   # only the ring changed

            red = Image.new("RGB", t.size, (255, 0, 0))
            swipe = (a, 1.0, None, "swipe", None, None)
            mid = np.asarray(qv.frame_at(swipe, 2, int(qv.TRANS * qv.FPS / 2), qv.FPS, last=red), int)
            self.assertTrue((mid[:, 5] == (255, 0, 0)).all())                    # the old shot on the left ...
            self.assertFalse((mid[:, -5] == (255, 0, 0)).all())                  # ... the new one coming in
            self.assertTrue(qv.still(swipe, qv.FPS - 1) and not qv.still(swipe, 0))
        self.assertGreater(np.abs(qv.whoosh()).max(), .1)
        self.assertGreater(np.abs(qv.impact()).max(), .2)
        s = np.zeros(qv.R, np.float32)
        self.assertEqual(len(qv.over(s, qv.whoosh())), qv.R)                     # a sound laid over keeps the length

    def test_quick_quiz_series_part(self):
        import quiz
        self.assertEqual([quiz.series_part(d) for d in ("2026-12-20", "2026-12-21", "2026-12-30")], [1, 1, 10])

    def test_quick_quiz_short_fits_in_a_minute(self):
        import quiz_video
        qs = [{"subject": "science", "q": f"प्रश्न {k}: मानव शरीर की सबसे बड़ी ग्रंथि कौन सी है?",
               "options": ["यकृत", "अग्न्याशय", "थायरॉइड", "पीयूष"], "answer": 0} for k in range(8)]
        qs[0]["rapid"] = True
        lines = quiz_video.lines_for(qs, "short", "विज्ञान", "x")
        self.assertEqual(len(lines), 10)                         # intro, an answer each, outro
        self.assertEqual(lines[1]["text"], "जवाब: यकृत।")
        with TemporaryDirectory() as d:
            def voices(ls):
                out = []
                for k, line in enumerate(ls):
                    p = os.path.join(d, f"v{k}.wav")
                    secs = 0.6 + len(line["text"]) / 14            # about Swara's pace
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                    f"sine=f=330:d={secs:.2f}", "-ar", "24000", "-ac", "1", p], check=True)
                    out.append((p, secs))
                return out
            out = os.path.join(d, "short-top30.mp4")
            secs = quiz_video.make("short", qs, out, d, "21 दिसंबर", voices=voices, log=lambda *a: None)
            self.assertLessEqual(secs, quiz_video.TOPIC_SHORT_MAX + 0.5)          # under a minute, like the winners
            self.assertGreaterEqual(len(qs), 6)                   # most questions kept (the list is the shown one)
            check = subprocess.run([sys.executable, os.path.join(HERE, "final_check.py"), d, "--short-max", "179.5"],
                                   capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_news_short_has_five_stories(self):
        import quiz
        q = {"sets": {"ca": [{"q": str(k)} for k in range(5)], "math": [{"q": str(k)} for k in range(5)],
                      "gk": [{"q": "1"}, {"q": "2"}]}}
        got = quiz.shorts(q)
        self.assertEqual((len(got["ca"]), len(got["math"])), (5, 3))
        self.assertNotIn("gk", got)                       # too few checked questions: no Short
        q["sets"]["ca"] = q["sets"]["ca"][:4]
        self.assertEqual(len(quiz.shorts(q)["ca"]), 4)     # a day with 4 verified stories still gets its Short

    def test_spoken_math(self):
        import quiz_video
        self.assertEqual(quiz_video.say("12 × 5 + 3 = ?"), "12 गुणा 5 जोड़ 3 बराबर कितना?")
        self.assertIn("और आगे क्या", quiz_video.say("2, 4, 6, ?"))
        self.assertEqual(quiz_video.say("A और B में 5:7 के अनुपात में"), "A और B में 5 और 7 के अनुपात में")
        self.assertEqual(quiz_video.say("1488 × 5/12 = 620"), "1488 गुणा 5 बटा 12 बराबर 620")

    def test_long_video_introduces_each_topic_then_teaches_quicker(self):
        """Owner (20 Dec): long videos 5 seconds a question; describe the topic well and a little faster."""
        import quiz_video
        self.assertEqual(quiz_video.TIMER["long"], 5)
        self.assertEqual((quiz_video.think_time("long", "math"), quiz_video.think_time("long", "reasoning"),
                          quiz_video.think_time("long", "gk"), quiz_video.think_time("short", "math")), (10, 10, 5, 5))
        topic = next(t for t in mcq_bank.SYLLABUS["gk"] if t[0] == "पर्वत और पठार")

        def with_intro(intro_en):
            def ask(p):
                if p.startswith("Teach the whole topic"):
                    raw = json.loads(fake_gemini()(p))
                    return json.dumps(dict(raw, intro="पर्वत धरती के ऊँचे हिस्से हैं। परीक्षा में इनके प्रकार पूछे जाते हैं।",
                                           intro_en=intro_en))
                return fake_gemini()(p)
            return ask
        self.assertIn("ऊँचे हिस्से", mcq_bank.lesson_plus(with_intro("Mountains are high land."), topic)["intro"])
        self.assertEqual(mcq_bank.lesson_plus(with_intro("WRONG intro"), topic)["intro"], "")   # examiner said no
        self.assertEqual(mcq_bank.lesson_plus(fake_gemini(), topic)["intro"], "")
        self.assertIn('"intro"', mcq_bank.LESSON)
        q = dict(mcq_bank.computed("math", 1, "x")[0], subject="gk", topic="पर्वत और पठार", lesson=["तथ्य 0", "तथ्य 1"],
                 easy=["", ""], intro="पर्वत धरती के ऊँचे हिस्से हैं")
        lines = quiz_video.lines_for([q], "long", "GK", "x")
        first = next(l for l in lines if "पर्वत और पठार की" in l["text"])
        self.assertIn("पर्वत धरती के ऊँचे हिस्से हैं। पहले ज़रूरी बातें", first["text"])
        self.assertEqual(first["mood"], "teach")
        short = quiz_video.lines_for([q], "short", "GK", "x")
        self.assertFalse(any(l.get("mood") == "teach" for l in short))       # a Short keeps its pace
        import media
        self.assertGreater(media.PACE["teach"], media.PACE["normal"])

    def test_script_is_varied_and_complete(self):
        import quiz_video
        qs = mcq_bank.computed("math", 12, "x")
        lines = quiz_video.lines_for(qs, "long", "गणित", "2026-12-19")
        self.assertEqual(len(lines), 2 + 2 * len(qs))
        self.assertTrue(lines[-2]["text"] and "आख़िरी सवाल" in lines[-3]["text"])
        answers = [l["text"].split("।")[0] for l in lines[2:-1:2]]
        self.assertTrue(all(a != b for a, b in zip(answers, answers[1:])) or len(set(answers)) > 3)
        self.assertTrue(any("आधे सवाल" in l["text"] for l in lines))

    def test_music_is_soft(self):
        import quiz_video
        import numpy as np
        b = quiz_video.bed(quiz_video.R * 10, "x")
        self.assertEqual(len(b), quiz_video.R * 10)
        self.assertLess(float(np.abs(b).max()), 0.2)
        self.assertGreater(float(np.abs(b).mean()), 0.002)


if __name__ == "__main__":
    unittest.main()


def test_only_the_owners_sarvam_voice_never_swara(monkeypatch):
    """22 Dec: with Sarvam out of credit the videos went out in the Swara voice. Now they are not made."""
    import media
    import pytest
    import quiz_video
    calls = []
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    monkeypatch.delenv("QUIZ_VOICE", raising=False)
    monkeypatch.setattr(media, "make_voices", lambda d, ls, speaker, log: calls.append(("sarvam", speaker)) or ["s"])
    monkeypatch.setattr(media, "madhur_voices", lambda d, ls, **k: calls.append(("swara", k.get("voice"))) or ["m"])
    assert quiz_video.quiz_voices("/tmp", [{"text": "a"}]) == ["s"]

    def broke(*a, **k):
        raise RuntimeError("SARVAM_UNAVAILABLE: HTTP 402")
    monkeypatch.setattr(media, "make_voices", broke)
    with pytest.raises(RuntimeError, match="क्रेडिट"):
        quiz_video.quiz_voices("/tmp", [{"text": "a"}])
    monkeypatch.delenv("SARVAM_API_KEY")
    with pytest.raises(RuntimeError, match="SARVAM_API_KEY"):
        quiz_video.quiz_voices("/tmp", [{"text": "a"}])
    assert calls == [("sarvam", "simran")]


def test_the_second_sarvam_key_when_the_first_has_no_credit(monkeypatch):
    import media
    import os
    import quiz_video
    used = []
    monkeypatch.setenv("SARVAM_API_KEY", "one")
    monkeypatch.setenv("SARVAM_API_KEY_2", "two")

    def voices(d, ls, speaker, log):
        used.append(os.environ["SARVAM_API_KEY"])
        if os.environ["SARVAM_API_KEY"] == "one":
            raise RuntimeError("SARVAM_UNAVAILABLE: HTTP 402")
        return ["s"]
    monkeypatch.setattr(media, "make_voices", voices)
    assert quiz_video.quiz_voices("/tmp", [{"text": "a"}], log=lambda *a: None) == ["s"]
    assert used == ["one", "two"] and os.environ["SARVAM_API_KEY"] == "one"
    monkeypatch.delenv("SARVAM_API_KEY")
    assert quiz_video.quiz_voices("/tmp", [{"text": "a"}], log=lambda *a: None) == ["s"]
    assert "SARVAM_API_KEY" not in os.environ


def test_quiz_uses_the_second_gemini_key_when_the_first_has_no_quota(monkeypatch):
    import quiz
    import writer
    monkeypatch.setenv("GEMINI_API_KEY", "one")
    monkeypatch.setenv("GEMINI_API_KEY_2", "two")
    monkeypatch.delenv("GEMINI_API_KEY_3", raising=False)
    used = []

    def plain(prompt, key, **k):
        used.append(key)
        if key == "one":
            raise RuntimeError("Gemini quota/key error: 429")
        return "ok", "m"
    monkeypatch.setattr(writer, "gemini_plain", plain)
    assert quiz.gemini()("p") == "ok" and used == ["one", "two"]

    def broken(prompt, key, **k):
        raise ValueError("bad JSON")
    monkeypatch.setattr(writer, "gemini_plain", broken)
    import pytest
    with pytest.raises(ValueError):
        quiz.gemini()("p")


def test_no_broken_script_no_giveaway_no_same_answer_twice():
    """23 Dec: "रंध્ર" (Gujarati letters) on screen, "स्पेसएक्स ... किस कंपनी ने?" → SpaceX, and the magnesium question
    twice in the Science Short."""
    import quiz
    assert mcq_bank._shape({"q": "क?", "options": ["रंध્ર", "a", "b", "c"], "answer": 1}, "science") is None
    assert mcq_bank._shape({"q": "SpaceX के रॉकेट को किस कंपनी ने बनाया?", "options": ["SpaceX", "NASA", "ISRO", "ESA"],
                            "answer": 0}, "ca") is None
    assert mcq_bank._shape({"q": "भोजन का संवहन किससे होता है?", "options": ["रंध्र", "केंबियम", "फ्लोएम", "जाइलम"],
                            "answer": 2}, "science")
    mg = lambda q, a: {"q": q, "subject": "science", "options": [a, "लोहा", "तांबा", "जस्ता"], "answer": 0}
    qs = [mg("क्लोरोफिल में कौन सी धातु?", "मैग्नीशियम"), mg("क्लोरोफिल के केंद्र में कौन सी धातु?", "मैग्नीशियम (Magnesium)")]
    qs += [mg(f"सवाल {i}?", f"उत्तर {i}") for i in range(6)]
    got = quiz.rapid_of({"date": "2020-01-01", "sets": {"science": qs}}, "science")
    assert len(got) == 7


def test_years_are_said_in_hindi_and_dots_are_a_pause():
    import quiz_video as v
    assert v.say("सही जवाब है... B, कर्नाटक।") == "सही जवाब है, B, कर्नाटक।"
    assert v.say("स्थापना 1336 ईस्वी में") == "स्थापना तेरह सौ छत्तीस ईस्वी में"
    assert v.say("2026 में बजट") == "दो हज़ार छब्बीस में बजट"
    assert v.say("सोचिए...") == "सोचिए"
    assert v.say("10,000 रुपये और 4096") == "10,000 रुपये और 4096"
    assert v.say("1000 ईस्वी, सन् 1857") == "एक हज़ार ईस्वी, सन् अठारह सौ सत्तावन"
    assert v.say("1488 × 5/12 = 620") == "1488 गुणा 5 बटा 12 बराबर 620"


def test_the_class_ends_on_a_homework_question_it_does_not_solve():
    import json
    import quiz as qz
    import quiz_video as qv
    day = json.load(open(os.path.join(os.path.dirname(__file__), "quiz", "2026-12-24", "quiz.json"), encoding="utf-8"))
    for sub, qs in qz.topic_classes(day):
        hw = qs[-1]["homework"]
        assert hw["q"] not in {q["q"] for q in qs} and not qz.repeats(hw, qs)
        lines = qv.lines_for(qs, "long", sub, "s")
        assert "होमवर्क" in lines[-2]["text"] and hw["q"] in lines[-2]["text"]
        assert hw["options"][hw["answer"]] not in lines[-2]["text"]       # the answer is left to the comments
        assert "होमवर्क" not in " ".join(x["text"] for x in qv.lines_for(qs, "short", sub, "s"))


def test_the_same_question_in_other_words_is_asked_once():
    import quiz as qz
    word = {"q": "माइक्रोसॉफ्ट वर्ड डॉक्यूमेंट के लिए सामान्यतः किस एक्सटेंशन का उपयोग किया जाता है?",
            "options": [".pptx", ".xlsx", ".docx", ".txt"], "answer": 2}
    again = {"q": "माइक्रोसॉफ्ट वर्ड डॉक्यूमेंट के लिए निम्नलिखित में से किस एक्सटेंशन का उपयोग किया जाता है?",
             "options": [".xls या .xlsx", ".doc या .docx", ".ppt", ".txt"], "answer": 1}
    k1 = {"q": "तुलुव वंश के किस शासक का काल स्वर्णकाल कहा जाता है?", "options": ["a", "b", "कृष्णदेव राय", "d"], "answer": 2}
    k2 = {"q": "'अमुक्तमाल्यद' ग्रंथ किसने लिखा?", "options": ["कृष्णदेव राय", "x", "y", "z"], "answer": 0}
    assert qz.repeats(again, [word]) and not qz.repeats(k2, [k1])


def test_24_dec_review_finds_are_kept_out():
    """24 Dec review: a Thai letter (empty box), a class of one question."""
    import quiz as qz
    assert mcq_bank.FOREIGN_SCRIPT.search("मानसू\u0e19 से")
    assert not mcq_bank.FOREIGN_SCRIPT.search("₹ 500 × 3 ÷ 2 − 1 = √9, πr², 45°, H₂O, टिम बर्नर्स-ली")
    good = [{"q": f"सवाल {i}?", "options": [f"a{i}", f"b{i}", f"c{i}", f"d{i}"], "answer": 0, "explain": "ठीक"}
            for i in range(8)]
    bad = {"q": "वर्षा कहाँ?", "options": ["w", "x", "y", "z"], "answer": 0, "explain": "मानसू\u0e19 से"}
    quiz = {"date": "2099-01-01", "sets": {"gk": [bad] + good}, "more": {}}
    from unittest import mock
    with mock.patch.object(qz, "saved_days", lambda before=None: []):
        got = qz.rapid_of(quiz, "gk")
    assert got and all("\u0e19" not in q["explain"] for q in got)
    one = {"date": "2099-01-01", "sets": {"reasoning": good[:1], "gk": good[:8]}, "more": {},
           "topics": {"reasoning": {"lesson": ["x"]}, "gk": {"lesson": ["y"]}}}
    assert [s_ for s_, _ in qz.topic_classes(one)] == ["gk"]


def test_the_class_solves_its_first_question_together_and_asks_for_shares():
    """23 Dec, side by side with a teacher's class and a winning Short."""
    import quiz_video
    qs = [dict(q) for q in mcq_bank.computed("math", 12, "2026-12-24", maker="m_average")]
    qs[0]["lesson"] = ["औसत बराबर योग भाग गिनती।"]
    lines = [l["text"] for l in quiz_video.lines_for(qs, "long", "गणित", "x")]
    first = next(i for i, t in enumerate(lines) if "पहला सवाल हम साथ में हल करते हैं" in t)
    assert lines[first + 1].count("स्टेप बाय स्टेप") == 1 and lines[first + 1].endswith("सवालों में लगाइए।")
    assert sum("स्टेप बाय स्टेप" in t for t in lines) == 1                 # only the first one
    assert any("शेयर" in t or "भेजिए" in t for t in lines)                  # the half-way push
    assert "भेजिए" in quiz_video.RAPID_OUTRO and "भेजिए" in quiz_video.SHORT_OUTRO


def test_a_long_title_is_cut_at_a_word():
    import quiz
    t = quiz.fit_title("रक्षा राज्य मंत्री ने रांची में पूर्व सैनिकों के लिए रोजगार मेले का शुभारंभ किया: इस पर सवाल, जवाब दो!",
                       "20 दिसंबर 2026", limit=91)
    assert len(t) <= 91 and t.endswith("शुभारंभ किया")
