"""MCQ videos: Shorts (1080×1920) and the long video (1920×1080), with the Swara voice, a countdown and a thumbnail.

Every question: the question and four options on screen while Swara reads the question → a countdown with a tick
every second ("कमेंट में अपना जवाब लिखें") → the right option turns green, Swara says it and why. The pictures are
drawn here (no AI pictures needed), so a video never waits for a picture quota.
"""
import math
import os, shutil
import re
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw

import media
import mcq_bank
from render import F, tdraw, tw, wrap   # Hindi fonts with proper shaping (Raqm)

R = 24000
SIZE = {"short": (1080, 1920), "long": (1920, 1080)}
TIMER = {"short": 5, "long": 5}          # seconds to think (owner, 20 Dec: long videos too, "hr question k liye 5 count")
SUM_TIMER = 10                           # ... "math aur reasoning m count 10 he rakhna": a sum needs working out


def think_time(kind, subject):
    """Seconds to think on one question: 10 for Maths and Reasoning in the long video, else TIMER[kind]."""
    return SUM_TIMER if kind == "long" and subject in ("math", "reasoning") else TIMER[kind]
NAVY = ((22, 38, 92), (44, 70, 150))     # bright enough for the black-screen check
WHITE, INK, MUTED = (255, 255, 255), (25, 30, 45), (120, 128, 150)
GREEN, GOLD = (34, 170, 90), (255, 206, 60)


def brand():
    return os.environ.get("QUIZ_BRAND", "").strip() or "आज का क्विज़"


# ---------------- what Swara says ----------------
SAY = ((r"(\d+)\s*:\s*(\d+) के अनुपात", r"\1 और \2 के अनुपात"), (r"(?<=\d)\s*/\s*(?=\d)", " बटा "),
       (r"\s*=\s*\?", " बराबर कितना?"), (r"\s*=\s*", " बराबर "), (r"×", " गुणा "), (r"÷", " भाग "), (r"−", " घटा "), (r"(?<=\d)\s*\+\s*(?=\d)", " जोड़ "),
       (r"√", " वर्गमूल "), (r"²", " का वर्ग"), (r"किमी/घंटा", "किलोमीटर प्रति घंटा"), (r"किमी", "किलोमीटर"),
       (r"(?<=,)\s*\?", " और आगे क्या"), (r"(?<=\d)\s*:\s*(?=\d)", " अनुपात "), (r"\s+", " "))


ONES = ("", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ", "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह",
        "सोलह", "सत्रह", "अठारह", "उन्नीस", "बीस", "इक्कीस", "बाईस", "तेईस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताईस",
        "अट्ठाईस", "उनतीस", "तीस", "इकतीस", "बत्तीस", "तैंतीस", "चौंतीस", "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस",
        "उनतालीस", "चालीस", "इकतालीस", "बयालीस", "तैंतालीस", "चवालीस", "पैंतालीस", "छियालीस", "सैंतालीस", "अड़तालीस",
        "उनचास", "पचास", "इक्यावन", "बावन", "तिरेपन", "चौवन", "पचपन", "छप्पन", "सत्तावन", "अट्ठावन", "उनसठ", "साठ",
        "इकसठ", "बासठ", "तिरेसठ", "चौंसठ", "पैंसठ", "छियासठ", "सड़सठ", "अड़सठ", "उनहत्तर", "सत्तर", "इकहत्तर", "बहत्तर",
        "तिहत्तर", "चौहत्तर", "पचहत्तर", "छिहत्तर", "सतहत्तर", "अठहत्तर", "उन्यासी", "अस्सी", "इक्यासी", "बयासी",
        "तिरासी", "चौरासी", "पचासी", "छियासी", "सत्तासी", "अट्ठासी", "नवासी", "नब्बे", "इक्यानवे", "बानवे", "तिरानवे",
        "चौरानवे", "पंचानवे", "छियानवे", "सत्तानवे", "अट्ठानवे", "निन्यानवे")


def year_words(m):
    """24 Dec, Gemini heard "1336" read digit by digit ("एक तीन तीन छह"); a year is said the Hindi way."""
    n = int(m.group(0))
    if n // 1000 in (1, 2) and n % 1000 < 100:
        return (("एक" if n < 2000 else "दो") + " हज़ार " + ONES[n % 1000]).strip()
    return f"{ONES[n // 100]} सौ {ONES[n % 100]}".strip()


def say(text):
    # 24 Dec: Sarvam read "B... कर्नाटक" as "बी डॉट डॉट डॉट"; a pause is a comma
    text = re.sub(r"\s*(?:\.{2,}|…)\s*", ", ", text)
    text = re.sub(r"(?:(?<=सन् )|(?<=सन )|(?<=वर्ष ))(?:1[0-9]\d\d|20\d\d)(?![\d,.])|(?<![\d,.])(?:1[0-9]\d\d|20\d\d)"
                  r"(?=\s*(?:ईस्वी|ई\.|ईसा|वर्ष|साल|में|तक)(?!\w))", year_words, text)
    for a, b in SAY:
        text = re.sub(a, b, text)
    return re.sub(r",\s*(?=[।?!,]|$)", "", text.strip()).strip()


ORDINAL = ("पहला", "दूसरा", "तीसरा", "चौथा", "पाँचवाँ")
FACT_ORDINAL = ("पहली", "दूसरी", "तीसरी", "चौथी", "पाँचवीं", "छठी", "सातवीं", "आठवीं", "नौवीं", "दसवीं", "ग्यारहवीं",
                "बारहवीं")
LESSON_MAX = {"short": 3, "long": 12}    # the long video teaches the whole topic; a Short gives its 3 main lines
# (YouTube API check of the month's most-watched Hindi exam Shorts, 20 Dec: the typical one is under a minute)


def lesson_of(q, kind):
    return list(q.get("lesson") or [])[:LESSON_MAX[kind]] if q.get("subject") != "ca" else []


def hook_of(q, kind):
    """A Short opens with a curious question about its topic (checked with the lesson); its answer comes after
    the lesson. None for the long video, current affairs, or a topic without one."""
    h = q.get("hook") or {}
    return h if kind == "short" and h.get("q") else None


def intro_of(q):
    """The topic in two checked sentences (what it is, why exams ask it), said before its facts; "" if none."""
    t = str(q.get("intro") or "").strip()
    return (t if t.endswith(("।", ".", "?", "!")) else t + "।") + " " if t else ""


def lesson_steps(q, kind):
    """The lesson cards of a topic, in order: (spoken words, card text, easy words or "", label or ""). The long
    video explains each fact the easy way, like a teacher; a Short then answers its opening question."""
    facts, easy = lesson_of(q, kind), list(q.get("easy") or [])
    steps = []
    for j, fact in enumerate(facts):
        head = "और आख़िरी बात" if j == len(facts) - 1 and j else FACT_LEAD[j % len(FACT_LEAD)]
        simple = easy[j] if kind == "long" and j < len(easy) else ""
        spoken = f"{head}: {fact}" + (f" आसान भाषा में समझिए: {simple}" if simple else "")
        steps.append((spoken, fact, simple, ""))
    h = hook_of(q, kind)
    if facts and h and h.get("a"):
        steps.append((f"तो शुरुआत के सवाल का जवाब: {h['a']}", h["a"], "", "जवाब"))
    return steps
# Owner (20 Dec): "jab bole to AI script k according na ho" — the words are said the way a teacher talks to
# her students: short sentences, "आप" and "हम", everyday Hindi, no "विकल्प"/"बात 1, बात 2" reading-out.
INTRO = {
    # A Short starts on the challenge, no greeting: the month's most-watched Hindi exam Shorts open straight on the
    # question or a dare (Gemini watched them, 20 Dec: studio/channel/how-they-make-it.md)
    "short": ("{which} {n} सवाल, हर सवाल पर बस {t} सेकंड। बिना गूगल किए जवाब दीजिए!",
              "अच्छा बताइए, {which} इन {n} सवालों के जवाब, {t}-{t} सेकंड में दे पाएँगे? स्कोर कमेंट में लिखिए!",
              "सिर्फ़ पढ़ाई करने वाले ही ये {n} सवाल सही कर पाएँगे! {which} सवाल, {t} सेकंड हर सवाल पर।"),
    "long": ("नमस्ते दोस्तों! आज हम {which} {n} ज़रूरी सवाल करेंगे। हर सवाल पर आपको {t} सेकंड मिलेंगे। "
             "कॉपी-पेन साथ रखिए, और अपना स्कोर गिनते रहिए!",
             "नमस्ते! चलिए, आज की पढ़ाई शुरू करते हैं। {which} {n} सवाल हैं, हर सवाल के बाद {t} सेकंड सोचने के लिए। "
             "आख़िर में अपना स्कोर कमेंट में ज़रूर बताइएगा।"),
}
NEWS_INTRO = ("नमस्ते दोस्तों! आज की {n} बड़ी ख़बरें, और उन पर सवाल। हर सवाल पर {t} सेकंड, तो ध्यान से सुनिए!",
              "ख़बरें तो हम सब पढ़ते हैं... पर याद कितनी रहती हैं? चलिए देखते हैं! आज की {n} ख़बरें, {t}-{t} सेकंड में।",
              "आज की वो {n} ख़बरें, जिन पर परीक्षा में सवाल बन सकता है। सवाल देखिए, और {t} सेकंड में जवाब दीजिए।")
# 22 Dec: a Short says only the dare and the bye. The 66 s Maths Short spent 12 s on the class-style intro and 14 s
# on the outro, so only 1 question was left in it.
SHORT_NEWS_INTRO = ("आज की {n} ख़बरें, हर सवाल पर {t} सेकंड। जवाब दीजिए!", "आज की ख़बरों से {n} सवाल, {t} सेकंड हर सवाल पर!")
SHORT_OUTRO = "कितने सही हुए? कमेंट में लिखिए, और दोस्तों को भेजिए! रोज़ के सवालों के लिए सब्सक्राइब कीजिए।"
NEWS_ORDINAL = ("पहली", "दूसरी", "तीसरी", "चौथी", "पाँचवीं")
THINK = ("सोचिए...", "आपका जवाब क्या है?", "जल्दी बताइए!", "कमेंट में लिखिए, आपका जवाब?", "टाइम शुरू!")
ANSWER = ("सही जवाब है... {L}, {a}।", "जवाब है {L}, {a}।", "अगर आपने {L} चुना था, तो बिल्कुल सही! {a}।",
          "हाँ जी, सही जवाब है {L}, यानी {a}।", "देखिए, जवाब है {L}... {a}।")
