"""Daily Hindi Rashifal for the Sanatan gallery: one Short a day (मेष से मीन, सभी 12 राशियाँ + जन्मदिन),
with the real panchang (computed, never invented), a rotating opening, and the pravachan card style."""
from datetime import date
import math
import os
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import panchang
import writer

SIGNS = panchang.SIGNS
MONTHS = panchang.MONTHS
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
SYMBOL_FONT = "/usr/share/fonts/truetype/noto/NotoSansSymbols-Bold.ttf"  # ♈–♓ (fonts-noto-core)
SYMBOLS = dict(zip(SIGNS, "♈♉♊♋♌♍♎♏♐♑♒♓"))
PREFIX = "दैनिक राशिफल "
BIRTHDAY = "जन्मदिन"
DO, DONT = "करें", "न करें"
PARTS = (("short", SIGNS, "मेष से मीन तक"),)   # owner: one Short with all twelve signs, 90–120 seconds
NUMBER = ("एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस "
          "तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस").split()
HOUSE = ["अपने आप और आत्मविश्वास", "धन और वाणी", "साहस और भाई-बहन", "घर और परिवार", "बुद्धि और रचनात्मकता",
         "कामकाज और दिनचर्या", "साथी और साझेदारी", "बदलाव और धैर्य", "भाग्य और धर्म", "कर्म और करियर",
         "लाभ और मित्र", "खर्च और विश्राम"]
# Safe, free, simple observances only (card text, spoken text). The AI may choose, never invent.
UPAY = {
    "सुबह सूर्य देव को जल": "सुबह सूर्य देव को जल चढ़ाइए",
    "शिवलिंग पर जल": "शिवलिंग पर जल चढ़ाइए",
    "ॐ नमः शिवाय — 11 बार": "ॐ नमः शिवाय, ग्यारह बार बोलिए",
    "माता-पिता का आशीर्वाद": "घर से निकलते समय, माता-पिता का आशीर्वाद लीजिए",
    "गाय को हरा चारा": "गाय को हरा चारा खिलाइए",
    "हनुमान चालीसा का पाठ": "हनुमान चालीसा का पाठ कीजिए",
    "गणेश जी को दूर्वा": "गणेश जी को दूर्वा चढ़ाइए",
    "पीपल के नीचे दीपक": "शाम को पीपल के नीचे दीपक जलाइए",
    "ज़रूरतमंद को भोजन": "किसी ज़रूरतमंद को भोजन कराइए",
    "पक्षियों को दाना-पानी": "पक्षियों के लिए दाना-पानी रखिए",
    "तुलसी को जल": "तुलसी को जल चढ़ाइए",
    "ॐ नमो भगवते वासुदेवाय": "ॐ नमो भगवते वासुदेवाय, ग्यारह बार बोलिए",
    "चींटियों को आटा": "चींटियों को आटा डालिए",
    "घी का दीपक": "शाम को घी का दीपक जलाइए",
    # Master prompt 5.0, module 21: simple, safe, voluntary habits
    "क्रोध पर नियंत्रण": "आज क्रोध पर नियंत्रण रखिए",
    "परिवार के साथ समय": "शाम को परिवार के साथ समय बिताइए",
    "अपनी गलतियों पर विचार": "रात को शांत मन से अपनी गलतियों पर विचार कीजिए",
    "पाँच मिनट ध्यान-प्रार्थना": "सुबह पाँच मिनट ध्यान और प्रार्थना कीजिए",
    "पशु को पानी": "किसी पशु को पानी पिलाइए",
}
RANG = {"लाल": "#e53935", "सफ़ेद": "#f5f5f5", "हरा": "#43a047", "पीला": "#fdd835", "नीला": "#1e88e5", "केसरिया": "#fb8c00",
        "गुलाबी": "#ec407a", "सुनहरा": "#ffb300", "चाँदी जैसा सफ़ेद": "#cfd8dc", "बैंगनी": "#8e24aa", "आसमानी": "#4fc3f7",
        "क्रीम": "#fff3d6", "भूरा": "#8d6e63", "नारंगी": "#ff7043"}
COLORS = dict(zip(SIGNS, (("#4a0e0e", "#b23a1e"), ("#0e3a2a", "#2e7d5b"), ("#0d2f45", "#1f7a8c"), ("#1b2440", "#4a5f9a"),
                          ("#4a2a00", "#c77800"), ("#13301a", "#3f7f3a"), ("#2a1a4a", "#8e5bb5"), ("#3a0a1a", "#9c2742"),
                          ("#3a2200", "#b8741a"), ("#10202a", "#3e6273"), ("#0a2440", "#2f78b8"), ("#0a3038", "#2a8f8a"))))
COLORS.update(hook=("#3a0d4a", "#c0392b"), panchang=("#1d1a3a", "#7a4b10"), birthday=("#3a1030", "#b0467a"), end=("#2a0d3a", "#6a1b4d"))
FORBIDDEN = ("रत्न", "नग ", "पुखराज", "नीलम", "डर", "भय", "अशुभ", "दुर्घटना", "मृत्यु", "बीमारी", "रोग", "दवा", "इलाज",
             "निवेश", "शेयर", "लॉटरी", "कर्ज़", "कर्ज", "मुकदमा", "पक्का", "गारंटी", "निश्चित")
FORBIDDEN += ("ज़रूर मिलेगा", "जरूर मिलेगा", "निश्चय ही", "बीमार", "ऑपरेशन", "धन वर्षा", "करोड़", "लाखों", "दुर्भाग्य", "संकट")
TOPICS = ("नौकरी", "व्यवसाय", "धन", "शिक्षा", "प्रेम", "विवाह", "परिवार", "सेहत", "नए अवसर", "व्यक्तिगत विकास")
SLOTS = dict(hook=4.0, sign=8.5, birthday=6.0, end=8.0)   # owner: 4 + 12×8.5 + 6 + 8 = 120 s
SOFT = ("सकता", "सकती", "सकते", "संभव", "संभावना", "योग", "शायद", "मुमकिन")   # possibility, never a promise
TONES = ("उत्साह", "अपनापन", "गंभीरता")       # the voice's mood per sign (bhakti_voice.TONE)
BIRTHDAY_THEMES = ("नए जीवन वर्ष की शुरुआत", "अधूरे सपनों को पूरा करने का संकल्प", "आर्थिक अनुशासन", "करियर में नए लक्ष्य",
                   "प्रेम और पारिवारिक खुशहाली", "आत्मविश्वास", "मानसिक शांति", "भगवान से मंगलकामना")
BIRTHDAY_LINES = ("नया साल नई उम्मीदें लेकर आए।", "अधूरे सपने पूरे करने का संकल्प लीजिए।", "इस साल बचत की अच्छी आदत डालिए।",
                  "करियर में नए लक्ष्य तय कीजिए।", "परिवार में प्रेम और खुशियाँ बढ़ें।", "खुद पर भरोसा रखिए, आगे बढ़िए।",
                  "मन शांत रहे, जीवन मधुर बने।", "ईश्वर आपको सदा सुखी रखें।")
