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
PARTS = (("short", SIGNS, "मेष से मीन तक"),)   # owner: one Short with all twelve signs (under 3 minutes)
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
        if not _hindi(v.get("vani"), 4, 11) or len(sentences) > 2:
            raise ValueError("Invalid Hindi reading for " + sign)
        if not _hindi(v.get("line"), 3, 9) or v.get("upay") not in UPAY or v.get("rang") not in RANG:
            raise ValueError("Invalid card line, upay or colour for " + sign)
    bday = data.get(BIRTHDAY)
    if not isinstance(bday, dict) or not all(isinstance(bday.get(k), list) and 1 <= len(bday[k]) <= 2 and all(_hindi(x, 3, 9) for x in bday[k]) for k in (DO, DONT)):
        raise ValueError("Birthday section needs one Hindi line each for करें and न करें")
    return values, {k: bday[k][:1] for k in (DO, DONT)}   # one line each keeps the Short under 3 minutes

def _end(x):
    return x.strip().rstrip("।.!?") + "।"

def opening(p, part=0):
    """Deterministic opening (no AI): A / B / C rotate by date; parv days prefer A."""
    d = date.fromisoformat(p["date"])
    style = "A" if p["parv"] else "ABC"[d.toordinal() % 3]
    rng = PARTS[part][2]
    moon, nak = p["moon_sign"], p["nakshatra"]
    graha = p["with_moon"][0] if p["with_moon"] else None
    day_name = p["parv_name"] or p["vaar"]
    if style == "A":
        text = f"प्रिय भक्तों, आज {day_name} है। {rng}, सुनिए अपनी राशि का हाल।"
        card = (f"आज {day_name}", "दिन की शुभ शुरुआत", "क्या आज मनोकामना पूरी होने का संकेत है?")
    elif style == "B":
        if graha:
            text = f"प्रिय भक्तों, आज चंद्रमा, {graha} के साथ {moon} राशि में है। {rng}, किसके लिए आज का दिन खास है?"
            card = (f"{panchang.BHAV[graha]} का योग", f"चंद्रमा + {graha}, {moon} राशि में", "किसके लिए आज का दिन सबसे खास?")
        else:
            text = f"प्रिय भक्तों, आज चंद्रमा {moon} राशि में है। {rng}, किसके लिए आज का दिन खास है?"
            card = (f"चंद्रमा {moon} राशि में", f"{nak} नक्षत्र", "किसके लिए आज का दिन सबसे खास?")
    else:
        groups = panchang.planet_groups(p, 2)
        if graha:
            head = f"चंद्रमा + {graha}"
        else:
            head = f"चंद्रमा {moon} राशि में"
        # spoken short so every sentence gets its 1 s rest; the planet groups stay on the card
        text = f"सुप्रभात प्रभु-भक्तों! आज चंद्रमा {moon} राशि में है। {rng}, सुनिए अपनी राशि का हाल।"
        card = ("सुप्रभात!", head, " | ".join(groups))
    return style, text, card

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
              "हर मान एक object: vani = ठीक एक छोटा, गर्मजोशी भरा हिंदी वाक्य (5–8 शब्द), जो ऊपर दिए भाव पर आधारित हो "
              "(जैसे 'सातवें भाव का चंद्रमा, साझेदारी में मिठास।'), राशि का नाम मत लिखिए, अंक नहीं; "
              "line = कार्ड के लिए 4–8 शब्द का सार; upay = इनमें से ठीक एक, अक्षरशः: " + " / ".join(UPAY) + "; "
              "rang = इनमें से ठीक एक: " + ", ".join(RANG) + "। "
              f"कुंजी {BIRTHDAY}: जिनका आज जन्मदिन है, उनके लिए object, ठीक दो कुंजियाँ {DO} और {DONT}, "
              "हर एक में ठीक एक छोटा (4–8 शब्द) सामान्य, स्नेह भरा हिंदी सुझाव, list के रूप में। "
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
                               text=f"{sign} राशि वालों, {vani}"))   # upay and colour on the card only: room for 1 s rests
        if part == len(PARTS) - 1:
            scenes.append(dict(kind="birthday", do=[_end(x) for x in bday[DO]], dont=[_end(x) for x in bday[DONT]],
                               text="जन्मदिन वालों को शुभकामनाएँ! करें, " + " ".join(map(_end, bday[DO])) +
                                    " न करें, " + " ".join(map(_end, bday[DONT]))))
        scenes.append(dict(kind="end", title="सबके लिए आज का उपाय", rows=[p["upay"], "आपका दिन कैसा रहा? राशि कमेंट करें", "कल फिर मिलेंगे", p["jaykara"] + "!"],
                           text=f"आज सबके लिए उपाय, {p['upay']}। आपका दिन कैसा रहा? अपनी राशि के साथ कमेंट में लिखिए। कल फिर मिलेंगे। {p['jaykara']}!"))
        for i, s in enumerate(scenes):
            s.update(image=f"@{key}-{i}", mood="normal")
        out[key] = scenes
        title = f"आज का राशिफल {p['label']} — सभी 12 राशियाँ + जन्मदिन विशेष"
        out["parts"].append(dict(file="short.mp4", key=key, title=title, signs=signs))
    out["short_title"] = out["parts"][0]["title"]
    out["description"] = (f"{p['label']}, {p['vaar']} — {p['paksha']} {p['tithi']}" + (f" ({p['parv_name']})" if p["parv"] else "") +
                          f", {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में।\n"
                          "क्या आप जानते हैं? " + nak_fact(p) + "\n"
                          "मेष से मीन, सभी 12 राशियाँ + जन्मदिन विशेष।\n"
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

def _medallion(im, symbol, cx, cy, rad=185):
    """The sign's symbol, large, in a glowing golden disc at the centre of the solar system."""
    glow = Image.new("RGBA", im.size)
    ImageDraw.Draw(glow).ellipse((cx - rad - 40, cy - rad - 40, cx + rad + 40, cy + rad + 40), fill=(255, 200, 90, 150))
    im.paste(glow.filter(ImageFilter.GaussianBlur(35)), (0, 0), glow.filter(ImageFilter.GaussianBlur(35)))
    disc = _sphere(rad * 2, "#f6b93b", (.25, .3))
    im.paste(disc, (cx - rad, cy - rad), disc)
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(255, 245, 210, 255), width=6)
    d.ellipse((cx - rad + 18, cy - rad + 18, cx + rad - 18, cy + rad - 18), outline=(120, 50, 0, 200), width=3)
    d.text((cx, cy + 8), symbol, font=ImageFont.truetype(SYMBOL_FONT, 250), fill="#5a1a00", anchor="mm",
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

def draw_card(scene, path, label, vaar, seed=0):
    kind = scene["kind"]
    im = _base(*COLORS[scene["sign"] if kind == "sign" else kind], seed, kind)
    if kind == "sign":
        _medallion(im, SYMBOLS[scene["sign"]], *SUN_AT["sign"])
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