HALF = ("शाबाश! आधे सवाल हो गए। अब तक कितने सही हुए? कमेंट में लिखिए, और अपने स्टडी ग्रुप में ये वीडियो भेजिए।",
        "बहुत बढ़िया! आधे सवाल हो गए। अपना स्कोर कमेंट में लिखते जाइए, और दोस्तों को भी साथ में पढ़ाइए, वीडियो शेयर करके।")
FACT_LEAD = ("सबसे पहले, ये समझिए", "अब अगली बात", "इसके साथ ये भी जान लीजिए", "अब ध्यान दीजिए", "एक और काम की बात",
             "अब आगे बढ़ते हैं", "ये भी याद रखिए", "अब ज़रा इसे देखिए", "और सुनिए", "अब एक और बात", "ये भी समझ लीजिए")
SITE = "smartfile-tools.pages.dev"            # Exam Adda website: the free mock test (owner: both links easy to find)
SITE_LINE = f"मुफ़्त मॉक टेस्ट: {SITE}"
SITE_SAY = " और भी सवाल चाहिए? मुफ़्त मॉक टेस्ट Exam Adda वेबसाइट पर है, लिंक डिस्क्रिप्शन में सबसे ऊपर।"
OUTRO = ("तो बताइए, आपके कितने जवाब सही हुए? कमेंट में अपना स्कोर लिखिए। और हाँ, रोज़ नए सवालों के लिए चैनल सब्सक्राइब कर लीजिए।",
         "अपना स्कोर कमेंट में ज़रूर बताइए! कल फिर मिलते हैं, नए सवालों के साथ। सब्सक्राइब करना मत भूलिएगा।",
         "कितने सही हुए? कमेंट में बताइए! रोज़ थोड़ी-थोड़ी प्रैक्टिस, बस यही चाहिए। चैनल सब्सक्राइब कर लीजिए।")


RAPID_THINK = 3                          # Top 30: seconds per question (what the winning Shorts do)
RAPID_INTRO = ("{which} के टॉप सवाल! हर सवाल पर {t} सेकंड, स्कोर गिनिए!",
               "{which}, एकदम फटाफट! {t} सेकंड, जवाब दीजिए!")
# 23 Dec: the winners ask for comments and shares with a push; we only asked for the score
RAPID_OUTRO = "कितने सही हुए? कमेंट में स्कोर लिखिए, और जिस दोस्त का पेपर आने वाला है, उसे ये वीडियो भेजिए!"


def special_card(questions, date_text):
    """(rows, sub line) of the title card of a special video, else None."""
    q, n = questions[0], len(questions)
    exam = f"{q['exam']} से पहले · Last Minute Revision" if q.get("exam") else ""
    if q.get("rapid"):
        name = mcq_bank.SUBJECTS[q["subject"]][0]
        return [(f"TOP {n}", GOLD), (name, WHITE), ("के सवाल", WHITE)], f"हर सवाल: {RAPID_THINK} सेकंड · {date_text}"
    if q.get("day_plan"):
        return ([("आज की", WHITE), ("पूरी तैयारी", GOLD), (f"{q['day_plan']} टॉपिक · {n} सवाल", WHITE)],
                exam or f"SSC, Railway, Police · {date_text}")
    if q.get("month"):
        return [(f"{q['month']} का", WHITE), ("करंट अफेयर्स", GOLD), (f"TOP {n} सवाल", WHITE)], exam or "पूरे महीने का रिवीजन"
    if q.get("marathon"):
        return ([("इस हफ़्ते का", WHITE), ("मैराथन रिवीजन", GOLD), (f"{q['marathon']} टॉपिक, एक वीडियो", WHITE)],
                f"SSC, Railway, Police · {date_text}")
    return None


def rapid_lines(questions, subject_name, seed=""):
    """Top 30: the intro, then only the answer of each question ("जवाब: …", the question stays on screen for a few
    seconds first), then a short outro, so 30 questions fit in a Short."""
    import random
    rng = random.Random(f"{seed}-rapid-{subject_name}")
    out = [{"text": say(rng.choice(RAPID_INTRO).format(which=subject_name, t=RAPID_THINK)), "mood": "happy"}]
    out += [{"text": say(f"जवाब: {q['options'][q['answer']]}।"), "mood": "happy"} for q in questions]
    out.append({"text": RAPID_OUTRO, "mood": "happy"})
    return out


def lines_for(questions, kind, subject_name, seed=""):
    """The spoken lines of one video: intro, per question (question, answer), outro. Friendly and varied: the
    same day gives the same words, other days other words, and two questions in a row never sound the same."""
    import random
    if questions[0].get("rapid"):
        return rapid_lines(questions, subject_name, seed)
    rng = random.Random(f"{seed}-{kind}-{subject_name}")
    n, t = len(questions), think_time(kind, questions[0]["subject"])
    which = ("करंट अफेयर्स, जी के, कंप्यूटर, विज्ञान, गणित और रीज़निंग के" if subject_name == mcq_bank.SUBJECTS["mix"][0]
             else f"{subject_name} के")
    intro = ((SHORT_NEWS_INTRO if kind == "short" else NEWS_INTRO) if subject_name == mcq_bank.SUBJECTS["ca"][0]
             else INTRO[kind])
    topics = {q.get("topic") for q in questions}
    first = rng.choice(intro).format(n=n, which=which, t=t)
    if questions[0].get("marathon"):           # Sunday: the week's topics in one revision video
        first = (f"नमस्ते दोस्तों! ये है इस हफ़्ते का मैराथन रिवीजन। {questions[0]['marathon']} टॉपिक, एक वीडियो में: "
                 f"हर टॉपिक की ज़रूरी बातें, फिर उसके सवाल, हर सवाल पर {t} सेकंड। चलिए शुरू करते हैं!")
    if questions[0].get("day_plan"):           # the day's one full class: the news, then every topic
        first = (f"नमस्ते दोस्तों! ये है आज की पूरी तैयारी, एक वीडियो में: {questions[0]['day_plan']} टॉपिक और {n} सवाल। "
                 f"पहले आज की ख़बरें, फिर हर टॉपिक आसान भाषा में, और उसके सवाल, हर सवाल पर {t} सेकंड। "
                 "कॉपी-पेन ले लीजिए!")
    if questions[0].get("month"):              # the 1st: last month's news in one revision video
        first = (f"नमस्ते दोस्तों! ये है {questions[0]['month']} का पूरा करंट अफेयर्स, {n} सबसे ज़रूरी सवालों में। "
                 f"हर सवाल पर {t} सेकंड। चलिए शुरू करते हैं!")
    if questions[0].get("exam"):               # an exam within days: say it first
        first = f"{questions[0]['exam']} की परीक्षा पास है, ये वीडियो लास्ट मिनट रिवीजन के लिए है। " + first
    if subject_name != mcq_bank.SUBJECTS["ca"][0] and len(topics) == 1 and questions[0].get("topic"):
        first = (f"आज का टॉपिक है, {questions[0]['topic']}। इसके {n} सबसे ज़रूरी सवाल, जो परीक्षा में पूछे जा सकते हैं। "
                 f"हर सवाल पर {t} सेकंड।")
        if lesson_of(questions[0], kind):
            first = (f"आज का टॉपिक है, {questions[0]['topic']}। पहले इसकी ज़रूरी बातें आराम से समझते हैं, "
                     f"फिर इन्हीं पर {n} सवाल करेंगे, हर सवाल पर {t} सेकंड।")
        if kind == "short":
            first = f"{questions[0]['topic']}: {n} सवाल, हर सवाल पर {t} सेकंड!"
        h = hook_of(questions[0], kind)
        if h:                                  # a Short: the curious question alone, then straight in
            first = h["q"] + (" जवाब इसी वीडियो में है। " if h.get("a") else " ") + (first if kind == "long" else "")
    if subject_name == mcq_bank.SUBJECTS["ca"][0] and n == 1 and hook_of(questions[0], kind):
        first = f"आज की बड़ी ख़बर: {questions[0]['hook']['q']} {t} सेकंड में जवाब दीजिए!"
    out = [{"text": say(first), "mood": "happy"}]
    last_topic = None
    think = answer = None
    for i, q in enumerate(questions):
        if i == n - 1 and n > 1:
            lead = "और अब आख़िरी सवाल।"
        elif i < len(ORDINAL):
            lead = f"{ORDINAL[i]} सवाल।"
        else:
            lead = f"सवाल नंबर {i + 1}।"
        news = q["subject"] == "ca"
        facts = lesson_of(q, kind)
        new_topic = kind == "long" and not news and q.get("topic") and q["topic"] != last_topic
        if facts:                                  # the lesson first: "पहली बात: …", then the questions on it
            for j, (spoken, _, _, _) in enumerate(lesson_steps(q, kind)):
                if j == 0 and new_topic:
                    spoken = f"अब बात करते हैं, {q['topic']} की। {intro_of(q)}पहले ज़रूरी बातें समझते हैं। {spoken}"
                # owner (20 Dec): "topic ka describe ache se karo ... thoda fast": the teaching is a little quicker
                out.append({"text": say(spoken), "mood": "teach" if kind == "long" else "normal"})
            lead = ("चलिए, पहला सवाल हम साथ में हल करते हैं। " if kind == "long" and q.get("explain") and not news
                    else "चलिए, अब इन्हीं पर सवाल करते हैं। ") + lead
        elif new_topic:
            lead = f"अब टॉपिक है, {q['topic']}। " + lead          # the long video goes topic by topic
        last_topic = q.get("topic")
        if news:                                   # like a news anchor: "दूसरी ख़बर, अर्थव्यवस्था से।"
            lead = ("तो सवाल ये है।" if n == 1 else
                    (f"{NEWS_ORDINAL[i]} ख़बर" if i < len(NEWS_ORDINAL) else "अगली ख़बर") + f", {q.get('category') or 'देश'} से।")
        think = rng.choice([x for x in THINK if x != think])
        # 22 Dec: a Short does not read the question out (it is on screen, as in the winning Shorts and our Top 8);
        # read out, one question took about 35 s and the Shorts were left with a single question
        out.append({"text": say(f"{lead} {think}" if kind == "short" else f"{lead} {q['q']} {think}"), "mood": "normal"})
        answer = rng.choice([x for x in ANSWER if x != answer])
        said = answer.format(L=mcq_bank.LETTERS[q["answer"]], a=q["options"][q["answer"]])
        extra = rng.choice(HALF) if kind == "long" and n >= 10 and i == n // 2 - 1 else ""
        why = q.get("explain", "")
        if kind == "long" and not news and facts and why:
            # 23 Dec, against a teacher's class: the teacher solves one question on the board step by step
            why = ("देखिए, स्टेप बाय स्टेप: " + re.sub(r"^ट्रिक:\s*", "", why).rstrip("।. ")
                   + "। यही तरीका आगे के सवालों में लगाइए।")
        if news:
            why = re.sub(r"\s*\(स्रोत:[^)]*\)\s*", " ", why).strip()
            if q.get("headline"):
                why = f"ख़बर ये है: {q['headline']}।"
            source = (q.get("source") or {}).get("name")
            if source:
                why += f" ये जानकारी {source} से है।"
            if kind == "short":                # the news line and its source stay on screen
                why = ""
        out.append({"text": say(f"{said} {why} {extra}"), "mood": "happy"})
    if kind == "long" and questions[-1].get("homework"):
        hw = questions[-1]["homework"]
        out.append({"text": say(f"और अब आपका होमवर्क। {hw['q']} इसका जवाब हम नहीं बताएँगे, आप कमेंट में लिखिए, "
                                "देखते हैं कितने लोग सही लिखते हैं!"), "mood": "happy"})
    out.append({"text": SHORT_OUTRO if kind == "short" else rng.choice(OUTRO) + SITE_SAY, "mood": "happy"})
    return out