BIRTHDAY_OPEN = "आज आपका जन्मदिन है?"
BIRTHDAY_WISH = "जन्मदिन की हार्दिक शुभकामनाएँ।"
CLOSES = ("ईश्वर आपके जीवन में सुख और शांति बनाए रखें। अपनी राशि कमेंट में बताएँ, और रोज़ के राशिफल के लिए भक्ति और भाग्य से जुड़ें।",
          "आपका दिन मंगलमय हो। अपनी राशि कमेंट में लिखिए, और कल फिर भक्ति और भाग्य पर मिलिए।",
          "प्रभु की कृपा आप पर बनी रहे। कमेंट में अपनी राशि बताइए, और रोज़ का राशिफल भक्ति और भाग्य पर देखिए।")

FOOTER = ("सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है", "परंपरा पर आधारित, मनोरंजन हेतु — पंचांग: दिल्ली सूर्योदय, लाहिड़ी")

def _hindi(value, low, high):
    return (isinstance(value, str) and low <= len(value.split()) <= high and any("ऀ" <= ch <= "ॿ" for ch in value)
            and not re.search(r"[A-Za-z0-9]", value) and not any(w in value for w in FORBIDDEN))

VANI_WORDS = (8, 17)   # sign slots follow the voice (7–10.5 s), so the exact count no longer matters
_GEMINI_DOWN = False   # set once Gemini is out for this run, so later calls go straight to the backup
CALLS = []             # [(writer, raw reply)] for this run: saved by the workflow, never asked again

def _keep(who, raw):
    CALLS.append((who, raw))
    path = os.environ.get("RASHIFAL_RAW")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"===== {who} =====\n{raw}\n\n")
        except OSError:
            pass

