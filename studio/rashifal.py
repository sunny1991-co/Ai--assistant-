"""Daily Hindi Rashifal for the Sanatan gallery: two Shorts a day (मेष–कन्या, तुला–मीन + जन्मदिन),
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
SYMBOL_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"  # ♈–♓
SYMBOLS = dict(zip(SIGNS, "♈♉♊♋♌♍♎♏♐♑♒♓"))
PREFIX = "दैनिक राशिफल "
BIRTHDAY = "जन्मदिन"
DO, DONT = "करें", "न करें"
PARTS = (("short", SIGNS[:6], "मेष से कन्या तक"), ("short2", SIGNS[6:], "तुला से मीन तक"))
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
FOOTER = ("सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है", "परंपरा पर आधारित, मनोरंजन हेतु — पंचांग: दिल्ली सूर्योदय, लाहिड़ी")

def _hindi(value, low, high):
    return (isinstance(value, str) and low <= len(value.split()) <= high and any("ऀ" <= ch <= "ॿ" for ch in value)
            and not re.search(r"[A-Za-z0-9]", value) and not any(w in value for w in FORBIDDEN))

def _ask(prompt):
    try:
        raw, _, _ = writer.gemini(prompt, os.environ["GEMINI_API_KEY"])
    except (KeyError, RuntimeError, OSError, ValueError):
        raw, _ = writer.sarvam(prompt, os.environ["SARVAM_API_KEY"])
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
    raise ValueError("AI reply had no rashi JSON")

def _check(data):
    values = data.get("rashi")
    if not isinstance(values, dict) or set(values) != set(SIGNS):
        raise ValueError("Daily horoscope must include each of the twelve signs")
    for sign in SIGNS:
        v = values[sign]
        if not isinstance(v, dict):
            raise ValueError("Invalid reading for " + sign)
        sentences = [s for s in re.split(r"[।!?]", str(v.get("vani", ""))) if s.strip()]
        if not _hindi(v.get("vani"), 10, 32) or not 1 <= len(sentences) <= 3:
            raise ValueError("Invalid Hindi reading for " + sign)
        if not _hindi(v.get("line"), 3, 9) or v.get("upay") not in UPAY or v.get("rang") not in RANG:
            raise ValueError("Invalid card line, upay or colour for " + sign)
    bday = data.get(BIRTHDAY)
    if not isinstance(bday, dict) or not all(isinstance(bday.get(k), list) and len(bday[k]) == 2 and all(_hindi(x, 3, 10) for x in bday[k]) for k in (DO, DONT)):
        raise ValueError("Birthday section needs two Hindi lines each for करें and न करें")
    return values, bday

def _end(x):
    return x.strip().rstrip("।.!?") + "।"

def opening(p, part):
    """Deterministic opening (no AI): A / B / C rotate by date; parv days prefer A; part 2 takes the next style."""
    d = date.fromisoformat(p["date"])
    style = "A" if p["parv"] else "ABC"[d.toordinal() % 3]
    if part == 1:
        style = "ABC"[("ABC".index(style) + 1) % 3]
    rng = PARTS[part][2]
    moon, nak = p["moon_sign"], p["nakshatra"]
    graha = p["with_moon"][0] if p["with_moon"] else None
    day_name = p["parv_name"] or p["vaar"]
    if style == "A":
        text = (f"प्रिय भक्तों, आज {day_name} है… आइए, दिन की शुभ शुरुआत करें। "
                f"क्या आज आपकी मनोकामना पूरी होने का संकेत है? {rng}, सुनिए अपनी राशि का हाल।")
        card = (f"आज {day_name}", "दिन की शुभ शुरुआत", "क्या आज मनोकामना पूरी होने का संकेत है?")
    elif style == "B":
        if graha:
            text = (f"प्रिय भक्तों, आज चंद्रमा, {graha} के साथ {moon} राशि में है… {panchang.BHAV[graha]} का योग। "
                    f"{rng}, किसके लिए आज का दिन है सबसे खास?")
            card = (f"{panchang.BHAV[graha]} का योग", f"चंद्रमा + {graha}, {moon} राशि में", "किसके लिए आज का दिन सबसे खास?")
        else:
            text = (f"प्रिय भक्तों, आज चंद्रमा {moon} राशि और {nak} नक्षत्र में है… "
                    f"{rng}, किसके लिए आज का दिन है सबसे खास?")
            card = (f"चंद्रमा {moon} राशि में", f"{nak} नक्षत्र", "किसके लिए आज का दिन सबसे खास?")
    else:
        groups = panchang.planet_groups(p, 2)
        if graha:
            text = f"सुप्रभात प्रभु-भक्तों! आज चंद्रमा, {graha} के साथ {panchang.BHAV[graha]} का योग बना रहा है… "
            head = f"चंद्रमा + {graha}"
        else:
            text = f"सुप्रभात प्रभु-भक्तों! आज चंद्रमा {moon} राशि, {nak} नक्षत्र में है… "
            head = f"चंद्रमा {moon} राशि में"
        text += f"और आज ग्रहों की दिशा इस प्रकार है: {', और '.join(groups)}। {rng}, सुनिए अपनी राशि का हाल।"
        card = ("सुप्रभात!", head, " | ".join(groups))
    return style, text, card

def panchang_scene(p):
    d = date.fromisoformat(p["date"])
    text = (f"आज {NUMBER[d.day - 1]} {MONTHS[d.month - 1]}, {p['vaar']}। {p['paksha']} की {p['tithi']}, और {p['nakshatra']} नक्षत्र। "
            f"आज {p['devta']} का दिन है" + (f", {p['parv_line']}।" if p["parv_line"] else "।"))
    rows = [f"{p['vaar']}, {p['label']}", f"{p['paksha']} {p['tithi']}" + (f" — {p['parv']}" if p["parv"] else ""),
            f"नक्षत्र: {p['nakshatra']}", f"चंद्रमा: {p['moon_sign']} राशि में"]
    return dict(kind="panchang", title="आज का पंचांग", rows=rows, text=text)

def plan(day):
    p = panchang.compute(day)
    d = date.fromisoformat(p["date"])
    ranges = panchang.sankranti_ranges(d.year)
    facts = "\n".join(f"- {s}: चंद्रमा {p['houses'][s]['moon_house']}वें भाव ({HOUSE[p['houses'][s]['moon_house'] - 1]}); "
                      f"स्वामी {p['houses'][s]['lord']} {p['houses'][s]['lord_house']}वें भाव "
                      f"({HOUSE[p['houses'][s]['lord_house'] - 1]})" for s in SIGNS)
    prompt = (f"आज {p['label']}, {p['vaar']} का दैनिक राशिफल लिखिए, एक शांत, प्रेम से समझाने वाले कथावाचक की तरह। "
              f"पंचांग (गणना से, बदलिए मत): {p['paksha']} {p['tithi']}, {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में"
              + (f" ({' और '.join(p['with_moon'])} के साथ)" if p["with_moon"] else "") + "। "
              f"हर राशि के लिए यही असली भाव-स्थिति है:\n{facts}\n"
              "केवल JSON लौटाइए, दो कुंजियाँ। कुंजी rashi: ठीक इन बारह हिंदी कुंजियों वाला object: " + ", ".join(SIGNS) + "। "
              "हर मान एक object: vani = दो छोटे, गर्मजोशी भरे हिंदी वाक्य (कुल 12–28 शब्द), जो ऊपर दिए भाव पर आधारित हों "
              "(जैसे 'चंद्रमा आपके सातवें भाव में है, इसलिए साथी और साझेदारी पर ध्यान रहेगा।'), राशि का नाम मत लिखिए, अंक नहीं; "
              "line = कार्ड के लिए 4–8 शब्द का सार; upay = इनमें से ठीक एक, अक्षरशः: " + " / ".join(UPAY) + "; "
              "rang = इनमें से ठीक एक: " + ", ".join(RANG) + "। "
              f"कुंजी {BIRTHDAY}: जिनका आज जन्मदिन है, उनके लिए object, ठीक दो कुंजियाँ {DO} और {DONT}, "
              "हर एक ठीक दो छोटे (5–9 शब्द) सामान्य, स्नेह भरे हिंदी सुझावों की list। "
              "मना है: डराना, अशुभ, रत्न या नग पहनने का फायदा, दवा-इलाज, पैसा-निवेश या कानूनी सलाह, पक्का वादा, "
              "ऊपर न दी गई कोई ग्रह-स्थिति। हर राशि का संदेश अलग हो।")
    try:
        values, bday = _check(_ask(prompt))
    except ValueError:
        values, bday = _check(_ask(prompt))
    out = dict(title=f"{p['label']} का राशिफल", continuity=p["label"], sources=[], long=[],
               disclosure="परंपरा और पंचांग पर आधारित, मनोरंजन हेतु; सटीक फल जन्म-कुंडली से देखा जाता है।",
               panchang={k: p[k] for k in ("date", "label", "vaar", "paksha", "tithi", "parv", "nakshatra", "moon_sign", "with_moon")},
               parts=[])
    for part, (key, signs, rng) in enumerate(PARTS):
        style, text, card = opening(p, part)
        scenes = [dict(kind="hook", style=style, title=card[0], sub=card[1], sub2=card[2], text=text), panchang_scene(p)]
        for sign in signs:
            v = values[sign]
            vani = " ".join(_end(s) for s in re.split(r"(?<=[।!?])\s*", v["vani"]) if s.strip())
            scenes.append(dict(kind="sign", sign=sign, line=v["line"].strip().rstrip("।."), upay=v["upay"], rang=v["rang"],
                               letters=panchang.NAME_LETTERS[sign], dates=ranges[sign],
                               text=f"{sign} राशि वालों, {vani} उपाय, {UPAY[v['upay']]}। शुभ रंग, {v['rang']}।"))
        if part == 1:
            scenes.append(dict(kind="birthday", do=[_end(x) for x in bday[DO]], dont=[_end(x) for x in bday[DONT]],
                               text="जिनका आज जन्मदिन है, उन्हें ढेरों शुभकामनाएँ। आज क्या करें? " + " ".join(map(_end, bday[DO])) +
                                    " और क्या न करें? " + " ".join(map(_end, bday[DONT]))))
        other = "तुला से मीन तक का राशिफल, अगले वीडियो में।" if part == 0 else "मेष से कन्या तक का राशिफल, पिछले वीडियो में देखिए।"
        scenes.append(dict(kind="end", title="सबके लिए आज का उपाय", rows=[p["upay"], other.rstrip("।"), p["jaykara"] + "!"],
                           text=f"और आज का, सबके लिए उपाय… {p['upay']}। {other} अपनी राशि कमेंट में लिखिए। {p['jaykara']}!"))
        for i, s in enumerate(scenes):
            s.update(image=f"@{key}-{i}", mood="normal")
        out[key] = scenes
        title = f"आज का राशिफल {p['label']} — {rng.replace(' तक', '')}" + (" + जन्मदिन विशेष" if part else "")
        out["parts"].append(dict(file=f"short-{part + 1}.mp4", key=key, title=title, signs=signs))
    out["short_title"] = out["parts"][0]["title"]
    out["description"] = (f"{p['label']}, {p['vaar']} — {p['paksha']} {p['tithi']}" + (f" ({p['parv_name']})" if p["parv"] else "") +
                          f", {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में।\n"
                          "भाग 1: मेष से कन्या | भाग 2: तुला से मीन + जन्मदिन विशेष।\n"
                          f"सबके लिए उपाय: {p['upay']}।\n\n🎂 जन्मदिन — क्या करें: " + " ".join(map(_end, bday[DO])) +
                          " क्या न करें: " + " ".join(map(_end, bday[DONT])))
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

def _base(c1, c2, seed):
    import numpy as np
    yy, xx = np.mgrid[0:1920, 0:1080]
    r = np.sqrt(((xx - 540) / 900) ** 2 + ((yy - 700) / 1100) ** 2).clip(0, 1)[..., None]
    im = Image.fromarray((np.array(_hex(c2)) * (1 - r) + np.array(_hex(c1)) * r).astype("uint8"))
    d = ImageDraw.Draw(im, "RGBA")
    for k, rad in enumerate((250, 225, 190)):
        d.ellipse((540 - rad, 640 - rad, 540 + rad, 640 + rad), outline=(255, 215, 140, 90 - k * 20), width=4)
    for k in range(24):
        t = 2 * math.pi * k / 24
        x, y = 540 + 250 * math.cos(t), 640 + 250 * math.sin(t)
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 220, 150, 140))
    rng = np.random.default_rng(seed)
    glow = Image.new("RGBA", im.size)
    g = ImageDraw.Draw(glow)
    for _ in range(70):
        x, y, s = rng.uniform(80, 1000), rng.uniform(120, 1800), rng.uniform(2, 6)
        g.ellipse((x - s, y - s, x + s, y + s), fill=(255, 236, 190, int(rng.uniform(60, 170))))
    glow = glow.filter(ImageFilter.GaussianBlur(1.2))
    im.paste(glow, (0, 0), glow)
    return im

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
    _text(d, (540, 200), "आज का राशिफल", 54, "#ffe3a3")
    _text(d, (540, 268), f"{label} — {vaar}", 38, "#fff3d6")

def _footer(d, both=True):
    lines = FOOTER if both else FOOTER[1:]
    for k, line in enumerate(lines):
        _text(d, (540, 1700 - 50 * (len(lines) - 1 - k)), line, 28, "#f3e6cc")

def _box_rows(d, rows, top, size=44):
    items = [_fit(d, row, size, 820, 2) for row in rows]
    step, gap = size + 22, 46
    height = 80 + sum(step * len(lines) for lines, _ in items) + gap * (len(items) - 1)
    d.rounded_rectangle((90, top, 990, top + height), 40, fill=(0, 0, 0, 115))
    y = top + 40 + step / 2
    for lines, s in items:
        for l in lines:
            _text(d, (540, y), l, s, "white")
            y += step
        y += gap

def draw_card(scene, path, label, vaar, seed=0):
    kind = scene["kind"]
    im = _base(*COLORS[scene["sign"] if kind == "sign" else kind], seed)
    d = ImageDraw.Draw(im, "RGBA")
    _header(d, label, vaar)
    if kind == "sign":
        d.text((540, 500), SYMBOLS[scene["sign"]], font=ImageFont.truetype(SYMBOL_FONT, 120), fill="#ffe3a3",
               anchor="mm", stroke_width=3, stroke_fill="#00000099")
        _text(d, (540, 700), scene["sign"], 140, "white", 4)
        d.rounded_rectangle((90, 860, 990, 1050), 30, fill=(255, 225, 160, 40), outline=(255, 215, 140, 150), width=2)
        _text(d, (540, 905), "नाम अक्षर", 34, "#ffe3a3")
        _text(d, (540, 960), scene["letters"], 42, "white")
        _text(d, (540, 1015), "जन्म तारीख (सूर्य अनुसार): " + scene["dates"], 30, "#fff3d6")
        d.rounded_rectangle((90, 1100, 990, 1540), 40, fill=(0, 0, 0, 115))
        rows, size = _fit(d, scene["line"], 48, 820, 3)
        for k, l in enumerate(rows):
            _text(d, (540, 1170 + k * 66), l, size, "white")
        y = 1170 + len(rows) * 66 + 40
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
        d.rounded_rectangle((90, top, 990, top + 60 + (size + 18) * len(rows)), 34, fill=(0, 0, 0, 115))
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
            d.rounded_rectangle((90, top, 990, top + h), 36, fill=(0, 0, 0, 115))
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