# ---------------- drawing ----------------
def cover(path, W, H):
    """The picture filling W×H (centre crop), slightly sharpened after scaling up."""
    from PIL import ImageFilter, ImageOps
    im = ImageOps.fit(Image.open(path).convert("RGB"), (W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))


def background(W, H, accent, picture=None):
    """The topic's 3D picture behind everything (only a light shade, so it stays clear), else the plain design."""
    if picture and os.path.exists(picture):
        # 21 Dec (owner's screenshot): a busy photo behind the title made the text hard to read. Behind text the
        # photo is softly blurred and a little darker (the topic still shows); the photo card shows it sharp.
        from PIL import ImageFilter
        img = cover(picture, W, H).filter(ImageFilter.GaussianBlur(W / 110)).convert("RGBA")
        shade = np.zeros((H, 1, 4), np.uint8)
        y = np.linspace(0, 1, H)
        shade[:, 0, 3] = (110 + 60 * np.maximum(0, 1 - y / .18) + 60 * np.maximum(0, (y - .8) / .2)).astype(np.uint8)
        shade[:, 0, :3] = (10, 15, 40)
        img.alpha_composite(Image.fromarray(shade.repeat(W, axis=1), "RGBA"))
        img = vignette(img.convert("RGB"))       # RGB: see below
        _BG["last"] = img.copy()
        return img
    top, bottom = np.array(NAVY[0], float), np.array(NAVY[1], float)
    y = np.linspace(0, 1, H)[:, None, None]
    im = (top * (1 - y) + bottom * y).repeat(W, axis=1).astype(np.uint8)
    # RGB on purpose: ImageDraw blends a see-through fill only on an RGB image (on RGBA it replaces the pixels,
    # which hid the whole topic photo under the title card's shade)
    img = Image.fromarray(im, "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for k, (cx, cy, r) in enumerate(((W * .9, H * .08, W * .35), (W * .05, H * .95, W * .45))):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=accent + (38 if k == 0 else 28,))
    for y in range(24, H, 56):                     # a soft dotted "notebook" pattern
        for x in range(24 + (28 if (y // 56) % 2 else 0), W, 56):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255, 22))
    img = vignette(img)
    _BG["last"] = img.copy()
    return img


_BG = {}            # the last background drawn: the video zooms only this layer, the cards and text stay still


_VIGNETTE = {}


def vignette(img, edge=.78):
    """Cinematic soft dark edges (what the winning channels' screens have); the centre stays as it was."""
    W, H = img.size
    if (W, H) not in _VIGNETTE:
        y, x = np.ogrid[-1:1:H * 1j, -1:1:W * 1j]
        r = np.clip((np.sqrt(x * x + y * y) / math.sqrt(2) - .45) / .55, 0, 1)
        _VIGNETTE[W, H] = (1 - (1 - edge) * r * r)[..., None].astype(np.float32)
    return Image.fromarray((np.asarray(img, np.float32) * _VIGNETTE[W, H]).astype(np.uint8), "RGB")


def fit_text(d, text, width, size, max_lines, min_size=26):
    lines = wrap(d, text, size, width)
    while len(lines) > max_lines and size > min_size:
        size -= 2
        lines = wrap(d, text, size, width)
    return lines, size


def header(d, W, kind, subject, k, n):
    name, accent = mcq_bank.SUBJECTS[subject]
    s = 44 if kind == "short" else 38
    pad = 60 if kind == "short" else 70
    y = 70 if kind == "short" else 40
    tdraw(d, pad, y, brand(), s, GOLD, stroke=3, sfill=(10, 15, 40))
    chip = f"  {name}  "
    cw = tw(d, chip, s - 6)
    x = W - pad - cw
    d.rounded_rectangle((x - 10, y - 4, x + cw + 10, y + s * 1.45), 30, fill=WHITE, outline=accent, width=5)
    tdraw(d, x, y, chip, s - 6, accent)
    if n:
        label = f"सवाल {k}/{n}"
        tdraw(d, pad, y + s * 1.6, label, s - 10, (200, 210, 240))
    if kind == "long":                           # the website, at the top of every frame of a long video
        f = 30
        w = tw(d, SITE_LINE, f)
        d.rounded_rectangle((W / 2 - w / 2 - 24, y - 2, W / 2 + w / 2 + 24, y + 48), 24, fill=(10, 15, 40, 200))
        tdraw(d, W / 2 - w / 2, y + 2, SITE_LINE, f, GOLD)


def letter_badge(d, x, y, r, letter, fill, ink=WHITE):
    d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    n = int(r * 1.1)
    tdraw(d, x - tw(d, letter, n) / 2, y - n * .72, letter, n, ink)


def check_mark(d, x, y, r):
    d.line([(x - r * .5, y), (x - r * .1, y + r * .45), (x + r * .6, y - r * .45)], fill=WHITE, width=max(4, int(r * .28)),
           joint="curve")


def option_boxes(W, H, kind):
    if kind == "short":
        x0, x1, y, h, gap = 60, W - 60, 700, 136, 22
        return [(x0, y + i * (h + gap), x1, y + i * (h + gap) + h) for i in range(4)]
    x0, y0, w, h, gx, gy = 70, 560, (W - 140 - 40) / 2, 150, 40, 32
    return [(x0 + (i % 2) * (w + gx), y0 + (i // 2) * (h + gy), x0 + (i % 2) * (w + gx) + w, y0 + (i // 2) * (h + gy) + h)
            for i in range(4)]


PAPER, NEWS_RED, NEWS_INK = (255, 250, 236), (200, 24, 38), (20, 20, 20)


def news_card(d, card, kind, category):
    """Current Affairs: a newspaper cutting with a red "आज की ख़बर से सवाल" band and the news category stamp."""
    d.rounded_rectangle(card, 30, fill=PAPER)
    band = 70 if kind == "short" else 58
    d.rounded_rectangle((card[0], card[1], card[2], card[1] + band), 30, fill=NEWS_RED)
    d.rectangle((card[0], card[1] + band - 30, card[2], card[1] + band), fill=NEWS_RED)
    s = 40 if kind == "short" else 32
    tdraw(d, card[0] + 36, card[1] + (band - s * 1.4) / 2, "आज की ख़बर से सवाल", s, WHITE)
    if category:
        cw = tw(d, category, s - 6)
        x = card[2] - 36 - cw
        d.rounded_rectangle((x - 18, card[1] + 10, x + cw + 18, card[1] + band - 10), 18, fill=WHITE)
        tdraw(d, x, card[1] + (band - (s - 6) * 1.4) / 2, category, s - 6, NEWS_RED)
    for k, yy in enumerate((card[3] - 26, card[3] - 18)):        # the double rule under a newspaper story
        d.line((card[0] + 40, yy, card[2] - 40, yy), fill=NEWS_INK, width=3 if k == 0 else 1)
    return band


def ticker(d, W, H, kind, date_text, source):
    """A news strip: date and source (a label, never "LIVE": the video is not live)."""
    y0, h = (196, 54) if kind == "short" else (H - 54, 54)
    d.rectangle((0, y0, W, y0 + h), fill=(255, 255, 255, 235))
    label = " करंट अफेयर्स "
    s = 34 if kind == "short" else 30
    lw = tw(d, label, s) + 30
    d.rectangle((0, y0, lw, y0 + h), fill=NEWS_RED)
    tdraw(d, 15, y0 + (h - s * 1.4) / 2, label, s, WHITE)
    text = "  •  ".join(x for x in (date_text, f"स्रोत: {source}" if source else "", "परीक्षा की तैयारी") if x)
    tdraw(d, lw + 24, y0 + (h - s * 1.4) / 2, text, s, NEWS_INK)


def timer_ring(d, kind, left, frac):
    """The countdown ring; the video redraws it every frame so it drains smoothly between the seconds."""
    W, _ = SIZE[kind]
    if kind == "short":                    # top centre, between the brand and the subject chip
        cx, cy, r = W / 2, 110, 88
    else:
        cx, cy, r = W - 200, 345, 150
    frac = max(0.0, frac)
    color = GREEN if frac > .5 else GOLD if frac > .25 else (230, 57, 70)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255))
    e, f = r * .09, r * .27
    if frac > 0:
        d.pieslice((cx - r + e, cy - r + e, cx + r - e, cy + r - e), -90, -90 + 360 * frac, fill=color)
    d.ellipse((cx - r + f, cy - r + f, cx + r - f, cy + r - f), fill=WHITE)
    num, ns = str(left), 110 if kind == "long" else 80
    tdraw(d, cx - tw(d, num, ns) / 2, cy - ns * .73, num, ns, INK)


HOMEWORK_LINE = "होमवर्क: अपना जवाब कमेंट में लिखिए"


def homework_frame(kind, q, date_text=""):
    """The class's last question, left unsolved: its options and a gold strip, no answer."""
    img = question_frame(kind, q, 0, 0, "ask", date_text=date_text)
    W, H = SIZE[kind]
    d = ImageDraw.Draw(img, "RGBA")
    s = 56 if kind == "short" else 50
    w = tw(d, HOMEWORK_LINE, s)
    y = H - s * 2.6
    d.rounded_rectangle((W / 2 - w / 2 - 36, y - 14, W / 2 + w / 2 + 36, y + s * 1.55), 40, fill=GOLD)
    tdraw(d, W / 2 - w / 2, y, HOMEWORK_LINE, s, (10, 15, 40))
    return img


def question_frame(kind, q, k, n, state, left=None, total=None, date_text=""):
    """state: "ask" (options), "timer" (with the countdown), "answer" (right option green + why).
    Current Affairs questions get the newsroom look (newspaper card, category stamp, news strip, headline)."""
    W, H = SIZE[kind]
    name, accent = mcq_bank.SUBJECTS[q["subject"]]
    news = q["subject"] == "ca"
    img = background(W, H, accent, q.get("picture"))
    d = ImageDraw.Draw(img, "RGBA")
    header(d, W, kind, q["subject"], k, n)
    # question card
    if kind == "short":
        card, qw, qsize, qlines = (50, 280 if news else 250, W - 50, 660), W - 180, 60, 4
    else:
        card, qw, qsize, qlines = (70, 170, W - (400 if state == "timer" else 70), 520), W - (560 if state == "timer" else 230), 58, 4
    top = card[1]
    if news:
        top += news_card(d, card, kind, q.get("category", ""))
        ticker(d, W, H, kind, date_text, (q.get("source") or {}).get("name", ""))
        qlines -= 1
    else:
        d.rounded_rectangle(card, 36, fill=WHITE)
        d.rounded_rectangle((card[0], card[1], card[0] + 16, card[3]), 8, fill=accent)
    lines, size = fit_text(d, q["q"], qw, qsize, qlines)
    lh = size * 1.45
    y = (top + card[3] - (30 if news else 0)) / 2 - lh * len(lines) / 2
    for s in lines:
        tdraw(d, card[0] + 60, y, s, size, INK)
        y += lh
    # options
    for i, (x0, y0, x1, y1) in enumerate(option_boxes(W, H, kind)):
        right = i == q["answer"]
        if state == "answer":
            fill = GREEN if right else (255, 255, 255, 120)
            ink = WHITE if right else MUTED
        else:
            fill, ink = (255, 255, 255, 240), INK
        d.rounded_rectangle((x0, y0, x1, y1), 28, fill=fill, outline=accent if state != "answer" else None, width=4)
        r = (y1 - y0) * .3
        cx, cy = x0 + r + 26, (y0 + y1) / 2
        letter_badge(d, cx, cy, r, mcq_bank.LETTERS[i], WHITE if (state == "answer" and right) else accent,
                     GREEN if (state == "answer" and right) else WHITE)
        olines, osize = fit_text(d, q["options"][i], x1 - cx - r - 70, 50 if kind == "short" else 44, 2, 26)
        oy = cy - osize * 1.3 * len(olines) / 2 - osize * .15
        for s in olines:
            tdraw(d, cx + r + 30, oy, s, osize, ink)
            oy += osize * 1.3
        if state == "answer" and right:
            check_mark(d, x1 - 60, cy, 34)
    boxes = option_boxes(W, H, kind)
    below = boxes[-1][3] + 50
    if state == "timer":
        timer_ring(d, kind, left, left / total)
        hint = "कमेंट में अपना जवाब लिखें"
        hs = 44 if kind == "short" else 34
        hy = below - 20 if kind == "short" else H - (130 if news else 70)
        hx = W / 2 - tw(d, hint, hs) / 2
        d.rounded_rectangle((hx - 24, hy - 8, hx + tw(d, hint, hs) + 24, hy + hs * 1.5), 24, fill=(0, 0, 0, 120))
        tdraw(d, hx, hy, hint, hs, WHITE)
    shown = q.get("headline") if news and q.get("headline") else q.get("explain")
    if state == "answer" and shown:
        es = 44 if kind == "short" else 36
        ew = W - 160
        label = "ख़बर: " if news and q.get("headline") else ""
        elines, es = fit_text(d, label + shown, ew - 60, es, 3 if kind == "short" else 2, 24)
        ey = below - 20 if kind == "short" else H - (100 if news else 40) - es * 1.4 * len(elines) - 30
        eh = es * 1.4 * len(elines) + 40
        d.rounded_rectangle((80, ey, W - 80, ey + eh), 24, fill=PAPER if news else (255, 246, 214),
                            outline=NEWS_RED if news else None, width=4)
        yy = ey + 20
        for j, s in enumerate(elines):
            if j == 0 and label:
                tdraw(d, 110, yy, label, es, NEWS_RED)
                tdraw(d, 110 + tw(d, label, es), yy, s[len(label):].lstrip(), es, NEWS_INK)
            else:
                tdraw(d, 110, yy, s, es, NEWS_INK if news else (90, 60, 0))
            yy += es * 1.4
        src = (q.get("source") or {}).get("name")
        if src and kind == "short" and not news:
            tdraw(d, 90, ey + eh + 20, f"स्रोत: {src}", 32, (200, 210, 240))
    return img.convert("RGB")


def picture_card(kind, q, k, n, date_text=""):
    """About a second with the topic's picture large and clear: a blurred copy fills the frame, the sharp picture in
    the middle, the topic (or the news category) written big above it."""
    from PIL import ImageFilter
    W, H = SIZE[kind]
    name, accent = mcq_bank.SUBJECTS[q["subject"]]
    base = cover(q["picture"], W, H).filter(ImageFilter.GaussianBlur(28)).convert("RGBA")
    base.alpha_composite(Image.new("RGBA", (W, H), (10, 15, 40, 110)))
    base = base.convert("RGB")
    d = ImageDraw.Draw(base, "RGBA")
    header(d, W, kind, q["subject"], k, n)
    side = min(W - 120, 960) if kind == "short" else 640
    box = ((W - side) // 2, 520 if kind == "short" else 300)
    if kind == "long":
        box = ((W - side * 16 // 9) // 2, 300)
        sharp = cover(q["picture"], side * 16 // 9, side)
    else:
        sharp = cover(q["picture"], side, side)
    mask = Image.new("L", sharp.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *sharp.size), 40, fill=255)
    d.rounded_rectangle((box[0] - 10, box[1] - 10, box[0] + sharp.size[0] + 10, box[1] + sharp.size[1] + 10), 48,
                        fill=WHITE)
    base.paste(sharp, box, mask)
    news = q["subject"] == "ca"
    label = (q.get("category") or "ख़बर") if news else (q.get("topic") or name)
    over = "आज की ख़बर" if news else "टॉपिक"
    big = 92 if kind == "short" else 72
    lines, big = fit_text(d, label, W - 120, big, 2, 48)
    y = (box[1] - 70 - big * 1.3 * len(lines)) if kind == "short" else 150
    s_ = 44 if kind == "short" else 36
    tdraw(d, W / 2 - tw(d, over, s_) / 2, y - s_ * 1.6, over, s_, (255, 220, 120) if not news else (255, 170, 170))
    for line in lines:
        tdraw(d, W / 2 - tw(d, line, big) / 2, y, line, big, WHITE, stroke=6, sfill=(10, 15, 40))
        y += big * 1.3
    return base.convert("RGB")


def lesson_frame(kind, q, fact, j, m, easy="", label=""):
    """The lesson before a topic's questions: the topic's picture stays clear behind, a white card carries one fact
    ("बात j/m") in big letters, dots show how far the lesson is."""
    W, H = SIZE[kind]
    name, accent = mcq_bank.SUBJECTS[q["subject"]]
    img = background(W, H, accent, q.get("picture"))
    d = ImageDraw.Draw(img, "RGBA")
    header(d, W, kind, q["subject"], 0, 0)
    topic = q.get("topic") or name
    if kind == "short":
        card, size, width, lines_max = (50, 520, W - 50, 1440), 62, W - 200, 7
        ty, big = 250, 84
    else:
        card, size, width, lines_max = (int(W * .40), 180, W - 70, H - 120), 56, int(W * .60) - 140, 7
        ty, big = 190, 70
    # "जानिए" and the topic, large over the picture
    tx = 60 if kind == "short" else 70
    tlines, big = fit_text(d, topic, (W - 120) if kind == "short" else int(W * .40) - 120, big, 2, 44)
    d.rounded_rectangle((tx, ty, tx + tw(d, " जानिए ", 40) + 20, ty + 62), 20, fill=accent)
    tdraw(d, tx + 10, ty + 4, " जानिए ", 40, WHITE)
    y = ty + 90
    for line in tlines:
        tdraw(d, tx, y, line, big, WHITE, stroke=6, sfill=(10, 15, 40))
        y += big * 1.3
    # the fact card, as tall as its text, in the middle of the frame
    r = 44 if kind == "short" else 38
    esize, elines = 0, []
    if easy:                                   # the long video: the fact, then "आसान भाषा में: …" below it
        size, esize = 48, 40
        while True:
            lines, size = fit_text(d, fact, width, size, 4, 30)
            elines, esize = fit_text(d, "आसान भाषा में: " + easy, width, esize, 4, 26)
            need = 90 + 2 * r + size * 1.45 * len(lines) + 30 + esize * 1.45 * len(elines) + 70
            if need <= card[3] - card[1] or size <= 30:
                break
            size, esize = size - 4, esize - 3
    else:
        lines, size = fit_text(d, fact, width, size, lines_max, 34)
    need = 90 + 2 * r + size * 1.45 * len(lines) + (30 + esize * 1.45 * len(elines) if elines else 0) + 70
    if need < card[3] - card[1]:
        mid = (card[1] + card[3]) / 2
        card = (card[0], int(mid - need / 2), card[2], int(mid + need / 2))
    d.rounded_rectangle((card[0] + 8, card[1] + 12, card[2] + 8, card[3] + 12), 36, fill=(0, 0, 0, 90))
    d.rounded_rectangle(card, 36, fill=WHITE)
    d.rounded_rectangle((card[0], card[1], card[0] + 18, card[3]), 9, fill=accent)
    letter_badge(d, card[0] + 60 + r, card[1] + 50 + r, r, "?" if label else str(j), accent)
    if label:                                  # no "बात 2/8" counter (owner): only the answer card is labelled
        tdraw(d, card[0] + 80 + 2 * r, card[1] + 50 + r - 26, label, 40 if kind == "short" else 34, MUTED)
    top = card[1] + 90 + 2 * r
    room = card[3] - 40 - top
    body = size * 1.45 * len(lines) + (30 + esize * 1.45 * len(elines) if elines else 0)
    y = top + max(0, (room - body) / 2)
    for line in lines:
        tdraw(d, card[0] + 70, y, line, size, INK)
        y += size * 1.45
    if elines:
        y += 30
        d.line((card[0] + 70, y - 16, card[2] - 50, y - 16), fill=(220, 224, 235), width=3)
        for line in elines:
            tdraw(d, card[0] + 70, y, line, esize, (24, 86, 160))   # dark blue: readable on white
            y += esize * 1.45
    # progress dots
    dy = card[3] + 60 if kind == "short" else card[3] + 45
    gap = 46
    x0 = (card[0] + card[2]) / 2 - gap * (m - 1) / 2
    for k in range(m):
        rr = 13 if k == j - 1 else 9
        d.ellipse((x0 + k * gap - rr, dy - rr, x0 + k * gap + rr, dy + rr),
                  fill=(GOLD if k == j - 1 else (255, 255, 255, 170) if k < j else (255, 255, 255, 80)))
    return img.convert("RGB")


def title_card(kind, subject, n, date_text, outro=False, topic=None, picture=None, hook=None, heading="क्या आप जानते हैं?",
               marathon=0, special=None):
    W, H = SIZE[kind]
    name, accent = mcq_bank.SUBJECTS[subject]
    img = background(W, H, accent, picture)
    d = ImageDraw.Draw(img, "RGBA")
    if picture:
        d.rectangle((0, 0, W, H), fill=(10, 15, 40, 90))
    header(d, W, kind, subject, 0, 0)
    big = 120 if kind == "short" else 110
    if outro:
        rows = [("आपके कितने", WHITE), ("सही हुए?", GOLD), ("कमेंट करें", WHITE)]
        sub = SITE_LINE
    elif special:                              # (rows, sub line): Top 30, the day's full class, the month
        rows, sub = special
    elif subject == "ca":
        rows = ([("आज की", WHITE), ("बड़ी ख़बर", GOLD), ("पर सवाल", WHITE)] if n == 1 else
                [(f"आज की {n}", WHITE), ("बड़ी ख़बरें", GOLD), ("सवालों में", WHITE)])
        sub = f"न्यूज़ क्विज़ · {date_text}"
    elif marathon:
        rows = [("इस हफ़्ते का", WHITE), ("मैराथन रिवीजन", GOLD), (f"{marathon} टॉपिक, एक वीडियो", WHITE)]
        sub = f"SSC, Railway, Police · {date_text}"
    elif hook and kind == "short":             # the curious question first: big, gold, over the topic's picture
        hl, hs = fit_text(d, hook, W - 120, 96, 5, 60)
        y = H * .2
        if heading:                            # a question with an answer later; a Maths trick needs no heading
            tdraw(d, W / 2 - tw(d, heading, 54) / 2, y, heading, 54, WHITE, stroke=5, sfill=(10, 15, 40))
            y += 54 * 1.9
        for line in hl:
            tdraw(d, W / 2 - tw(d, line, hs) / 2, y, line, hs, GOLD, stroke=6, sfill=(10, 15, 40))
            y += hs * 1.32
        sub = f"{topic or name} · {n} सवाल · {date_text}"
        ss = 46
        while tw(d, sub, ss) > W - 140 and ss > 30:
            ss -= 2
        sw = tw(d, sub, ss)
        d.rounded_rectangle((W / 2 - sw / 2 - 30, y + 40, W / 2 + sw / 2 + 30, y + 40 + ss * 1.6), 30, fill=accent)
        tdraw(d, W / 2 - sw / 2, y + 46, sub, ss, WHITE)
        return img.convert("RGB")
    elif topic:
        rows = [("आज का टॉपिक", WHITE), (topic, GOLD), (f"{n} ज़रूरी सवाल", WHITE)]
        sub = f"{name} · हर सवाल: {think_time(kind, subject)} सेकंड · {date_text}"
    else:
        rows = [(f"आज के {n}", WHITE), (f"{name}", GOLD), ("के सवाल", WHITE)]
        sub = f"हर सवाल: {think_time(kind, subject)} सेकंड · {date_text}"
    y = H * (.3 if kind == "short" else .2)
    for text, color in rows:
        size = big
        while tw(d, text, size) > W - 100 and size > 56:
            size -= 6
        tdraw(d, W / 2 - tw(d, text, size) / 2, y, text, size, color, stroke=6, sfill=(10, 15, 40))
        y += big * 1.35
    ss = 46 if kind == "short" else 40
    while tw(d, sub, ss) > W - 120 and ss > 26:
        ss -= 2
    sw = tw(d, sub, ss)
    d.rounded_rectangle((W / 2 - sw / 2 - 30, y + 30, W / 2 + sw / 2 + 30, y + 30 + ss * 1.6), 30, fill=accent)
    tdraw(d, W / 2 - sw / 2, y + 36, sub, ss, WHITE)
    return img.convert("RGB")


def news_thumbnail(path, n, date_text, sample=None, picture=None):
    """Current Affairs: a front page. Masthead, red "करंट अफेयर्स" band, big headline words, one question."""
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img, "RGBA")
    tdraw(d, 40, 22, brand(), 64, NEWS_INK)
    tdraw(d, W - 40 - tw(d, date_text, 40), 40, date_text, 40, NEWS_INK)
    d.line((40, 112, W - 40, 112), fill=NEWS_INK, width=5)
    d.line((40, 122, W - 40, 122), fill=NEWS_INK, width=2)
    d.rectangle((0, 140, W, 220), fill=NEWS_RED)
    tdraw(d, 40, 146, "करंट अफेयर्स · आज की बड़ी ख़बर" if n == 1 else f"करंट अफेयर्स · आज की {n} बड़ी ख़बरें", 54, WHITE)
    y = 250
    for text, size, color in (("ख़बरें पढ़ीं?", 104, NEWS_INK), ("अब जवाब दो!", 104, NEWS_RED)):
        tdraw(d, 40, y, text, size, color, stroke=3, sfill=WHITE)
        y += size * 1.3
    tdraw(d, 40, H - 110, "परीक्षा में पूछे जा सकने वाले सवाल", 40, (90, 90, 90))
    if picture and os.path.exists(picture):                  # the first news' picture, like a front-page photo
        x0, y0, x1, y1 = 700, 250, W - 40, H - 40
        photo = cover(picture, x1 - x0, y1 - y0)
        d.rectangle((x0 - 6, y0 - 6, x1 + 6, y1 + 6), fill=NEWS_INK)
        img.paste(photo, (x0, y0))
    elif sample:
        x0, y0, x1, y1 = 700, 250, W - 40, H - 40
        d.rounded_rectangle((x0, y0, x1, y1), 24, fill=WHITE, outline=NEWS_INK, width=3)
        lines, size = fit_text(d, sample["q"], x1 - x0 - 50, 32, 3, 22)
        yy = y0 + 20
        for s in lines:
            tdraw(d, x0 + 25, yy, s, size, NEWS_INK)
            yy += size * 1.35
        for i, opt in enumerate(sample["options"]):
            short = opt if tw(d, opt, 30) < x1 - x0 - 110 else opt[:20] + "…"
            yy += 10
            letter_badge(d, x0 + 50, yy + 26, 22, mcq_bank.LETTERS[i], NEWS_RED)
            tdraw(d, x0 + 85, yy + 4, short, 30, NEWS_INK)
            yy += 52
    img.convert("RGB").save(path, quality=92)


def topic_thumbnail(path, subject, n, date_text, topic, picture):
    """The topic's 3D picture filling the right side; the topic name big on the left, "N ज़रूरी सवाल"."""
    W, H = 1280, 720
    name, accent = mcq_bank.SUBJECTS[subject]
    img = Image.new("RGB", (W, H), (15, 25, 70)).convert("RGBA")
    img.paste(cover(picture, 760, H), (W - 760, 0))
    fade = np.zeros((1, 760, 4), np.uint8)
    fade[0, :, :3] = (15, 25, 70)
    fade[0, :, 3] = np.clip(255 * (1 - np.linspace(0, 1, 760) / .35), 0, 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(fade.repeat(H, axis=0), "RGBA"), (W - 760, 0))
    img = img.convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")
    tdraw(d, 40, 30, brand(), 40, GOLD)
    d.rounded_rectangle((40, 100, 40 + tw(d, name, 40) + 40, 160), 20, fill=accent)
    tdraw(d, 60, 102, name, 40, WHITE)
    lines, size = fit_text(d, topic, 640, 110, 3, 60)
    y = 200
    for line in lines:
        tdraw(d, 40, y, line, size, WHITE, stroke=7, sfill=(0, 0, 0))
        y += size * 1.25
    tdraw(d, 40, y + 10, f"{n} ज़रूरी सवाल", 76, GOLD, stroke=6, sfill=(0, 0, 0))
    d.rounded_rectangle((40, H - 90, 40 + tw(d, date_text, 34) + 40, H - 36), 18, fill=(230, 57, 70))
    tdraw(d, 60, H - 88, date_text, 34, WHITE)
    img.convert("RGB").save(path, quality=92)


def thumbnail(path, subject, n, date_text, sample=None, topic=None, picture=None):
    """1280×720: big yellow words on the subject colour, one sample question with options, date and brand.
    With a topic picture: the picture and the topic name (news: a front page)."""
    if subject == "ca":
        return news_thumbnail(path, n, date_text, sample, picture)
    if topic and picture and os.path.exists(picture) and subject != "mix":
        return topic_thumbnail(path, subject, n, date_text, topic, picture)
    W, H = 1280, 720
    name, accent = mcq_bank.SUBJECTS[subject]
    img = Image.new("RGB", (W, H), accent)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(0, W + H, 60):
        d.line([(i, 0), (i - H, H)], fill=(255, 255, 255, 18), width=24)
    d.rectangle((0, 0, 560, H), fill=(15, 25, 70, 235))
    tdraw(d, 40, 34, brand(), 40, GOLD)
    y = 140
    for text, size, color in ((f"{n} सवाल", 120, GOLD), (name, 92 if len(name) < 9 else 70, WHITE),
                              ("कितने सही?", 70, (255, 120, 120))):
        tdraw(d, 40, y, text, size, color, stroke=6, sfill=(0, 0, 0))
        y += size * 1.3
    tdraw(d, 400, 330, "?", 200, GOLD, stroke=8, sfill=(0, 0, 0))
    d.rounded_rectangle((40, H - 100, 40 + tw(d, date_text, 38) + 40, H - 40), 20, fill=accent)
    tdraw(d, 60, H - 98, date_text, 38, WHITE)
    # sample question card
    x0, y0, x1 = 600, 70, W - 40
    d.rounded_rectangle((x0, y0, x1, H - 60), 30, fill=WHITE)
    if sample:
        lines, size = fit_text(d, sample["q"], x1 - x0 - 60, 40, 3, 26)
        yy = y0 + 30
        for s in lines:
            tdraw(d, x0 + 30, yy, s, size, INK)
            yy += size * 1.35
        yy += 20
        for i, opt in enumerate(sample["options"]):
            short = opt if tw(d, opt, 34) < x1 - x0 - 140 else opt[:22] + "…"
            d.rounded_rectangle((x0 + 30, yy, x1 - 30, yy + 72), 20, outline=accent, width=4)
            letter_badge(d, x0 + 70, yy + 36, 24, mcq_bank.LETTERS[i], accent)
            tdraw(d, x0 + 110, yy + 12, short, 34, INK)
            yy += 88
    img.convert("RGB").save(path, quality=92)


# ---------------- sound ----------------
def read_wav(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getframerate() != R:
            a = np.interp(np.linspace(0, len(a), int(len(a) * R / w.getframerate()), endpoint=False), np.arange(len(a)), a)
    return a


def tone(freq, sec, vol, decay=8.0):
    t = np.arange(int(sec * R)) / R
    return (np.sin(2 * math.pi * freq * t) * np.exp(-decay * t) * vol).astype(np.float32)


def silence(sec):
    return np.zeros(int(sec * R), np.float32)


def news_sting():
    """Our own short "news" sting (three quick rising notes on a soft low hit), about 0.9 s."""
    hit = tone(110, .5, .35, 7) + tone(55, .5, .25, 6)
    notes = np.concatenate([tone(f, .13, .22, 14) for f in (784, 988, 1175)] + [tone(1568, .3, .2, 7)])
    out = np.zeros(max(len(hit), len(notes)) + int(.15 * R), np.float32)
    out[:len(hit)] += hit
    out[:len(notes)] += notes
    return out


_SFX = {}


def whoosh(sec=.42, vol=.2, low=250, high=3200):
    """Our own swipe sound: noise through a filter that opens and closes (made here, nothing copied)."""
    key = (sec, vol, low, high)
    if key not in _SFX:
        n = int(sec * R)
        noise = np.random.default_rng(7).standard_normal(n).astype(np.float32)
        t = np.linspace(0, 1, n)
        bell = np.sin(np.pi * t) ** 2
        cut = low + (high - low) * bell
        a = 1 - np.exp(-2 * math.pi * cut / R)
        out, y = np.empty(n, np.float32), 0.0
        for k in range(n):
            y += a[k] * (noise[k] - y)
            out[k] = y
        out *= bell / (np.abs(out).max() + 1e-6) * vol
        _SFX[key] = out
    return _SFX[key]


def impact():
    """A soft low hit with a bright ping for the answer reveal."""
    return tone(58, .7, .42, 5) + np.concatenate([tone(116, .35, .18, 9), silence(.35)])


def heartbeat():
    """Lub-dub under the countdown tick: the tension the quiz channels build while you think."""
    lub, dub = tone(52, .16, .3, 22), tone(46, .16, .22, 24)
    return np.concatenate([lub, silence(.08), dub, silence(1 - .4)])


def over(sound, sfx, at=0):
    """sfx laid over the start of sound (the length stays the same)."""
    out = sound.copy()
    k = min(len(out) - at, len(sfx))
    if k > 0:
        out[at:at + k] += sfx[:k]
    return out


CHORDS = ((261.63, 329.63, 392.0), (196.0, 246.94, 293.66), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63))   # C G Am F


def bed(samples, seed=0, bpm=96):
    """Our own light, hopeful background music (made here, nothing copied): a soft pad over C-G-Am-F and a quiet
    plucked arpeggio. Level about -26 dB under the voice."""
    rng = np.random.default_rng(abs(hash(str(seed))) % 2 ** 32)
    out = np.zeros(samples + R * 3, np.float32)
    bar = 4 * 60 / bpm
    t_bar = np.arange(int(bar * R)) / R
    env = np.minimum(1, t_bar / .8) * np.minimum(1, (bar - t_bar) / .8)
    note = 60 / bpm / 2
    t_note = np.arange(int(note * R * 2)) / R
    pluck_env = np.exp(-6 * t_note)
    start, k = 0, int(rng.integers(0, 4))
    while start < samples:
        chord = CHORDS[k % 4]
        pad = sum(np.sin(2 * math.pi * f * t_bar) + .3 * np.sin(2 * math.pi * f * 2 * t_bar) for f in chord) / 6
        seg = out[start:start + len(pad)]
        seg += (pad * env * .5)[:len(seg)]
        for j in range(8):
            f = chord[(0, 1, 2, 1)[j % 4]] * 2
            p0 = start + int(j * note * R)
            tone_ = np.sin(2 * math.pi * f * t_note) * pluck_env * .35
            seg2 = out[p0:p0 + len(tone_)]
            seg2 += tone_[:len(seg2)]
        start += len(pad)
        k += 1
    return out[:samples] * .09


# ---------------- one video ----------------
SWARA_PACE = -16          # 22 Dec: no longer used by the quiz (owner wants only Sarvam Simran); kept for other tools
SWARA_PITCH = "+3Hz"


SARVAM_SPEAKER = "simran"  # owner (20 Dec): "sarvam chunno ... Simran wali le lo" — Sarvam bulbul:v3


def quiz_voices(cache_dir, lines, log=print):
    """Always the owner's Sarvam Simran voice. 22 Dec: Sarvam ran out of credit (HTTP 402) and the quiz silently
    used the Microsoft Swara voice; the owner heard an AI voice on YouTube ("jab Maine tumhen bataya tha ki mujhe
    yah voice pasand hai to use video mein voice kyon nahin hai"). Now no Sarvam means no video: the error names
    the cause and the video is left out (review.md says why), never made in another voice."""
    speaker = (os.environ.get("QUIZ_VOICE") or SARVAM_SPEAKER).strip().lower()
    # 22 Dec, owner: his brother, who runs the channel with him, gives a second Sarvam key (SARVAM_API_KEY_2): the
    # same Simran voice, used only when the first key's credit is used up
    keys_ = [k for k in dict.fromkeys([(os.environ.get("SARVAM_API_KEY") or "").strip(),
                                       (os.environ.get("SARVAM_API_KEY_2") or "").strip()]) if k]
    if not keys_:
        raise RuntimeError("आवाज़: SARVAM_API_KEY नहीं है, Simran की आवाज़ के बिना वीडियो नहीं बनेगी")
    first, last = os.environ.get("SARVAM_API_KEY"), None
    try:
        for n, key in enumerate(keys_, 1):
            os.environ["SARVAM_API_KEY"] = key
            try:
                return media.make_voices(os.path.join(cache_dir, "voice", "sarvam"), lines, speaker=speaker, log=log)
            except RuntimeError as e:
                if "SARVAM_UNAVAILABLE" not in str(e):
                    raise
                last = e
                log(f"Sarvam key {n}: {e}" + (", next key" if n < len(keys_) else ""))
    finally:
        if first is None:
            os.environ.pop("SARVAM_API_KEY", None)
        else:
            os.environ["SARVAM_API_KEY"] = first
    raise RuntimeError(f"आवाज़: Sarvam नहीं चला ({last}; 402 = क्रेडिट ख़त्म), Simran के बिना वीडियो नहीं बनेगी") from last


# ---------------- checks before a video goes out (owner, 21 Dec: "voice khrab ho ya background ya kuch aur sab
# check karo") ----------------
def voice_problems(spoken, vf):
    """Spoken lines whose sound does not fit their words: cut short or empty (TTS hiccup), or far too long (stuck)."""
    bad = []
    for k, (line, (path, _)) in enumerate(zip(spoken, vf)):
        chars = len(re.sub(r"\s+", "", line["text"]))
        try:
            sec = len(read_wav(path)) / R
        except Exception:  # noqa: BLE001 — an unreadable file is a broken line
            sec = 0.0
        if sec < .25 + chars / 45 or sec > 2.5 + chars / 4:
            bad.append((k, round(sec, 1), line["text"][:50]))
    return bad


def dropped_signs(text):
    """Characters of on-screen text that no font draws (they would silently vanish, like the minus did)."""
    from render import runs
    kept = "".join(r for _, r in runs(text))
    return sorted({ch for ch in text if ch not in kept and not ch.isspace() and ord(ch) < 0x1F000
                   and not 0x2600 <= ord(ch) <= 0x27BF and not 0xFE00 <= ord(ch) <= 0xFE0F})


def screen_problems(questions):
    """Soft problems of what the video shows: no topic photo at all, signs that would not be drawn."""
    out = []
    if not any(q.get("picture") for q in questions):
        out.append("background photo नहीं बनी (सादा डिज़ाइन)")
    texts = [q.get("q", "") for q in questions] + [o for q in questions for o in q.get("options", [])]
    texts += [q.get("explain", "") or "" for q in questions] + [f for q in questions for f in q.get("lesson") or []]
    signs = sorted({ch for t in texts for ch in dropped_signs(t)})
    if signs:
        out.append("ये निशान स्क्रीन पर नहीं दिखेंगे: " + " ".join(signs))
    return out


def make(kind, questions, out_mp4, cache_dir, date_text, voices=None, log=print, seed=""):
    """questions of one subject (Short) or mixed (long). Returns seconds."""
    subject = questions[0]["subject"] if len({q["subject"] for q in questions}) == 1 else "mix"
    title_subject = mcq_bank.SUBJECTS[subject][0]
    spoken = lines_for(questions, kind, title_subject, seed)
    vf = (voices or (lambda ls: quiz_voices(cache_dir, ls, log)))(spoken)
    bad = voice_problems(spoken, vf)
    if bad and not voices:                     # once more: the broken lines' cached sound is made again
        log(f"{os.path.basename(out_mp4)}: voice of {len(bad)} line(s) looks broken, made again")
        for k, _, _ in bad:
            try:
                os.remove(vf[k][0])
            except OSError:
                pass
        vf = quiz_voices(cache_dir, spoken, log)
        bad = voice_problems(spoken, vf)
    if bad:                                    # a video with a broken voice never goes out
        raise RuntimeError("आवाज़ ख़राब: " + "; ".join(f"लाइन {k + 1} ({sec} s): {t}" for k, sec, t in bad[:3]))
    LAST["qa"] = screen_problems(questions)
    tmp = tempfile.mkdtemp(prefix="quiz_")
    shots, audio, talk = [], [], []
    moving = {}                                # clip path -> its ready background frames

    def shot(img, sec, sound, voice=True, fx=None, into=None, ring=None, clip=None):
        """fx: "in"/"out" (slow Ken Burns zoom on the picture), "pop" (answer punch-in with a flash);
        into: "swipe" (push in from the right, with a whoosh) or "fade"; ring: (kind, left, total) for the timer."""
        p = os.path.join(tmp, f"{len(shots):04d}.png")
        img.save(p)
        bg = _BG.pop("last", None)
        bg_path = None
        if bg is not None and (fx in ("in", "out") or clip):
            bg_path = p[:-4] + "-bg.png"
            bg.save(bg_path)
            if clip and clip not in moving:
                moving[clip] = clip_frames(clip, os.path.join(tmp, f"clip-{len(moving)}"), *bg.size)
        if into == "swipe":
            sound = over(sound, whoosh())
        elif into == "fade":
            sound = over(sound, whoosh(.5, .09, 200, 1400))
        if fx == "pop":
            sound = over(sound, impact())
        shots.append((p, sec, fx, into, ring, bg_path, (moving.get(clip) or [], sum(s[1] for s in shots))))
        audio.append(sound)
        talk.append(np.full(len(sound), 1.0 if voice else 0.0, np.float32))

    pos = [0]

    def voiced(pad=0.5):                       # the spoken lines are used in the order lines_for wrote them
        a = read_wav(vf[pos[0]][0])
        pos[0] += 1
        return np.concatenate([a, silence(pad)])

    topics = {q.get("topic") for q in questions}
    one_topic = questions[0].get("topic") if len(topics) == 1 and subject != "ca" else None
    cover_picture = questions[0].get("picture")
    intro = voiced(0.4)
    news_one = subject == "ca" and len(questions) == 1
    h = hook_of(questions[0], kind) if (one_topic or news_one) else None
    heading = "आज की बड़ी ख़बर" if news_one else "क्या आप जानते हैं?" if h and h.get("a") else None
    if questions[0].get("rapid"):
        return rapid_make(questions, kind, subject, date_text, out_mp4, vf, intro, voiced, shot, shots, audio, talk,
                          tmp, seed, log, spoken, pos)
    shot(title_card(kind, subject, len(questions), date_text, topic=one_topic or (questions[0].get("category") if news_one else None),
                    picture=cover_picture, hook=h["q"] if h else None, heading=heading,
                    special=special_card(questions, date_text)), len(intro) / R,
         intro, fx="in")
    shown_picture = None
    for i, q in enumerate(questions):
        if q.get("picture") and q["picture"] != shown_picture and not (i == 0 and one_topic):
            sound = news_sting() if q["subject"] == "ca" else np.concatenate([tone(523, .2, .2, 9), tone(784, .35, .2, 6)])
            sound = np.concatenate([sound, silence(max(0.0, 1.4 - len(sound) / R))])
            shot(picture_card(kind, q, i + 1, len(questions), date_text), len(sound) / R, sound, voice=False,
                 fx="in", into="swipe")
        shown_picture = q.get("picture") or shown_picture
        m = len(lesson_of(q, kind))
        for j, (_, card_text, simple, label) in enumerate(lesson_steps(q, kind), 1):   # first the knowledge
            a = voiced(0.7)
            if j == 1 or label:
                a = np.concatenate([tone(660, .16, .16, 8), tone(990, .3, .16, 5), a])
            shot(lesson_frame(kind, q, card_text, j, m, easy=simple, label=label), len(a) / R, a,
                 fx="in" if j % 2 else "out", into="swipe" if j == 1 else "fade")
        a = voiced(0.3)
        if q["subject"] == "ca" and not q.get("picture"):
            a = np.concatenate([news_sting(), a])
        shot(question_frame(kind, q, i + 1, len(questions), "ask", date_text=date_text), len(a) / R, a,
             fx="out", into="swipe")
        t = think_time(kind, q["subject"])
        for left in range(t, 0, -1):
            tick = np.concatenate([tone(1100 if left > 3 else 1500, .09, .22, 30), silence(.91)]) + heartbeat()
            shot(question_frame(kind, q, i + 1, len(questions), "timer", left, t, date_text=date_text), 1.0, tick,
                 voice=False, ring=(kind, left, t))
        a = np.concatenate([tone(880, .18, .28, 10), tone(1320, .35, .25, 6), voiced(0.9)])
        shot(question_frame(kind, q, i + 1, len(questions), "answer", date_text=date_text), len(a) / R, a, fx="pop")
    if kind == "long" and questions[-1].get("homework"):     # the unsolved question: options only, no answer
        a = np.concatenate([tone(660, .16, .16, 8), tone(990, .3, .16, 5), voiced(1.5)])
        shot(homework_frame(kind, questions[-1]["homework"], date_text), len(a) / R, a, fx="in", into="swipe")
    outro = voiced(1.2)
    assert pos[0] == len(spoken), "spoken lines and frames out of step"
    shot(title_card(kind, subject, len(questions), date_text, outro=True, picture=cover_picture), len(outro) / R, outro,
         fx="out", into="fade")
    if kind == "short" and sum(s_[1] for s_ in shots) > TOPIC_SHORT_MAX:
        smaller = shorter(questions)
        if smaller:                            # a Short is at most 3 minutes: one fact (then one question) less
            log(f"{os.path.basename(out_mp4)}: {sum(s_[1] for s_ in shots):.0f} s is too long for this Short, shorter")
            shutil.rmtree(tmp, ignore_errors=True)
            return make(kind, smaller, out_mp4, cache_dir, date_text, voices=voices, log=log, seed=seed)
    LAST["questions"] = questions            # what the video really shows (the description lists these)
    return render(shots, audio, talk, tmp, seed, out_mp4, questions, log)


LAST = {}


def shorter(questions):
    """The same Short with one lesson fact less (down to 1), else one question less (down to 2), else no lesson,
    else one question less; None at the end. 22 Dec: keeping 2 facts left the Maths Short with 1 question."""
    qs = [dict(q) for q in questions]
    q = max(qs, key=lambda q: len(lesson_of(q, "short")))
    facts = lesson_of(q, "short")
    if len(facts) > 1:
        q["lesson"] = facts[:-1]
        return qs
    if len(qs) > 2:
        return qs[:-1]
    if facts:
        q["lesson"] = []
        return qs
    return qs[:-1] if len(qs) > 1 else None


RAPID_MAX = 176.0                        # a Short is at most 3 minutes; final_check allows 179.5
TOPIC_SHORT_MAX = 59.0                   # 21 Dec: the topic Short in under a minute (the winners run 20-35 s).
# 22 Dec: the news Short too. On 21 Dec the 4-news Short (147 s) got 11 views, the 52 s "Top 8" Short 461; the
# winners' median is 54 s. So the news Short keeps as many stories as fit in a minute.


def rapid_make(questions, kind, subject, date_text, out_mp4, vf, intro, voiced, shot, shots, audio, talk, tmp, seed,
               log, spoken, pos):
    """Top 30: each question on screen for RAPID_THINK seconds with a tick, then the answer turns green while Swara
    says it. If the voice makes it too long for a Short, 2 seconds per question, then fewer questions (the list is
    shortened in place, so the title and the description count the questions really shown)."""
    answers = [read_wav(p) for p, _ in vf[1:1 + len(questions)]]
    outro_len = len(read_wav(vf[-1][0])) / R + 1.2
    ding = np.concatenate([tone(880, .14, .25, 10), tone(1320, .22, .2, 6)])
    per = [len(a) / R + len(ding) / R + .35 for a in answers]
    think = RAPID_THINK
    total = lambda k, th: len(intro) / R + sum(per[:k]) + k * th + outro_len
    if total(len(questions), think) > TOPIC_SHORT_MAX:
        think = 2
    keep = len(questions)
    while keep > 5 and total(keep, think) > TOPIC_SHORT_MAX:
        keep -= 1
    del questions[keep:]
    # 23 Dec, side-by-side with the winning Short: their first second is the question, ours was a title card.
    # Now question 1 is on screen from the first frame while the short intro is said.
    # 24 Dec: with the timer on it, "2" stood still for the 6 s of the intro; the countdown starts after it
    shot(question_frame(kind, questions[0], 1, keep, "ask", date_text=date_text), len(intro) / R,
         intro, fx="in", clip=questions[0].get("clip"))
    for i, q in enumerate(questions):
        for left in range(think, 0, -1):
            tick = np.concatenate([tone(1100 if left > 1 else 1500, .09, .22, 30), silence(.91)])
            shot(question_frame(kind, q, i + 1, keep, "timer", left, think, date_text=date_text), 1.0, tick, voice=False,
                 into="swipe" if left == think and i else None, ring=(kind, left, think), clip=None if i else q.get("clip"))
        a = np.concatenate([ding, answers[i], silence(.35)])
        shot(question_frame(kind, q, i + 1, keep, "answer", date_text=date_text), len(a) / R, a, fx="pop")
    outro = np.concatenate([read_wav(vf[-1][0]), silence(1.2)])
    shot(title_card(kind, subject, keep, date_text, outro=True, picture=questions[0].get("picture")), len(outro) / R, outro,
         fx="out", into="fade")
    return render(shots, audio, talk, tmp, seed, out_mp4, questions, log)


FPS = int(os.environ.get("QUIZ_FPS") or 30)
MOVE = .06          # Ken Burns: a whole frame zooms 6 % over a shot ...
MOVE_BG = .12       # ... a picture behind still cards and text, 12 %
TRANS = .3          # swipe / fade length (seconds)
POP = .3            # answer punch-in length


def ease(t):
    return t * t * (3 - 2 * t)


def zoomed(img, scale, dx=0.0, dy=0.0):
    """img zoomed by scale about its centre, shifted by dx, dy (fractions of the free margin); sub-pixel smooth."""
    if scale <= 1.0005 and not dx and not dy:
        return img
    W, H = img.size
    a = 1 / scale
    mx, my = W * (1 - a) / 2, H * (1 - a) / 2
    x0, y0 = mx * (1 + dx), my * (1 + dy)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + W * a, y0 + H * a))   # 2× faster than a transform


CLIP_FPS = 12.8       # a 16 fps clip a little slower, forward then back, so it fills any length without a jump


def clip_frames(clip, folder, W, H):
    """The moving clip behind question 1 as ready background frames: the same soft blur and shade as the photo it was
    made from (background()), so the text stays as easy to read. [] = the photo stays still."""
    made = []
    try:
        os.makedirs(folder, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, os.path.join(folder, "raw-%03d.jpg")], check=True)
        for n, raw in enumerate(sorted(f for f in os.listdir(folder) if f.startswith("raw-"))):
            background(W, H, NAVY[0], os.path.join(folder, raw)).save(os.path.join(folder, f"{n:03d}.jpg"), quality=92)
            made.append(os.path.join(folder, f"{n:03d}.jpg"))
    except Exception as exc:  # noqa: BLE001 — a video never fails because of its clip
        print(f"moving background not used ({type(exc).__name__})", flush=True)
        made = []
    _BG.pop("last", None)
    return made


_SHOT = {}          # per process: the shot being drawn (its picture, background layer and mask)


def _load(shot, k):
    if _SHOT.get("k") != k:
        p, sec, fx, into, ring, bg_path = shot[:6]
        base = Image.open(p).convert("RGB")
        layer = None
        if bg_path:                   # zoom the picture behind; the cards and text (whatever differs from it) stay
            from PIL import ImageFilter
            bg = Image.open(bg_path).convert("RGB")
            diff = np.abs(np.asarray(base, np.int16) - np.asarray(bg, np.int16)).max(axis=2) > 0
            layer = (bg, Image.fromarray((diff * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(3)))
        _SHOT.clear()
        _SHOT.update(k=k, base=base, layer=layer)
    return _SHOT["base"], _SHOT["layer"]


def frame_at(shot, k, f, n, last=None):
    """Frame f (of n) of shot number k; last: the previous shot's last frame (for a swipe or fade)."""
    p, sec, fx, into, ring, bg_path = shot[:6]
    base, layer = _load(shot, k)
    W, H = base.size
    drift = ((-.5, -.3), (.5, -.3), (-.4, .4), (.4, .4))[k % 4]       # each shot drifts its own way
    t = f / FPS
    u = f / max(1, n - 1)

    clip, since = shot[6] if len(shot) > 6 and layer is not None else ([], 0)
    if clip:                                   # real motion behind the still cards and text
        i = int((since + t) * CLIP_FPS) % max(1, 2 * len(clip) - 2)
        layer = (Image.open(clip[i if i < len(clip) else 2 * len(clip) - 2 - i]).convert("RGB"), layer[1])

    def move(img, scale, dx, dy):
        if layer is None:
            return zoomed(img, 1 + (scale - 1) * MOVE / MOVE_BG, dx, dy)
        return Image.composite(img, zoomed(layer[0], scale, dx, dy), layer[1])

    img = base
    if ring:
        img = base.copy()
        kind, left, total = ring
        timer_ring(ImageDraw.Draw(img), kind, left, (left - min(t, 1.0)) / total)
    if clip and fx not in ("in", "out"):
        img = move(img, 1 + MOVE_BG * .5, 0, 0)
    if fx == "in":
        img = move(img, 1 + MOVE_BG * ease(u), drift[0] * ease(u), drift[1] * ease(u))
    elif fx == "out":
        img = move(img, 1 + MOVE_BG * (1 - ease(u)), drift[0] * (1 - ease(u)), drift[1] * (1 - ease(u)))
    elif fx == "pop" and t < POP:
        v = 1 - (1 - t / POP) ** 3
        img = zoomed(img, 1 + .05 * (1 - v))
        if t < .15:                                                    # a quick light flash
            img = Image.blend(img, Image.new("RGB", (W, H), WHITE), .35 * (1 - t / .15))
    if into and last is not None and t < TRANS:
        v = ease(t / TRANS)
        if into == "swipe":
            frame = Image.new("RGB", (W, H))
            off = int(round(W * v))
            frame.paste(last, (-off, 0))
            frame.paste(img, (W - off, 0))
            img = frame
        else:
            img = Image.blend(last, img, v)
    return img


def still(shot, f):
    """True when frame f of the shot is the shot's plain picture (nothing moves): sent once, repeated."""
    p, sec, fx, into, ring, bg_path = shot[:6]
    t = f / FPS
    return not ring and fx not in ("in", "out") and not (fx == "pop" and t < POP) and not (into and t < TRANS)


_JOB = {}


def _chunk(job):
    """Frames f0..f1 of shot k as [(repeat, rgb bytes)]; runs in a worker process."""
    k, f0, f1 = job
    shots, counts = _JOB["shots"], _JOB["counts"]
    last = None
    if shots[k][3] and k and f0 < TRANS * FPS:
        last = frame_at(shots[k - 1], k - 1, counts[k - 1] - 1, counts[k - 1])
        _SHOT.clear()
    out = []
    for f in range(f0, f1):
        if out and still(shots[k], f) and still(shots[k], f - 1) and f > f0:
            out[-1][0] += 1
            continue
        out.append([1, frame_at(shots[k], k, f, counts[k], last).tobytes()])
    return out


def render(shots, audio, talk, tmp, seed, out_mp4, questions, log):
    mix = np.concatenate(audio)
    duck = np.convolve(np.concatenate(talk), np.ones(R // 4) / (R // 4), "same")   # music softer under the voice
    mix = mix + bed(len(mix), seed) * (1 - .55 * duck)
    wav = os.path.join(tmp, "a.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((np.clip(mix, -1, 1) * 32000).astype(np.int16).tobytes())
    W, H = Image.open(shots[0][0]).size
    counts, start = [], 0.0                  # the frame count follows the sound, with no drift
    for sh in shots:
        counts.append(round((start + sh[1]) * FPS) - round(start * FPS))
        start += sh[1]
    jobs = [(k, f, min(f + 12, n)) for k, n in enumerate(counts) for f in range(0, n, 12)]
    # every frame is made here (zoom, swipe, smooth timer), a few processes at once, and piped to ffmpeg
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", wav, "-vf", "format=yuv420p", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "21", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", out_mp4],
                           stdin=subprocess.PIPE)
    _JOB.update(shots=shots, counts=counts)
    import multiprocessing as mp
    workers = max(1, min(3, (os.cpu_count() or 2) - 1))
    try:
        with mp.get_context("fork").Pool(workers) as pool:
            for part in pool.imap(_chunk, jobs, chunksize=1):
                for repeat, data in part:
                    for _ in range(repeat):
                        enc.stdin.write(data)
        enc.stdin.close()
    except BrokenPipeError:
        pass
    finally:
        _JOB.clear()
    if enc.wait():
        raise subprocess.CalledProcessError(enc.returncode, "ffmpeg")
    seconds = len(mix) / R
    log(f"{os.path.basename(out_mp4)}: {len(questions)} questions, {seconds:.0f} s")
    return seconds