def _ask(prompt):
    """One AI call: Gemini (one request, no search); if its quota is used up, Cloudflare once; Sarvam last.
    No waiting loops — every call spends the free daily quota."""
    global _GEMINI_DOWN
    key = os.environ.get("GEMINI_API_KEY")
    if key and not _GEMINI_DOWN:
        for attempt in (1, 2):
            try:
                raw, model = writer.gemini_plain(prompt, key)
                _keep(f"Gemini {model}", raw)
                print(f"Rashifal written by Gemini ({model})", flush=True)
                return _json_rashi(raw)
            except ValueError:
                raise
            except (RuntimeError, OSError) as exc:
                busy = " 503" in str(exc) or "503" == str(getattr(exc, "code", ""))
                if attempt == 1 and busy:               # overloaded, not out of quota: one short wait
                    print("Gemini busy (503); one retry in 45 s", flush=True)
                    import time
                    time.sleep(45)
                    continue
                _GEMINI_DOWN = True
                print(f"Gemini unavailable ({str(exc)[:80]}); using the backup writer", flush=True)
                break
    if os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):   # free backup before the paid Sarvam
        try:
            raw, model = writer.cloudflare(prompt, os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"])
            _keep(f"Cloudflare {model}", raw)
            print(f"Rashifal written by Cloudflare Workers AI ({model})", flush=True)
            return _json_rashi(raw)
        except RuntimeError as exc:
            print(f"Cloudflare backup failed ({str(exc)[:120]}); trying Sarvam", flush=True)
    raw, _ = writer.sarvam(prompt, os.environ["SARVAM_API_KEY"])
    _keep("Sarvam", raw)
    return _json_rashi(raw)

def _json_rashi(text):
    """The JSON object holding the readings, even with extra text or ``` fences around it."""
    import json
    text = re.sub(r"<think>.*?</think>|```(?:json)?", "", text or "", flags=re.S)
    dec = json.JSONDecoder()
    for variant in (text, re.sub(r",\s*([}\]])", r"\1", text)):
        for m in re.finditer(r"\{", variant):
            try:
                obj, _ = dec.raw_decode(variant, m.start())
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and "rashi" in obj:
                return obj
            if isinstance(obj, dict) and obj and set(obj) <= set(SIGNS):     # a repair reply without the outer "rashi"
                return {"rashi": obj}
    raise ValueError("AI reply had no rashi JSON")

EXAMPLE_FILE = Path(__file__).with_name("assets") / "rashifal-example.json"

def example():
    """The owner-approved style example (a full day written by hand), attached to every writer prompt."""
    import json
    try:
        return json.loads(EXAMPLE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

def _words(x):
    return set(re.sub(r"[^\u0900-\u097F ]", " ", x).split())

def _check(data, previous=None):
    """12 independent readings (owner's master prompt): each 15–19 words with a hope, a caution and a tip; varied
    topics, colours, numbers and upay; nothing repeated from yesterday; no guarantee, fear or illness talk."""
    values = data.get("rashi")
    if not isinstance(values, dict) or set(values) != set(SIGNS):
        raise ValueError("Daily horoscope must include each of the twelve signs")
    for sign in SIGNS:
        v = values[sign]
        if not isinstance(v, dict):
            raise ValueError("Invalid reading for " + sign)
        sentences = [x for x in re.split(r"[।!?]", str(v.get("vani", ""))) if x.strip()]
        if not _hindi(v.get("vani"), *VANI_WORDS) or not 1 <= len(sentences) <= 3:
            raise ValueError(f"{sign}: reading must be one to three Hindi sentences of {VANI_WORDS[0]}–{VANI_WORDS[1]} words")
        if not _hindi(v.get("line"), 3, 8) or v.get("upay") not in UPAY or v.get("rang") not in RANG:
            raise ValueError("Invalid card line, upay or colour for " + sign)
        if v.get("topic") not in TOPICS or str(v.get("ank")) not in tuple("123456789"):
            raise ValueError("Invalid topic or lucky number for " + sign)
        if previous and sign in previous:
            for text in (previous[sign] if isinstance(previous[sign], list) else [previous[sign]]):
                old = _words(text)
                if old and len(_words(v["vani"]) & old) / max(len(old), 1) >= .6:
                    raise ValueError(f"{sign}: too close to yesterday's reading or the style example")
    if len({values[x]["vani"].strip() for x in SIGNS}) < 12:
        raise ValueError("Every sign needs its own reading")
    topics = [values[x]["topic"] for x in SIGNS]
    if len(set(topics)) < 6 or max(topics.count(t) for t in topics) > 2:
        raise ValueError("Use at least six different topics, none more than twice")
    if len({values[x]["rang"] for x in SIGNS}) < 10 or len({str(values[x]["ank"]) for x in SIGNS}) < 6 or len({values[x]["upay"] for x in SIGNS}) < 8:
        raise ValueError("Colours, numbers and upay must vary across the signs")
    soft = sum(any(m in values[x]["vani"] for m in SOFT) for x in SIGNS)
    if soft < 9:
        raise ValueError("Readings sound like promises: use soft words like 'सकता है' or 'संभव' in most of them")
    if sum("से बचें" in values[x]["vani"] for x in SIGNS) > 5:
        raise ValueError("Too many readings in the same 'से बचें' pattern; vary the sentences")
    hook = data.get("hook")
    hook = hook if _hindi(hook, 4, 9) else None
    close = data.get("close")
    close = close if _hindi(close, 8, 20) and "भक्ति और भाग्य" in close else None
    birthday = data.get("birthday")
    old = (previous or {}).get(BIRTHDAY) or []
    old = old if isinstance(old, list) else [old]
    if not _hindi(birthday, 4, 8) or any(_words(birthday) == _words(o) for o in old):
        birthday = None
    return values, hook, close, birthday

def _end(x):
    return x.strip().rstrip("।.!?") + "।"

def opening(p, part=0):
    """The first 3 seconds (owner: "pehle teen second mein aakarshak aur sachcha hook"): one short line built only
    from today's computed panchang — a parv, the moon's company, or the moon's sign. No long greeting."""
    graha = p["with_moon"][0] if p["with_moon"] else None
    if p["parv"]:
        name = p["parv_name"]
        return "A", f"आज {name}! जानिए अपनी राशि का हाल।", (f"आज {name}", "जानिए अपनी राशि का हाल")
    if graha:
        bhav = panchang.BHAV[graha]
        return "B", f"चंद्रमा-{graha} साथ, आज {bhav} का योग!", (f"{bhav} का योग", f"आज चंद्रमा + {graha}, {p['moon_sign']} राशि में")
    return "C", f"आज चंद्रमा {p['moon_sign']} राशि में! किसका दिन खास?", (f"चंद्रमा {p['moon_sign']} राशि में", "किसका दिन खास? देखिए अपनी राशि")

def nak_fact(p):
    """Spoken 'did you know' about today's nakshatra, from the fixed tables in panchang.py (no AI)."""
    devta = p.get("nak_devta")
    if devta:
        return f"{p['nakshatra']} नक्षत्र के देवता {devta} हैं, और स्वामी ग्रह {p['nak_lord']}।"
    return f"{p['nakshatra']} नक्षत्र के स्वामी ग्रह {p['nak_lord']} हैं।"

def nak_row(p):
    return (f"देवता: {p['nak_devta']} | " if p.get("nak_devta") else "") + f"स्वामी: {p['nak_lord']}"

def panchang_scene(p):
    d = date.fromisoformat(p["date"])
    text = (f"आज {NUMBER[d.day - 1]} {MONTHS[d.month - 1]}, {p['vaar']}। {p['tithi']}, {p['nakshatra']} नक्षत्र। "
            + (f"{p['parv_line']}। " if p["parv_line"] else "") + "क्या आप जानते हैं? " + nak_fact(p))
    rows = [f"{p['vaar']}, {p['label']}", f"{p['paksha']} {p['tithi']}" + (f" — {p['parv']}" if p["parv"] else ""),
            f"नक्षत्र: {p['nakshatra']}", nak_row(p), f"चंद्रमा: {p['moon_sign']} राशि में"]
    return dict(kind="panchang", title="आज का पंचांग", rows=rows, text=text)

def previous_readings():
    """Yesterday's readings {sign: vani}, downloaded by the workflow (RASHIFAL_PREVIOUS); empty when there are none."""
    import json
    path = os.environ.get("RASHIFAL_PREVIOUS")
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}
    if isinstance(data.get("readings"), dict):
        return {k: v for k, v in data["readings"].items() if (k in SIGNS or k == BIRTHDAY) and isinstance(v, str)}
    return {s["sign"]: s["text"] for s in data.get("short", []) if isinstance(s, dict) and s.get("kind") == "sign" and s.get("sign") in SIGNS}

def plan(day, previous=None):
    """previous: yesterday's readings {sign: vani}, so today's never repeat them."""
    p, d, theme, prompt = writer_prompt(day, previous)
    ranges = panchang.sankranti_ranges(d.year)
    return _plan(p, d, theme, prompt, ranges, previous)

def writer_prompt(day, previous=None):
    """The panchang and the exact instructions the AI writer gets for a day (also used to compare writers)."""
    p = panchang.compute(day)
    d = date.fromisoformat(p["date"])
    facts = "\n".join(f"- {s}: चंद्रमा {p['houses'][s]['moon_house']}वें भाव ({HOUSE[p['houses'][s]['moon_house'] - 1]}); "
                      f"स्वामी {p['houses'][s]['lord']} {p['houses'][s]['lord_house']}वें भाव "
                      f"({HOUSE[p['houses'][s]['lord_house'] - 1]})" for s in SIGNS)
    theme = BIRTHDAY_THEMES[d.toordinal() % len(BIRTHDAY_THEMES)]
    prompt = (f"आज {p['label']}, {p['vaar']} का दैनिक राशिफल लिखिए, एक आत्मीय, शांत कथावाचक की तरह, सरल मधुर हिंदी में। "
              f"पंचांग (गणना से, बदलिए मत): {p['paksha']} {p['tithi']}, {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में"
              + (f" ({' और '.join(p['with_moon'])} के साथ)" if p["with_moon"] else "") + "। "
              f"हर राशि के लिए यही असली भाव-स्थिति है (इसके अलावा कोई ग्रह-स्थिति मत लिखिए):\n{facts}\n"
              "दर्शक जानना चाहते हैं: पैसा, नौकरी-तरक्की, व्यापार, प्रेम, विवाह, परिवार, रुके काम, सेहत का ध्यान, नए अवसर, मन की शांति। "
              "केवल JSON लौटाइए, चार कुंजियाँ। "
              "hook = आज का नया, ध्यान खींचने वाला एक सवाल (5–9 शब्द), जैसे 'आज किस राशि के लिए बन रहे शुभ योग?' — कोई पक्का वादा नहीं। "
              "rashi = ठीक इन बारह हिंदी कुंजियों वाला object: " + ", ".join(SIGNS) + "। हर मान एक object: "
              "vani = 11–13 शब्द (शब्द गिनिए; 10 से कम या 14 से ज़्यादा कभी नहीं), एक या दो वाक्य: एक सकारात्मक संभावना, एक सावधानी और एक व्यावहारिक सुझाव, ऊपर के भाव पर आधारित; "
              "संभावना की भाषा लिखिए ('मिल सकता है', 'संभव है', 'योग बन रहे हैं'), 'मिलेगा/होगा' जैसा पक्का वादा नहीं; "
              "हर राशि का वाक्य अलग ढंग से बनाइए — 'से बचें' वाला ढाँचा पाँच से ज़्यादा राशियों में नहीं; "
              "राशि का नाम, अंक या अंग्रेज़ी मत लिखिए; "
              "topic = इनमें से ठीक एक: " + ", ".join(TOPICS) + " (कम से कम छह अलग विषय, कोई विषय दो से ज़्यादा बार नहीं); "
              "line = स्क्रीन के लिए मुख्य भविष्यफल, 4–7 शब्द, वह भी संभावना की भाषा में; bhav = आवाज़ का भाव, ठीक एक: " + ", ".join(TONES) + "; ank = शुभ अंक 1 से 9 (अलग-अलग); "
              "upay = इनमें से ठीक एक, अक्षरशः: " + " / ".join(UPAY) + "; rang = इनमें से ठीक एक: " + ", ".join(RANG) +
              " (बारह में कम से कम दस अलग रंग)। "
              f"birthday = आज जिनका जन्मदिन है उनके लिए 4–6 शब्दों का प्रेमपूर्ण शुभ संदेश, विषय: {theme}; जन्मतिथि से कोई भविष्यवाणी नहीं। "
              "close = अंत का छोटा, भावनात्मक धन्यवाद (10–18 शब्द) जिसमें 'भक्ति और भाग्य' आए, राशि कमेंट करने का प्रेमपूर्ण निमंत्रण; "
              "डराकर या भगवान के नाम पर like/subscribe मत कहिए। "
              "मना है: डर, अशुभ, बीमारी की भविष्यवाणी, रत्न, दवा-इलाज, निवेश या कानूनी सलाह, पैसे या नतीजे का पक्का वादा।"
              + ("\nकल के ये संदेश दोहराइए मत:\n" + "\n".join(f"- {k}: {v}" for k, v in previous.items()) if previous else ""))
    ex = example()
    if ex:
        import json
        sample = {k: ex[k] for k in ("hook", "rashi", "birthday", "close")}
        prompt += ("\n\nनीचे एक पूरा नमूना है (किसी और दिन का)। इसकी शैली अपनाइए: छोटे, आत्मीय, अलग-अलग ढंग के वाक्य, "
                   "हर राशि में एक उम्मीद, एक सावधानी या सुझाव, संभावना की भाषा। इसके वाक्य या वाक्यांश मत दोहराइए — "
                   "आज की असली भाव-स्थिति के अनुसार बिल्कुल नया लिखिए।\n" + json.dumps(sample, ensure_ascii=False))
    return p, d, theme, prompt

def _against(day, previous):
    """Yesterday's readings plus the style example's (unless today is the example's own day): never copied."""
    ex = example()
    out = {k: [v] for k, v in (previous or {}).items()}
    if ex and ex.get("date") != day:
        for sign, v in ex["rashi"].items():
            out.setdefault(sign, []).append(v["vani"])
    return out

def _sign_problem(v):
    """Why one sign's reading fails the rules of _check (None if it passes)."""
    if not isinstance(v, dict):
        return "कोई object नहीं"
    vani = str(v.get("vani", ""))
    sentences = [x for x in re.split(r"[।!?]", vani) if x.strip()]
    if not _hindi(v.get("vani"), *VANI_WORDS) or not 1 <= len(sentences) <= 3:
        banned = [w for w in FORBIDDEN if w in vani]
        if banned:
            return f"vani में मना शब्द है ({', '.join(banned)}); इसे हटाकर लिखिए"
        if re.search(r"[A-Za-z0-9]", vani):
            return "vani में अंग्रेज़ी अक्षर या अंक है; केवल हिंदी शब्द"
        return f"vani में {len(vani.split())} शब्द और {len(sentences)} वाक्य हैं; चाहिए 10–14 शब्द, एक या दो वाक्य"
    if not _hindi(v.get("line"), 3, 8):
        return "line 4–7 हिंदी शब्दों की हो"
    if v.get("upay") not in UPAY:
        return "upay दी गई सूची से अक्षरशः हो"
    if v.get("rang") not in RANG:
        return "rang दी गई सूची से हो"
    if v.get("topic") not in TOPICS or str(v.get("ank")) not in tuple("123456789"):
        return "topic सूची से और ank 1 से 9 हो"
    return None

SIGN_RANGE = (7.0, 10.5)   # seconds a sign may take; together the twelve always take exactly 12 × 8.5 = 102 s

def sign_slots(lines, seconds, fps=30):
    """Give each sign the time its voice needs (plus a breath), within 7–10.5 s, so the twelve add up to exactly
    102 s in whole frames. Hook, birthday and close keep their fixed slots. Changes line["slot"] in place."""
    idx = [i for i, l in enumerate(lines) if l["kind"] == "sign"]
    total = SLOTS["sign"] * len(idx)
    need = [seconds[i] + 0.45 for i in idx]
    lo, hi = SIGN_RANGE
    if sum(need) > total:                       # longer than 102 s: share the time in proportion (tempo ≤ 1.08 follows)
        slots = [n * total / sum(need) for n in need]
    else:
        slots = [min(max(n, lo), hi) for n in need]
        for _ in range(20):                     # hand out the spare time to the signs that can still grow
            spare = total - sum(slots)
            room = [k for k, x in enumerate(slots) if (x < hi if spare > 0 else x > lo)]
            if abs(spare) < 1e-6 or not room:
                break
            for k in room:
                slots[k] = min(max(slots[k] + spare / len(room), lo), hi)
    frames = [round(x * fps) for x in slots]
    frames[frames.index(max(frames))] += round(total * fps) - sum(frames)   # exact 102 s in whole frames
    for i, f in zip(idx, frames):
        lines[i]["slot"] = f / fps
    return [lines[i]["slot"] for i in idx]

def _line_from(vani):
    """Screen line from the reading itself: its first clause, 3–8 words."""
    first = re.split(r"[,।!?]", vani)[0].split()
    words = first[:7] if len(first) >= 3 else vani.replace("।", "").split()[:6]
    return " ".join(words)

def _local_fix(data):
    """Fix in code what code can fix — no AI call: values outside the lists, a bad screen line, and the day's
    variety of colours, numbers, upay and topics. Only the wording of a reading ever goes back to the AI."""
    values = data.get("rashi")
    if not isinstance(values, dict):
        return data
    signs = [s for s in SIGNS if isinstance(values.get(s), dict)]
    def spread(field, pool, need, cap=1):
        seen = {}
        for s in signs:
            v = values[s]
            val = str(v.get(field)) if field == "ank" else v.get(field)
            if val not in pool or seen.get(val, 0) >= cap:
                v[field] = None
            else:
                seen[val] = seen.get(val, 0) + 1
                v[field] = val
        free = [x for x in pool if x not in seen]
        for s in signs:
            if values[s][field] is None:
                pick = free.pop(0) if free else min(pool, key=lambda x: seen.get(x, 0))
                seen[pick] = seen.get(pick, 0) + 1
                values[s][field] = pick
    spread("rang", list(RANG), 10)
    spread("upay", list(UPAY), 8)
    spread("topic", list(TOPICS), 6, cap=2)
    spread("ank", list("123456789"), 6, cap=2)
    for s in signs:
        v = values[s]
        if not _hindi(v.get("line"), 3, 8) and _hindi(v.get("vani"), *VANI_WORDS):
            v["line"] = _line_from(v["vani"])
        if v.get("bhav") not in TONES:
            v["bhav"] = "अपनापन"
    return data

def _bad_signs(data, against=None):
    """Each sign's own problem, plus the day-level rules _check applies: soft language in at least 9 readings and
    the 'से बचें' pattern in at most 5 — the signs that tip a day over are sent back too."""
    values = data.get("rashi") if isinstance(data.get("rashi"), dict) else {}
    bad = {s: why for s in SIGNS if (why := _sign_problem(values.get(s)))}
    for s in SIGNS:
        v = values.get(s)
        if s not in bad and isinstance(v, dict) and any(
                _words(t) and len(_words(str(v.get("vani", ""))) & _words(t)) / len(_words(t)) >= .6 for t in (against or {}).get(s, [])):
            bad[s] = "कल के या नमूने के वाक्य से बहुत मिलता है; बिल्कुल नया लिखिए"
    ok = [s for s in SIGNS if s not in bad]
    vani = {s: str(values[s].get("vani", "")) for s in ok}
    hard = [s for s in ok if not any(m in vani[s] for m in SOFT)]
    soft_total = sum(1 for s in SIGNS if isinstance(values.get(s), dict) and any(m in str(values[s].get("vani", "")) for m in SOFT))
    for s in hard[:max(0, 9 - soft_total)]:
        bad[s] = "पक्के वादे जैसी भाषा; 'सकता है', 'संभव है' या 'योग' जैसे संभावना के शब्द लिखिए"
    avoid = [s for s in ok if s not in bad and "से बचें" in vani[s]]
    for s in avoid[5:]:
        bad[s] = "'से बचें' वाला ढाँचा बहुत बार आया; यह वाक्य अलग ढंग से लिखिए, 'से बचें' के बिना"
    return bad

def _repair(data, against=None, tries=1):
    """Ask the writer to rewrite only the signs that break a rule, and merge them in."""
    import json
    for _ in range(tries):
        bad = _bad_signs(data, against)
        if not bad or not data.get("rashi"):
            return data
        print("Rewriting " + "; ".join(f"{k}: {why}" for k, why in bad.items()), flush=True)
        ask = ("इन राशियों की vani दोबारा लिखिए (बाक़ी सब वैसा ही रहेगा): हर एक 10–14 शब्द, एक या दो वाक्य, "
               "संभावना की भाषा ('सकता है', 'संभव है'), कोई अंक, अंग्रेज़ी, डर या पक्का वादा नहीं। "
               "हर राशि के लिए vani के तीन अलग विकल्प (list)। केवल JSON: {\"rashi\": {राशि: {\"vani\": [तीन विकल्प]}}}।\n"
               + "\n".join(f"- {k} (समस्या: {why}): {(data['rashi'].get(k) or {}).get('vani', '')}" for k, why in bad.items()))
        try:
            fixed = _ask(ask).get("rashi") or {}
        except (ValueError, RuntimeError) as exc:      # a failed repair leaves the sign for the full retry
            print(f"Repair failed ({str(exc)[:120]})", flush=True)
            continue
        for k, v in fixed.items():
            if k in bad and isinstance(v, dict):
                old = data["rashi"].get(k) if isinstance(data["rashi"].get(k), dict) else {}
                new = {**old, **{f: v[f] for f in ("line", "topic", "ank", "upay", "rang", "bhav") if f in v}}
                options = v.get("vani") if isinstance(v.get("vani"), list) else [v.get("vani")]
                options = [o for o in options if isinstance(o, str)]
                options.sort(key=lambda o: not any(m in o for m in SOFT))          # soft wording first
                for option in options + [old.get("vani")]:   # first option within the rules
                    if not _sign_problem({**new, "vani": option}) or option == old.get("vani"):
                        new["vani"] = option
                        break
                data["rashi"][k] = new
    return data

def _plan(p, d, theme, prompt, ranges, previous):
    against = _against(p["date"], previous)
    own = example()
    if own and own.get("date") == p["date"]:   # the hand-written script for this day: no AI call at all
        print("Rashifal script: hand-written example (no AI call)", flush=True)
        import copy
        source = "hand-written"
        values, hook, close, birthday = _check(_local_fix(copy.deepcopy(own)), against)
    else:
        try:
            data = _ask(prompt)
        except ValueError:           # a reply without JSON: ask once more, it is the only way forward
            data = _ask(prompt + "\nकेवल JSON लौटाइए, कोई और पाठ नहीं।")
        source = ", ".join(dict.fromkeys(w for w, _ in CALLS)) or "ai"
        values, hook, close, birthday = _check(_local_fix(_repair(_local_fix(data), against)), against)   # at most one repair call
    style, fallback, card = opening(p)
    if hook:
        card = (hook, card[1])
    close = close or CLOSES[d.toordinal() % len(CLOSES)]
    birthday = birthday or BIRTHDAY_LINES[d.toordinal() % len(BIRTHDAY_LINES)]
    scenes = [dict(kind="hook", style=style, title=card[0], sub=card[1], text=hook or fallback, slot=SLOTS["hook"])]
    for sign in SIGNS:
        v = values[sign]
        vani = " ".join(_end(x) for x in re.split(r"(?<=[।!?])\s*", v["vani"]) if x.strip())
        scenes.append(dict(kind="sign", sign=sign, line=v["line"].strip().rstrip("।."), upay=v["upay"], rang=v["rang"],
                           ank=str(v["ank"]), topic=v["topic"], bhav=v.get("bhav") if v.get("bhav") in TONES else "अपनापन",
                           nak=p["nakshatra"], letters=panchang.NAME_LETTERS[sign], dates=ranges[sign],
                           graha=panchang.LORD[SIGNS.index(sign)], text=f"{sign} राशि, {vani}", slot=SLOTS["sign"]))
    scenes[0]["bhav"] = "उत्साह"
    scenes.append(dict(kind="birthday", title=BIRTHDAY_OPEN, sub=BIRTHDAY_WISH, line=_end(birthday), theme=theme, bhav="प्रेम",
                       text=f"जन्मदिन की हार्दिक शुभकामनाएँ! {_end(birthday)}", short_text="जन्मदिन की हार्दिक शुभकामनाएँ!",
                       slot=SLOTS["birthday"]))
    scenes.append(dict(kind="end", bhav="श्रद्धा", title="आपका दिन मंगलमय हो", rows=[f"{p['nakshatra']} नक्षत्र — " + nak_row(p), "अपनी राशि कमेंट करें", p["jaykara"] + "!"],
                       text=close, slot=SLOTS["end"]))
    for i, x in enumerate(scenes):
        x.update(image=f"@short-{i}", mood="normal")
    title = f"आज का राशिफल {p['label']} | " + (hook or "सभी 12 राशियाँ").rstrip("?।") + " | 12 राशियाँ"
    out = dict(title=title[:95], short_title=title[:95], continuity=p["label"], writer=source, sources=[], long=[], short=scenes,
               disclosure="परंपरा और पंचांग पर आधारित, मनोरंजन हेतु; सटीक फल जन्म-कुंडली से देखा जाता है।",
               panchang={k: p[k] for k in ("date", "label", "vaar", "paksha", "tithi", "parv", "nakshatra", "moon_sign", "with_moon")},
               parts=[dict(file="short.mp4", key="short", title=title[:95], signs=SIGNS)], readings={**{x: values[x]["vani"] for x in SIGNS}, BIRTHDAY: birthday})
    out["description"] = (f"{p['label']}, {p['vaar']} — {p['paksha']} {p['tithi']}" + (f" ({p['parv_name']})" if p["parv"] else "") +
                          f", {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में।\n"
                          "क्या आप जानते हैं? " + nak_fact(p) + "\n\n" +
                          "\n".join(f"{SYMBOLS[x]} {x}: {values[x]['line']} — शुभ रंग {values[x]['rang']}, शुभ अंक {values[x]['ank']}" for x in SIGNS) +
                          f"\n\n🎂 जन्मदिन विशेष: {BIRTHDAY_WISH} {_end(birthday)}")
    out["pinned_comment"] = "🙏 आपकी राशि कौन-सी है? कमेंट में लिखिए — और बताइए आज का दिन कैसा रहा।"
    return out

# ---------- cards (1080×1920, pravachan style) ----------
def _font(n):
    return ImageFont.truetype(FONT, n)

def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def missing_glyphs(text):
    """Characters the card font cannot draw (would render as boxes)."""
    cmap = _cmap()
    return sorted({ch for ch in text if not ch.isspace() and ord(ch) not in cmap and ch not in "‌‍"})

_CMAP = None
def _cmap():
    global _CMAP
    if _CMAP is None:
        from fontTools.ttLib import TTFont
        _CMAP = set(TTFont(FONT).getBestCmap())
    return _CMAP

# The solar system behind every card (owner: "saurmandal piche saaf dikhe"): sun, tilted orbits, shaded planets.
PLANETS = (("#b5b5b5", 13), ("#e8c58a", 18), ("#4f8fd8", 19), ("#d0523a", 15), ("#d9a066", 40), ("#e3c98c", 32), ("#7fd0e0", 24))
SUN_AT = {"sign": (540, 560), "hook": (540, 400), "panchang": (540, 400), "birthday": (540, 400), "end": (540, 400)}

def _sphere(size, color, light=(.35, .3)):
    import numpy as np
    yy, xx = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
    r = np.sqrt(xx ** 2 + yy ** 2)
    shade = np.clip(1.15 - np.sqrt((xx + light[0]) ** 2 + (yy + light[1]) ** 2) * .75, .18, 1.15)[..., None]
    rgb = np.clip(np.array(_hex(color)) * shade, 0, 255)
    alpha = (np.clip((1 - r) * size / 2, 0, 1) * 255)[..., None]
    return Image.fromarray(np.concatenate([rgb, alpha], -1).astype("uint8"), "RGBA")

def _base(c1, c2, seed, kind="sign"):
    import numpy as np
    cx, cy = SUN_AT.get(kind, (540, 560))
    yy, xx = np.mgrid[0:1920, 0:1080]
    r = np.sqrt(((xx - cx) / 950) ** 2 + ((yy - cy) / 1250) ** 2).clip(0, 1)[..., None]
    space = np.array(_hex("#05071a"))
    glow = np.array(_hex(c2)) * .85 + np.array(_hex(c1)) * .15
    im = Image.fromarray((glow * (1 - r) ** 1.6 + space * (1 - (1 - r) ** 1.6)).astype("uint8")).convert("RGBA")
    rng = np.random.default_rng(seed)
    stars = Image.new("RGBA", im.size)
    g = ImageDraw.Draw(stars)
    for _ in range(260):
        x, y, s = rng.uniform(0, 1080), rng.uniform(0, 1920), rng.choice((1, 1, 1.5, 2, 3))
        g.ellipse((x - s, y - s, x + s, y + s), fill=(255, 245, 225, int(rng.uniform(90, 230))))
    im.alpha_composite(stars.filter(ImageFilter.GaussianBlur(.6)))
    # orbits, drawn at 2× for smooth lines; planets fixed so every card shows the same sky
    k = 2
    orbits = Image.new("RGBA", (1080 * k, 1920 * k))
    o = ImageDraw.Draw(orbits)
    radii = (215, 275, 345, 420, 520, 640, 760)
    for rad in radii:
        rx, ry = rad * k, rad * .42 * k
        o.ellipse((cx * k - rx, cy * k - ry, cx * k + rx, cy * k + ry), outline=(255, 222, 160, 120), width=3 * k)
    im.alpha_composite(orbits.resize(im.size, Image.LANCZOS))
    sun = Image.new("RGBA", im.size)
    sd = ImageDraw.Draw(sun)
    for rad, a in ((260, 40), (200, 60), (150, 90), (115, 140)):
        sd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(255, 190, 70, a))
    im.alpha_composite(sun.filter(ImageFilter.GaussianBlur(40)))
    if kind != "sign":   # the sign card puts its medallion in the sun's place
        im.alpha_composite(_sphere(150, "#ffcf5a", (0, 0)), (cx - 75, cy - 75))
    angles = (200, 320, 35, 250, 140, 225, 60)
    for (color, size), rad, ang in zip(PLANETS, radii, angles):
        t = math.radians(ang)
        x, y = cx + rad * math.cos(t), cy + rad * .42 * math.sin(t)
        halo = Image.new("RGBA", im.size)
        ImageDraw.Draw(halo).ellipse((x - size * 1.8, y - size * 1.8, x + size * 1.8, y + size * 1.8), fill=_hex(color) + (70,))
        im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(12)))
        if color == "#e3c98c":   # शनि's ring
            ring = Image.new("RGBA", (int(size * 5.2), int(size * 2)))
            ImageDraw.Draw(ring).ellipse((0, 0, ring.width - 1, ring.height - 1), outline=(240, 220, 170, 210), width=5)
            im.alpha_composite(ring, (int(x - ring.width / 2), int(y - ring.height / 2)))
        im.alpha_composite(_sphere(size * 2, color), (int(x - size), int(y - size)))
    return im.convert("RGB")

def _medallion(im, symbol, cx, cy, rad=185, size=250):
    """The sign's symbol, large, in a glowing golden disc at the centre of the solar system."""
    glow = Image.new("RGBA", im.size)
    ImageDraw.Draw(glow).ellipse((cx - rad - 40, cy - rad - 40, cx + rad + 40, cy + rad + 40), fill=(255, 200, 90, 150))
    im.paste(glow.filter(ImageFilter.GaussianBlur(35)), (0, 0), glow.filter(ImageFilter.GaussianBlur(35)))
    disc = _sphere(rad * 2, "#f6b93b", (.25, .3))
    im.paste(disc, (cx - rad, cy - rad), disc)
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(255, 245, 210, 255), width=6)
    d.ellipse((cx - rad + 18, cy - rad + 18, cx + rad - 18, cy + rad - 18), outline=(120, 50, 0, 200), width=3)
    d.text((cx, cy + 8 * size / 250), symbol, font=ImageFont.truetype(SYMBOL_FONT, size), fill="#5a1a00", anchor="mm",
           stroke_width=4, stroke_fill="#fff1c9")

def _text(d, xy, s, size, fill="white", stroke=0):
    bad = missing_glyphs(s)
    if bad:
        raise ValueError(f"Card font lacks {bad!r} in {s!r}")
    d.text(xy, s, font=_font(size), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill="#00000099")

def _wrap(d, s, size, width):
    out, line = [], ""
    for w in s.split():
        if line and d.textlength(line + " " + w, font=_font(size)) > width:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    return out + ([line] if line else [])

def _fit(d, s, size, width, max_rows, low=34):
    rows = _wrap(d, s, size, width)
    while len(rows) > max_rows and size > low:
        size -= 4
        rows = _wrap(d, s, size, width)
    return rows, size

def _header(d, label, vaar):
    _text(d, (540, 200), "आज का राशिफल", 56, "#ffe3a3", 3)
    _text(d, (540, 268), f"{label} — {vaar}", 38, "#fff3d6", 2)

def _footer(d, both=True):
    lines = FOOTER if both else FOOTER[1:]
    for k, line in enumerate(lines):
        _text(d, (540, 1700 - 50 * (len(lines) - 1 - k)), line, 28, "#f3e6cc")

def _box_rows(d, rows, top, size=44):
    items = [_fit(d, row, size, 820, 2) for row in rows]
    step, gap = size + 22, 46
    height = 80 + sum(step * len(lines) for lines, _ in items) + gap * (len(items) - 1)
    d.rounded_rectangle((90, top, 990, top + height), 40, fill=(10, 8, 30, 175))
    y = top + 40 + step / 2
    for lines, s in items:
        for l in lines:
            _text(d, (540, y), l, s, "white")
            y += step
        y += gap

CX = 500   # text centre: everything stays in x 60–940, clear of the Shorts like/comment column

def _ctext(d, y, s, size, fill="white", stroke=2):
    _text(d, (CX, y), s, size, fill, stroke)

def date_row(label, vaar, nak=None):
    return f"{vaar} | {label}" + (f" | {nak} नक्षत्र" if nak else "")

def sign_overlay_parts(scene, label, vaar):
    """The sign's text in the order the voice reaches it (master prompt 5.0, module 20) — each an RGBA layer:
    base (shade, gold symbol, date | day | nakshatra, big sign name), reading, lucky colour and number, upay.
    Everything stays in the Shorts safe zone (x 60–940, y 160–1540)."""
    base = Image.new("RGBA", (1080, 1920))
    shade = Image.new("RGBA", (1080, 1920))
    ImageDraw.Draw(shade).rectangle((0, 1120, 1080, 1920), fill=(4, 4, 20, 150))
    base.alpha_composite(shade.filter(ImageFilter.GaussianBlur(40)))
    _medallion(base, SYMBOLS[scene["sign"]], 190, 420, rad=105, size=150)
    d = ImageDraw.Draw(base, "RGBA")
    row, size = _fit(d, date_row(label, vaar, scene.get("nak")), 40, 860, 1, 28)
    _ctext(d, 190, row[0], size, "#ffe3a3", 3)
    _ctext(d, 1205, scene["sign"] + " राशि", 116, "white", 6)
    reading = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(reading, "RGBA")
    d.rounded_rectangle((60, 1280, 940, 1420), 34, fill=(20, 8, 40, 200), outline=(255, 205, 110, 230), width=3)
    rows, size = _fit(d, scene["line"], 56, 820, 2, 40)
    for k, l in enumerate(rows):
        _ctext(d, 1350 + (k - (len(rows) - 1) / 2) * (size + 12), l, size, "#fff6dc", 2)
    luck = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(luck, "RGBA")
    rang, ank = "शुभ रंग: " + scene["rang"], "शुभ अंक: " + scene["ank"]
    tw = d.textlength(rang, font=_font(40))
    x0 = CX - (tw + 60 + 40 + d.textlength(ank, font=_font(40))) / 2
    d.ellipse((x0, 1462, x0 + 40, 1502), fill=RANG[scene["rang"]], outline="white", width=3)
    _text(d, (x0 + 50 + tw / 2, 1482), rang, 40, "white", 2)
    _text(d, (x0 + 50 + tw + 40 + d.textlength(ank, font=_font(40)) / 2, 1482), ank, 40, "#ffe3a3", 2)
    upay = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(upay, "RGBA")
    up, us = _fit(d, "उपाय: " + scene["upay"], 36, 860, 1, 28)
    _ctext(d, 1535, up[0], us, "#ffe3a3", 2)
    return [("base", base), ("reading", reading), ("luck", luck), ("upay", upay)]

def sign_overlay(scene, label, vaar):
    im = Image.new("RGBA", (1080, 1920))
    for _, layer in sign_overlay_parts(scene, label, vaar):
        im.alpha_composite(layer)
    return im

def birthday_parts(scene, label, vaar):
    """Birthday special text (module 25): the big question, then the wish, then today's message."""
    title = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(title, "RGBA")
    _ctext(d, 190, date_row(label, vaar), 40, "#ffe3a3", 3)
    rows, size = _fit(d, scene["title"], 88, 860, 1, 60)
    for k, l in enumerate(rows):
        _ctext(d, 340 + k * (size + 18), l, size, "#ffe9a8", 6)
    wish = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(wish, "RGBA")
    rows, size = _fit(d, scene["sub"], 62, 860, 2, 44)
    for k, l in enumerate(rows):
        _ctext(d, 1210 + k * (size + 14), l, size, "white", 5)
    msg = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(msg, "RGBA")
    d.rounded_rectangle((60, 1330, 940, 1480), 34, fill=(60, 10, 40, 210), outline=(255, 205, 110, 230), width=3)
    rows, size = _fit(d, scene["line"], 50, 820, 2, 36)
    for k, l in enumerate(rows):
        _ctext(d, 1405 + (k - (len(rows) - 1) / 2) * (size + 12), l, size, "#fff6dc", 2)
    return [("title", title), ("wish", wish), ("message", msg)]

def _cover_band(path, label, vaar, lines, top=1250):
    """Hook and close: the owner's cover, a little smaller so nothing of it is hidden, and below it a gold-bordered
    band with the lines of text and the date (all inside the Shorts safe zone)."""
    from PIL import ImageOps, ImageEnhance
    with Image.open(COVER) as src:
        art = src.convert("RGB")
    im = ImageEnhance.Brightness(ImageOps.fit(art, (1080, 1920)).filter(ImageFilter.GaussianBlur(28))).enhance(.4)
    small = art.resize((880, round(art.height * 880 / art.width)), Image.LANCZOS)
    im.paste(small, ((1080 - 880) // 2, top - small.height - 20))
    d = ImageDraw.Draw(im, "RGBA")
    lines = lines + [(f"{label} — {vaar}", 36, "#ffd98a")]
    fitted = [_fit(d, text, size, 820, 2, 32) + (fill,) for text, size, fill in lines]
    h = 50 + sum((s + 14) * len(r) for r, s, _ in fitted) + 16 * (len(fitted) - 1)
    d.rounded_rectangle((60, top, 940, top + h), 40, fill=(70, 10, 20, 240), outline=(255, 205, 110, 255), width=5)
    y = top + 25
    for rows, size, fill in fitted:
        for l in rows:
            _ctext(d, y + (size + 14) / 2, l, size, fill, 3)
            y += size + 14
        y += 16
    im.save(path, quality=93)
    return path

def draw_hook(path, label, vaar, title, sub):
    return _cover_band(path, label, vaar, [(title, 72, "#ffe3a3"), (sub, 40, "white")])

def draw_end(path, label, vaar, title, rows):
    return _cover_band(path, label, vaar, [(title, 64, "#ffe3a3")] + [(r, 40, "white") for r in rows])

def sign_layers(scene, label, vaar, seed=0):
    import rashifal_3d
    bg = rashifal_3d.background(*COLORS[scene["sign"]], scene["graha"], seed)
    return bg, sign_overlay(scene, label, vaar)

def draw_card(scene, path, label, vaar, seed=0):
    kind = scene["kind"]
    if kind == "sign":   # still of the 3D scene (first frame); the video turns the planet
        import rashifal_3d
        bg, overlay = sign_layers(scene, label, vaar, seed)
        planet = rashifal_3d.Planet(scene["graha"], radius=rashifal_3d.radius(scene["graha"]), seed=seed)
        rashifal_3d.compose(bg, planet, overlay, 0, rashifal_3d.rings(planet)).save(path, quality=93)
        return
    if kind == "hook":
        draw_hook(path, label, vaar, scene["title"], scene["sub"])
        return
    if kind == "end":
        draw_end(path, label, vaar, scene["title"], scene["rows"])
        return
    if kind == "birthday":
        import rashifal_3d
        im = rashifal_3d.birthday_frame(0)
        for _, layer in birthday_parts(scene, label, vaar):
            im.alpha_composite(layer)
        im.convert("RGB").save(path, quality=93)
        return
    im = _base(*COLORS[kind], seed, kind)
    d = ImageDraw.Draw(im, "RGBA")
    _header(d, label, vaar)
    if kind == "sign":
        _text(d, (540, 845), scene["sign"] + " राशि", 104, "white", 5)
        d.rounded_rectangle((90, 925, 990, 1090), 30, fill=(10, 8, 30, 170), outline=(255, 215, 140, 170), width=2)
        _text(d, (540, 965), "नाम अक्षर", 32, "#ffe3a3")
        _text(d, (540, 1015), scene["letters"], 40, "white")
        _text(d, (540, 1062), "जन्म तारीख (सूर्य अनुसार): " + scene["dates"], 28, "#fff3d6")
        d.rounded_rectangle((90, 1120, 990, 1540), 40, fill=(10, 8, 30, 175))
        rows, size = _fit(d, scene["line"], 48, 820, 3)
        for k, l in enumerate(rows):
            _text(d, (540, 1195 + k * 66), l, size, "white")
        y = 1195 + len(rows) * 66 + 40
        up, us = _fit(d, "उपाय: " + scene["upay"], 44, 820, 1)
        _text(d, (540, y), up[0], us, "#ffe3a3")
        y += 80
        rang = "शुभ रंग: " + scene["rang"]
        tw = d.textlength(rang, font=_font(44))
        d.ellipse((540 - tw / 2 - 70, y - 22, 540 - tw / 2 - 26, y + 22), fill=RANG[scene["rang"]], outline="white", width=3)
        _text(d, (540 - 12, y), rang, 44, "white")
        _footer(d)
    elif kind == "hook":
        rows, size = _fit(d, scene["title"], 92, 600, 2, 60)
        for k, l in enumerate(rows):
            _text(d, (540, 640 + (k - (len(rows) - 1) / 2) * (size + 20)), l, size, "#ffe3a3", 4)
        rows, size = _fit(d, scene["sub"], 46, 860, 2)
        for k, l in enumerate(rows):
            _text(d, (540, 940 + k * (size + 14)), l, size, "white", 2)
        rows, size = _fit(d, scene["sub2"], 44, 820, 2)
        top = 1240
        d.rounded_rectangle((90, top, 990, top + 60 + (size + 18) * len(rows)), 34, fill=(10, 8, 30, 175))
        for k, l in enumerate(rows):
            _text(d, (540, top + 30 + (size + 18) * (k + .5)), l, size, "#ffe3a3")
        _footer(d, both=False)
    elif kind in ("panchang", "end"):
        rows, size = _fit(d, scene["title"], 76, 900, 1, 56)
        _text(d, (540, 560), rows[0], size, "#ffe3a3", 3)
        _box_rows(d, scene["rows"], 720)
        _footer(d, both=False)
    elif kind == "birthday":
        _text(d, (540, 560), "जन्मदिन विशेष", 84, "#ffe3a3", 3)
        _text(d, (540, 690), "जिनका आज जन्मदिन है, ढेरों शुभकामनाएँ", 40, "white", 2)
        top = 820
        for heading, items in (("क्या करें", scene["do"]), ("क्या न करें", scene["dont"])):
            rows = []
            for k, item in enumerate(items, 1):
                wrapped, _ = _fit(d, item, 40, 780, 2, 40)
                rows += [(f"{k}. " if j == 0 else "") + w for j, w in enumerate(wrapped)]
            h = 110 + 58 * len(rows)
            d.rounded_rectangle((90, top, 990, top + h), 36, fill=(10, 8, 30, 175))
            _text(d, (540, top + 50), heading, 46, "#ffe3a3")
            for k, row in enumerate(rows):
                _text(d, (540, top + 120 + 58 * k), row, 40, "white")
            top += h + 40
        _footer(d, both=False)
    else:
        raise ValueError("Unknown card kind " + kind)
    im.save(path, quality=93)

def draw_cards(work, p, key):
    dest = Path(work) / "img"
    dest.mkdir(exist_ok=True)
    info = p["panchang"]
    for i, scene in enumerate(p[key]):
        draw_card(scene, dest / (scene["image"][1:] + ".jpg"), info["label"], info["vaar"], seed=i + (0 if key == "short" else 50))

COVER = Path(__file__).with_name("assets") / "rashifal-cover.jpg"   # the owner's cover picture, used as it is

def draw_thumbnail(path, label, vaar):
    """Thumbnail: the owner's cover (deities, the 12-sign wheel, sun and moon) with the date and a big gold badge."""
    draw_cover(path, label, vaar)
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle((250, 30, 830, 140), 50, fill=(150, 20, 10, 240), outline=(255, 215, 120, 255), width=6)
    _text(d, (540, 85), "सभी 12 राशियाँ", 64, "#ffe9a8", 3)
    im.save(path, quality=93)
    return path

def draw_cover(path, label, vaar):
    """Opening frame (the 2 s ॐ) and thumbnail: the owner's cover picture, whole and uncropped, over a blurred
    fill of itself, with the day's date in a strip below."""
    from PIL import ImageOps, ImageEnhance
    with Image.open(COVER) as src:
        art = src.convert("RGB")
    im = ImageOps.fit(art, (1080, 1920)).filter(ImageFilter.GaussianBlur(28))
    im = ImageEnhance.Brightness(im).enhance(.45)
    art = art.resize((1080, round(art.height * 1080 / art.width)), Image.LANCZOS)
    top = 150
    im.paste(art, (0, top))
    d = ImageDraw.Draw(im, "RGBA")
    y = top + art.height + 55
    d.rounded_rectangle((110, y, 970, y + 130), 36, fill=(110, 14, 20, 235), outline=(255, 205, 110, 255), width=5)
    _text(d, (540, y + 63), f"{label} — {vaar}", 56, "#ffe3a3", 2)
    im.save(path, quality=93)
    return path
