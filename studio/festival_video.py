"""Festival / vrat videos: one Short (9:16, about 1 minute) and one long video (16:9, 5-8 min)
for a calendar event from festivals.py, on that festival's own moving background (festival_scene.py) and four
real pictures (with Kaggle real-motion clips in the long video when they are back in time), with the channel's
narrator (bhakti_voice) and the synthesized music bed (no copyrighted music).

The script is written by the AI ONLY from facts the panchang produced (name, date, tithi,
deity, kind). Guard rails, checked on the reply (one rewrite, then stop):
  - no clock times / muhurat (they are not verified here)
  - no shloka / chaupai quotes (scripture text only from a verified source)
  - no guaranteed results ("पक्का", "गारंटी", "निश्चित रूप से" ...)
Output folder: short.mp4, long.mp4, thumbnail.jpg, youtube.txt, script.json, quality.json.
Nothing is uploaded to YouTube.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import textwrap
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import festival_scene
import festivals

FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
SYMBOL_FONT = "/usr/share/fonts/truetype/noto/NotoSansSymbols-Bold.ttf"
SYMBOLS = dict(zip(festivals.SIGNS, "♈♉♊♋♌♍♎♏♐♑♒♓"))
FPS = 30
HOOK = 3.2          # opening card: festival name + the shubh rashis
END = 2.0           # closing card: jaykara + footer (over the music bed's ॐ and bell)
ASK = "किन राशियों के लिए विशेष शुभ?"
SHUBH = "इन राशियों के लिए विशेष शुभ"
FOOTER = "गोचर अनुसार | सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है"
JAYKARA = {"shiv": "हर हर महादेव", "vishnu": "जय श्री हरि", "krishna": "जय श्री कृष्ण", "ram": "जय श्री राम",
           "hanuman": "जय बजरंगबली", "devi": "जय माता दी", "ganesh": "गणपति बप्पा मोरया", "lakshmi": "जय माँ लक्ष्मी",
           "saraswati": "जय माँ सरस्वती", "diwali": "जय माँ लक्ष्मी", "holi": "होली की हार्दिक शुभकामनाएँ",
           "chandra": "जय चंद्र देव", "surya": "जय सूर्य देव", "pitru": "पितरों को सादर नमन", "ganga": "हर हर गंगे",
           "guru": "जय गुरुदेव", "jagannath": "जय जगन्नाथ", "rakhi": "रक्षाबंधन की हार्दिक शुभकामनाएँ",
           "buddha": "बुद्ध पूर्णिमा की शुभकामनाएँ", "mahavir": "जय महावीर", "prakash": "प्रकाश पर्व की लख-लख बधाइयाँ",
           "grahan": "श्रद्धा से जप और दान करें"}
SHORT_WORDS = (55, 80)      # owner (15 Dec): the Short at most 50 s
SHORT_MAX = 50.0
LONG_WORDS = (650, 1150)
FORBIDDEN = [
    (re.compile(r"\d{1,2}\s*[:.]\s*\d{2}|\d+\s*बजे|बजकर|मुहूर्त\s*(?:है|रहेगा|होगा)\s*\d"), "समय/मुहूर्त"),
    (re.compile(r"॥|\|\|"), "श्लोक/चौपाई"),
    (re.compile(r"गारंटी|पक्का\s+(?:मिलेगा|होगा)|निश्चित\s+रूप\s+से|100\s*%|ज़रूर\s+मिलेगा|जरूर\s+मिलेगा"), "गारंटी वाला दावा"),
]


UPAY_FORBIDDEN = re.compile(r"रत्न|पुखराज|नीलम|दवा|इलाज|लॉटरी|निवेश|शेयर|वरना")


def facts(events):
    main = events[0]
    return {"date": main["date"], "label": _label(main["date"]), "vaar": main["vaar"], "name": main["name"],
            "kind": main["kind"], "theme": main["theme"], "tithi": main["tithi"], "note": main.get("note", ""),
            "also": [e["name"] for e in events[1:]], "status": main["status"], "source": main["source"],
            "shubh_rashi": festivals.shubh_rashi(main["date"])[0], "shubh_basis": festivals.shubh_rashi(main["date"])[1]}


def _label(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {festivals.MONTHS[m - 1]} {y}"


def prompt(f):
    also = f"उसी दिन: {', '.join(f['also'])}।" if f["also"] else ""
    return textwrap.dedent(f"""
    आप एक सरल, श्रद्धापूर्ण हिंदी भक्ति चैनल के लेखक हैं। नीचे दिए तथ्यों से ही वीडियो स्क्रिप्ट लिखिए।
    तथ्य (पंचांग गणना से, इन्हें बदलिए मत):
      पर्व: {f['name']}
      तारीख: {f['label']}, {f['vaar']}
      तिथि: {f['tithi']}
      {also}
      {f['note']}
      गोचर अनुसार विशेष शुभ राशियाँ (दिल्ली पंचांग, {f['shubh_basis']}): {', '.join(f['shubh_rashi'])}
    नियम:
    - कोई घड़ी का समय, मुहूर्त का समय या "इतने बजे" मत लिखिए (वह यहाँ सत्यापित नहीं है)। कहिए "अपने स्थानीय पंचांग से मुहूर्त देख लें"।
    - कोई श्लोक, चौपाई या ग्रंथ का उद्धरण मत लिखिए; केवल प्रचलित नाम-मंत्र (जैसे "ॐ नमः शिवाय") ठीक हैं।
    - कोई गारंटी या पक्का फल मत बताइए ("पक्का मिलेगा", "निश्चित रूप से") — "माना जाता है", "परंपरा है" कहिए।
    - भाषा सरल, आदरपूर्ण, बोलचाल की हिंदी। किसी दूसरे धर्म या परंपरा की निंदा नहीं।
    - शुरुआत के पास एक पंक्ति में बताइए: "गोचर अनुसार इस दिन {', '.join(f['shubh_rashi'])} राशि वालों के लिए यह पर्व विशेष शुभ माना जाता है; बाकी सभी राशियाँ भी श्रद्धा से पूजा करें।" इन राशियों के सिवा कोई और राशि मत जोड़िए, और किसी राशि का अलग फल मत बताइए।
    - सेहत से जुड़ी बात हो तो कहिए कि व्रत अपनी सेहत के अनुसार रखें।
    जिज्ञासा और अंदाज़ (दर्शक अंत तक रुके):
    - "hook": एक छोटा सवाल (8 से 14 शब्द, अंत में "?"), जो सुनते ही जानने की इच्छा जगाए — केवल ऊपर के तथ्यों से
      (पर्व, तिथि, वार का संयोग, विशेष शुभ राशियाँ)। कोई नई या मनगढ़ंत बात नहीं, कोई डर नहीं।
      जैसे: "{f['name']} पर किन राशियों के लिए बन रहा है विशेष शुभ संयोग?"
    - short और long दोनों की पहली पंक्ति यही hook हो; फिर पर्व और तारीख।
    - शुरू में कहिए "अंत में बताएँगे इस दिन का एक सरल उपाय", और अंत से पहले सचमुच एक सरल, पारंपरिक उपाय बताइए
      (दीप, दान, जप, सेवा जैसा; कोई रत्न, दवा, पैसे का वादा नहीं)।
    - title और short_title भी जिज्ञासा वाले सवाल हों (डराने वाले नहीं, झूठा वादा नहीं)।
    - अंदाज़ अनुभवी पंडित जी के प्रवचन जैसा: "भक्तों", "देखिए", "ध्यान दीजिए" जैसे संबोधन, छोटे वाक्य, बीच-बीच में ठहराव।
    केवल JSON लौटाइए:
    {{"hook": "जिज्ञासा जगाने वाला सवाल?",
      "title": "YouTube शीर्षक (60 अक्षर तक, तारीख सहित)",
      "short_title": "Short का शीर्षक (50 अक्षर तक)",
      "description": "3-4 वाक्य का विवरण",
      "tags": ["10 से 15 हिंदी/अंग्रेज़ी टैग"],
      "short": [{{"text": "बोलने की पंक्ति", "caption": "स्क्रीन पर 3-6 शब्द"}}],
      "long": [{{"chapter": "अध्याय का नाम", "text": "बोलने की पंक्ति", "caption": "स्क्रीन पर 3-6 शब्द"}}]}}
    short: 5-6 पंक्तियाँ, कुल {SHORT_WORDS[0]}-{SHORT_WORDS[1]} शब्द (50 सेकंड से कम): शुरुआत में ही पर्व और तारीख, फिर महत्व, 2-3 सरल बातें क्या करें, अंत में जयकारा।
    long: 28-40 पंक्तियाँ, कुल {LONG_WORDS[0]}-{LONG_WORDS[1]} शब्द (5-8 मिनट), अध्याय: "परिचय", "महत्व और कथा-सार", "पूजा विधि", "क्या करें, क्या न करें", "समापन"।
    """).strip()


def check(p):
    """Problems in an AI script (empty list = OK)."""
    bad = []
    for key, (lo, hi) in (("short", SHORT_WORDS), ("long", LONG_WORDS)):
        lines = p.get(key) or []
        if not lines or not all(isinstance(x, dict) and x.get("text") for x in lines):
            bad.append(f"{key}: पंक्तियाँ नहीं")
            continue
        words = sum(len(x["text"].split()) for x in lines)
        if not lo * .85 <= words <= hi * 1.15:
            bad.append(f"{key}: {words} शब्द")
    text = json.dumps(p, ensure_ascii=False)
    for rx, why in FORBIDDEN:
        if rx.search(text):
            bad.append(why)
    hook = p.get("hook")
    if not isinstance(hook, str) or not hook.strip().endswith("?") or not 5 <= len(hook.split()) <= 18:
        bad.append("hook: 5-18 शब्द का सवाल चाहिए")
    import rashifal
    bait = " ".join(str(p.get(k, "")) for k in ("hook", "title", "short_title"))
    if any(w in bait for w in rashifal.FORBIDDEN):
        bad.append("hook/शीर्षक में डर या वादे वाला शब्द")
    if UPAY_FORBIDDEN.search(text):
        bad.append("उपाय में रत्न/दवा/पैसे की बात")
    for k in ("title", "short_title", "description"):
        if not isinstance(p.get(k), str) or not p[k].strip():
            bad.append(f"{k} खाली")
    return bad


CHAPTERS = (("परिचय", "पर्व, तारीख, तिथि और विशेष शुभ राशियाँ; अंत में सरल उपाय बताने का वादा"),
            ("महत्व और कथा-सार", "पर्व का महत्व और प्रचलित कथा का सरल सार (कोई श्लोक-उद्धरण नहीं)"),
            ("पूजा विधि", "घर पर सरल पूजा के चरण (समय नहीं, स्थानीय पंचांग देखने को कहें)"),
            ("क्या करें, क्या न करें", "व्यावहारिक बातें, व्रत सेहत के अनुसार; एक सरल पारंपरिक उपाय"),
            ("समापन", "भाव भरा समापन, शुभकामना और जयकारा"))


def _long_by_chapters(f, ask):
    """The long script in five small requests (same facts and rules), for writers with a short answer limit."""
    rules = prompt(f).split("केवल JSON लौटाइए:")[0]
    out = []
    for name, about in CHAPTERS:
        lines = []
        for _ in range(2):                    # a broken or empty answer: ask for that chapter once more
            try:
                part = ask(rules + textwrap.dedent(f"""
                अब केवल लंबे वीडियो का एक अध्याय लिखिए: "{name}" — {about}।
                6-8 पंक्तियाँ, हर पंक्ति 22-30 शब्द (कुल 150-220 शब्द), पंडित जी के प्रवचन जैसे अंदाज़ में।
                केवल JSON लौटाइए: {{"long": [{{"chapter": "{name}", "text": "बोलने की पंक्ति", "caption": "स्क्रीन पर 3-6 शब्द"}}]}}
                """))
            except (RuntimeError, ValueError) as exc:
                print(f"Chapter {name}: no usable answer ({str(exc)[:60]})", flush=True)
                continue
            lines = [x for x in (part or {}).get("long") or [] if isinstance(x, dict) and x.get("text")]
            if lines:
                break
        for x in lines:
            x["chapter"] = name
        out += lines
    return out


def write_script(f, ask=None):
    ask = ask or _ask
    base = prompt(f)
    reply = ask(base)
    problems = check(reply)
    if problems:
        print("Script needs one rewrite: " + ", ".join(problems), flush=True)
        if any(x.startswith("long:") for x in problems) and isinstance(reply, dict) and reply.get("short"):
            # a short-answer writer (the backup models stop near 4000 tokens): the long video chapter by chapter
            reply["long"] = _long_by_chapters(f, ask)
            problems = check(reply)
            print("Long script written chapter by chapter" + (": " + ", ".join(problems) if problems else ""), flush=True)
    if problems:
        reply = ask(base + "\n\nपिछले उत्तर में ये कमियाँ थीं, इन्हें ठीक करके पूरा JSON फिर से दीजिए: " + "; ".join(problems)
                    + "".join(_length_help(x) for x in problems))
        problems = check(reply)
    if problems:
        raise ValueError("Festival script failed the checks: " + ", ".join(problems))
    return reply


def _length_help(problem):
    """A word-count problem spelled out, so the rewrite knows exactly how much to add."""
    m = re.match(r"(short|long): (\d+) शब्द", problem)
    if not m:
        return ""
    key, have = m.group(1), int(m.group(2))
    lo, hi = SHORT_WORDS if key == "short" else LONG_WORDS
    rows = "5-6 पंक्तियाँ, हर पंक्ति 10-15 शब्द" if key == "short" else "28-40 पंक्तियाँ, हर पंक्ति 22-30 शब्द"
    return f"\n- {key} में अभी {have} शब्द हैं; कुल {lo}-{hi} शब्द चाहिए ({rows})। हर पंक्ति पूरी बात कहे।"


GEMINI_RETRY = (30, 90)       # seconds: Gemini "overloaded" (503) / rate limit (429) usually clears within minutes
_GEMINI_DOWN = False          # set once Gemini stays busy through the waits: later calls of this run skip it


def _gemini(text, key, sleep):
    """Each Gemini model in turn (an overloaded one may be alone); waits out a busy spell twice, then gives up
    for the rest of the run. Returns the raw answer or None."""
    import writer
    global _GEMINI_DOWN
    if _GEMINI_DOWN:
        return None
    for wait in (*GEMINI_RETRY, None):
        busy = False
        for model in writer.PLAIN_MODELS:
            try:
                return writer.gemini_plain(text, key, models=(model,))[0]
            except Exception as exc:  # noqa: BLE001
                print(f"Gemini {model} unavailable ({str(exc)[:80]})", flush=True)
                busy = busy or getattr(exc, "code", None) in (429, 500, 503)
        if not busy or wait is None:
            break
        print(f"Gemini busy; trying again in {wait} s", flush=True)
        sleep(wait)
    _GEMINI_DOWN = True
    return None


def _ask(text, sleep=None, parse=None):
    """Gemini first (waiting out a short overload), then Cloudflare, then Sarvam (the channel's existing writers).
    parse: turns the raw answer into a dict (default: the festival script, which has "short"/"long")."""
    import time
    import writer
    key = os.environ.get("GEMINI_API_KEY")
    raw = _gemini(text, key, sleep or time.sleep) if key else None
    if raw is None and os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):
        try:
            raw, _ = writer.cloudflare(text, os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"])
        except Exception as exc:  # noqa: BLE001
            print(f"Cloudflare unavailable ({str(exc)[:80]})", flush=True)
    if raw is None:
        raw, _ = writer.sarvam(text, os.environ["SARVAM_API_KEY"])
    p = (parse or writer._json_from)(raw)
    if not isinstance(p, dict):
        raise ValueError("AI reply had no JSON")
    return p


# ---------- drawing ----------

def _font(size):
    return ImageFont.truetype(FONT, size)


def _wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if draw.textlength(nxt, font=font) <= width or not cur:
            cur = nxt
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _sym(size):
    return ImageFont.truetype(SYMBOL_FONT, size)


def _fit(draw, text, width, size, low, rows=2):
    """The biggest font (size down to low) that wraps text into at most `rows` lines of `width`."""
    while True:
        lines = _wrap(draw, text, _font(size), width)
        if len(lines) <= rows or size <= low:
            return lines, _font(size)
        size -= 4


def _gold(size):
    """Vertical gold gradient (light cream top -> saffron bottom), RGB."""
    y = np.linspace(0, 1, size)[:, None, None]
    top, mid, low = np.array((255, 247, 200)), np.array((255, 205, 70)), np.array((235, 120, 20))
    g = np.where(y < .5, top + (mid - top) * (y / .5), mid + (low - mid) * ((y - .5) / .5))
    return g


def bold_text(im, xy, text, font, gold=True, fill=(255, 255, 255), stroke=None, glow=(255, 150, 30), anchor="mm"):
    """Big striking text: soft coloured glow, thick dark outline, gold gradient (or flat) fill."""
    stroke = max(3, font.size // 14) if stroke is None else stroke
    d = ImageDraw.Draw(im)
    box = d.textbbox(xy, text, font=font, anchor=anchor, stroke_width=stroke)
    pad = font.size // 2
    x0, y0 = int(box[0]) - pad, int(box[1]) - pad
    w, h = int(box[2] - box[0]) + 2 * pad, int(box[3] - box[1]) + 2 * pad
    at = (xy[0] - x0, xy[1] - y0)
    if glow:
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).text(at, text, font=font, anchor=anchor, fill=255, stroke_width=stroke * 2)
        m = m.filter(ImageFilter.GaussianBlur(font.size / 7)).point(lambda v: int(v * .85))
        g = Image.new("RGBA", (w, h), glow + (0,))
        g.putalpha(m)
        im.alpha_composite(g, (x0, y0))
    outline = Image.new("RGBA", (w, h))
    od = ImageDraw.Draw(outline)
    od.text((at[0] + stroke * .6, at[1] + stroke * .9), text, font=font, anchor=anchor, fill=(0, 0, 0, 150),
            stroke_width=stroke, stroke_fill=(0, 0, 0, 150))              # drop shadow
    od.text(at, text, font=font, anchor=anchor, fill=(40, 8, 0, 255), stroke_width=stroke, stroke_fill=(40, 8, 0, 255))
    im.alpha_composite(outline, (x0, y0))
    m = Image.new("L", (w, h))
    ImageDraw.Draw(m).text(at, text, font=font, anchor=anchor, fill=255)
    if gold:
        arr = np.zeros((h, w, 3))
        arr[:] = _gold(h)
        face = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    else:
        face = Image.new("RGBA", (w, h), fill + (255,))
    face.putalpha(m)
    im.alpha_composite(face, (x0, y0))


def _pill(im, center, text, font, fill=(170, 22, 12), edge=(255, 214, 120)):
    d = ImageDraw.Draw(im)
    tw = d.textlength(text, font=font)
    cx, cy = center
    pw, ph = tw / 2 + font.size * .7, font.size * .82
    d.rounded_rectangle((cx - pw, cy - ph, cx + pw, cy + ph), radius=int(ph), fill=fill + (235,), outline=edge + (255,),
                        width=max(3, font.size // 14))
    d.text((cx, cy), text, font=font, anchor="mm", fill=(255, 255, 255, 255))


def rashi_chips(im, box, shubh, cols, names=True, only_shubh=False):
    """The zodiac as chips in `box` (x0, y0, x1, y1): the shubh signs glow gold and are bigger, the rest dim.
    only_shubh draws just the shubh signs (the slim strip during the video)."""
    signs = [s for s in festivals.SIGNS if s in shubh] if only_shubh else festivals.SIGNS
    x0, y0, x1, y1 = box
    rows = -(-len(signs) // cols)
    cw, rh = (x1 - x0) / cols, (y1 - y0) / rows
    r = min(cw, rh * (.62 if names else .9)) * .42
    glow = Image.new("RGBA", im.size)
    gd = ImageDraw.Draw(glow)
    chips = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(chips)
    nf = _font(max(18, int(r * .62)))
    for i, s in enumerate(signs):
        row, col = divmod(i, cols)
        n_row = min(cols, len(signs) - row * cols)
        cx = x0 + (x1 - x0 - n_row * cw) / 2 + (col + .5) * cw
        cy = y0 + row * rh + (rh * .42 if names else rh / 2)
        good = s in shubh
        rr = r * (1.0 if good else .74)
        if good:
            gd.ellipse((cx - rr * 1.45, cy - rr * 1.45, cx + rr * 1.45, cy + rr * 1.45), fill=(255, 170, 40, 170))
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 205, 80, 255), outline=(120, 30, 0, 255),
                      width=max(3, int(rr * .09)))
            d.ellipse((cx - rr * .82, cy - rr * .82, cx + rr * .82, cy + rr * .82), outline=(255, 245, 200, 200),
                      width=max(2, int(rr * .05)))
            d.text((cx, cy + rr * .04), SYMBOLS[s], font=_sym(int(rr * 1.15)), anchor="mm", fill=(90, 15, 0, 255))
            if names:
                d.text((cx, cy + rr + nf.size * .85), s, font=nf, anchor="mm", fill=(255, 240, 190, 255),
                       stroke_width=max(2, nf.size // 9), stroke_fill=(30, 5, 0, 255))
        else:
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(20, 10, 30, 150), outline=(255, 255, 255, 70),
                      width=max(2, int(rr * .06)))
            d.text((cx, cy + rr * .04), SYMBOLS[s], font=_sym(int(rr * 1.1)), anchor="mm", fill=(255, 255, 255, 110))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(max(6, r * .35))))
    im.alpha_composite(chips)


def _scrim(w, h, top=0, bottom=150, mid=None):
    """A vertical dark gradient so bold text always reads over a bright background."""
    y = np.linspace(0, 1, h)[:, None]
    a = top + (bottom - top) * y if mid is None else np.where(y < .5, top + (mid - top) * y * 2, mid + (bottom - mid) * (y - .5) * 2)
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 3] = np.broadcast_to(a, (h, w)).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _ask_lines(draw, ask, width, size, low):
    """The question on the poster in at most 2 lines, else the fixed question."""
    lines, font = _fit(draw, ask, width, size, low)
    if len(lines) > 2:
        lines, font = _fit(draw, ASK, width, size, low)
    return lines, font


def poster(w, h, f, scrim=True, ask=None):
    """The festival's bold card (transparent): date ribbon, huge gold name, the question, the 12 rashi chips with
    the shubh ones glowing, and the basis line. Used for the thumbnails and the videos' opening hook."""
    # thumbnails: a darker scrim; in the videos a light one, so the background keeps visibly rotating behind
    im = (_scrim(w, h, 15, 150, 45) if scrim == "light" else _scrim(w, h, 60, 200, 110) if scrim
          else Image.new("RGBA", (w, h)))
    d = ImageDraw.Draw(im)
    wide = w > h
    u = h / 720 if wide else w / 1080                     # one unit = 1 px of the 1280x720 / 1080x1920 design
    shubh = f["shubh_rashi"]
    if wide:
        _pill(im, (w / 2, 62 * u), f"{f['label']} | {f['vaar']}", _font(int(38 * u)))
        lines, font = _fit(d, f["name"], w * .92, int(150 * u), int(84 * u))
        y = (205 if len(lines) == 1 else 160) * u
        for line in lines:
            bold_text(im, (w / 2, y), line, font)
            y += font.size * 1.12
        qlines, qf = _ask_lines(d, ask or ASK, w * .94, int(54 * u), int(40 * u))
        qy = max(y + 8 * u, (375 if len(qlines) == 1 else 335) * u)
        for line in qlines:
            bold_text(im, (w / 2, qy), line, qf, gold=False, fill=(255, 255, 255), glow=(220, 30, 20))
            qy += qf.size * 1.12
        rashi_chips(im, (30 * u, 430 * u, w - 30 * u, 640 * u), shubh, cols=12)
        d.text((w / 2, 685 * u), FOOTER, font=_font(int(24 * u)), anchor="mm", fill=(255, 255, 255, 210),
               stroke_width=2, stroke_fill=(0, 0, 0, 200))
    else:
        _pill(im, (w / 2, 260 * u), f"{f['label']} | {f['vaar']}", _font(int(52 * u)))
        lines, font = _fit(d, f["name"], w * .9, int(170 * u), int(96 * u), rows=3)
        y = 470 * u
        for line in lines:
            bold_text(im, (w / 2, y), line, font)
            y += font.size * 1.12
        y += 40 * u
        if ask:
            qlines, af = _ask_lines(d, ask, w * .92, int(80 * u), int(56 * u))
        else:
            qlines, af = ("किन राशियों के लिए", "विशेष शुभ?"), _font(int(80 * u))
        for line in qlines:
            bold_text(im, (w / 2, y), line, af, gold=False, fill=(255, 255, 255), glow=(220, 30, 20))
            y += af.size * 1.15
        rashi_chips(im, (50 * u, y + 20 * u, w - 50 * u, y + 760 * u), shubh, cols=4)
        d.text((w / 2, 1800 * u), "गोचर अनुसार", font=_font(int(34 * u)), anchor="mm", fill=(255, 255, 255, 220),
               stroke_width=2, stroke_fill=(0, 0, 0, 200))
        d.text((w / 2, 1850 * u), "सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है", font=_font(int(30 * u)), anchor="mm",
               fill=(255, 255, 255, 200), stroke_width=2, stroke_fill=(0, 0, 0, 200))
    return im


def end_card(w, h, f):
    im = _scrim(w, h, 40, 150)          # light: the rotating background stays visible under the jaykara
    wide = w > h
    u = h / 720 if wide else w / 1080
    d = ImageDraw.Draw(im)
    lines, font = _fit(d, JAYKARA.get(f["theme"], "जय श्री हरि"), w * .9, int((120 if wide else 140) * u), int(70 * u), rows=2)
    y = h / 2 - (len(lines) - 1) * font.size * .56
    for line in lines:
        bold_text(im, (w / 2, y), line, font)
        y += font.size * 1.12
    d.text((w / 2, h - (60 if wide else 160) * u), FOOTER if wide else "सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है",
           font=_font(int((26 if wide else 30) * u)), anchor="mm", fill=(255, 255, 255, 210), stroke_width=2,
           stroke_fill=(0, 0, 0, 200))
    return im


def text_layer(w, h, title, sub, caption, wide, shubh=()):
    """Bold title band at the top, the slim strip of shubh rashis under it, and a big outlined caption low on
    screen (Shorts keep clear of the right column)."""
    im = Image.new("RGBA", (w, h))
    im.alpha_composite(_scrim(w, int(h * .30), 150, 0), (0, 0))
    d = ImageDraw.Draw(im)
    tf, sf, cf = _font(int(h * (.075 if wide else .042))), _font(int(h * (.036 if wide else .021))), _font(int(h * (.068 if wide else .045)))
    usable = w * (.84 if wide else .78)
    x0 = (w - usable) / 2 if wide else w * .06
    cx = w / 2 if wide else x0 + usable / 2
    y = h * .05 + tf.size * .6
    for line in _wrap(d, title, tf, usable)[:2]:
        bold_text(im, (cx, y), line, tf, glow=(255, 140, 20))
        y += tf.size * 1.2
    d.text((cx, y), sub, font=sf, anchor="mm", fill=(255, 255, 255, 235), stroke_width=2, stroke_fill=(0, 0, 0, 200))
    y += sf.size * 1.1
    if shubh:
        lab = _font(int(sf.size * 1.05))
        label = "विशेष शुभ:"
        lw = d.textlength(label, font=lab)
        chip = sf.size * 2.3
        span = lw + 16 + len(shubh) * chip
        sx = cx - span / 2
        d.rounded_rectangle((sx - 18, y, sx + span + 18, y + chip + 8), radius=int(chip / 2), fill=(90, 10, 5, 170),
                            outline=(255, 200, 90, 220), width=2)
        d.text((sx, y + chip / 2 + 4), label, font=lab, anchor="lm", fill=(255, 225, 140, 255))
        rashi_chips(im, (sx + lw + 16, y + 4, sx + span, y + chip + 4), shubh, cols=len(shubh), names=False, only_shubh=True)
    if caption:
        lines = _wrap(d, caption, cf, usable)
        by = h * (.80 if wide else .70)
        for i, line in enumerate(lines):
            bold_text(im, (cx, by + i * cf.size * 1.3), line, cf, gold=False, fill=(255, 255, 255),
                      glow=(0, 0, 0), stroke=max(4, cf.size // 11))
    return im


def thumbnail(dst, f, theme, size=(1280, 720), ask=None):
    w, h = size
    scene = festival_scene.Background(theme, w, h)
    scene.glyph = None                                   # the title takes the centre
    bg = scene.make(4.0).convert("RGBA")
    bg.alpha_composite(poster(w, h, f, ask=ask))
    bg.convert("RGB").save(dst, quality=92)


def _seconds(path):
    with wave.open(str(path)) as wav:
        return wav.getnframes() / wav.getframerate()


JOBS = int(os.environ.get("FESTIVAL_RENDER_JOBS", "2"))   # owner: "1 thik hai" — render in parts at the same time

# Owner: "tyohar videos me Kaggle clips bhi jodo". Four real pictures per festival, from fixed prompts (never written
# by the AI): the festival's place, then four shots. No deity faces (respect, and AI faces of gods look wrong), no
# text. The long 16:9 video gets Kaggle's real-motion clip at the start of each picture's span; the Short (9:16)
# moves the stills with the depth camera. If Cloudflare or Kaggle fail, the video keeps the festival background.
PLACES = {
    "shiv": "a Himalayan Shiva temple with a stone shivling, bel leaves, rudraksha and a brass lamp",
    "vishnu": "a South Indian Vishnu temple with a tall carved gopuram, tulsi plants and oil lamps",
    "krishna": "a Vrindavan Krishna temple courtyard with peacock feathers, flutes and flower swings",
    "ram": "a Shri Ram temple in Ayodhya with saffron flags on its spires, on the bank of the Sarayu",
    "hanuman": "a Hanuman temple with saffron sindoor-coloured walls, a mace emblem and saffron flags",
    "devi": "a Devi temple decorated with red chunri cloth, red hibiscus garlands and a sacred flame",
    "ganesh": "a Ganesh pandal decorated with marigolds, modak sweets on brass plates and banana leaves",
    "lakshmi": "a home shrine for Lakshmi puja with a lotus rangoli, gold coins, kalash and rows of diyas",
    "saraswati": "a Saraswati puja shrine with white lotus flowers, a veena, books and yellow cloth",
    "diwali": "an Indian town street and home at night lit with rows of clay diyas, rangoli and lanterns",
    "holi": "an Indian village square with heaps of bright gulal colour powder, flowers and brass bowls",
    "chandra": "a riverside temple under a bright full moon with devotees offering water to the moon",
    "surya": "a riverbank at sunrise with devotees offering water to the rising sun, sugarcane and fruit baskets",
    "pitru": "a quiet riverside ghat with a simple tarpan offering of water, sesame, kusha grass and a lamp",
    "ganga": "the ghats of Varanasi on the Ganga with floating diyas, bells and an evening aarti glow",
    "guru": "a peaceful ashram courtyard with a banyan tree, a teacher's seat with flowers and devotees",
    "jagannath": "the grand Puri Rath Yatra chariot with red and yellow canopies and huge wooden wheels",
    "rakhi": "a decorated home with rakhi threads, a puja thali with roli, rice and sweets",
    "buddha": "a serene Buddhist stupa with prayer flags, lotus ponds and butter lamps",
    "mahavir": "a white marble Jain temple with intricate carvings, offerings of rice and flowers",
    "prakash": "a gurdwara lit with lamps and lights at night, its golden dome reflected in the sarovar",
    "grahan": "a calm riverside ghat under a darkened sky during an eclipse, devotees chanting with beads",
}
SHOTS = (
    "the outside of {place} at golden dawn, wide view, devotees walking in, marigold garlands",
    "a brass puja thali with a lit diya, flowers and kumkum held in a devotee's hands, {place} softly blurred behind",
    "devotees in traditional clothes praying with folded hands, seen from behind, facing {place}, many lamps glowing",
    "{place}, decorated with marigold garlands, flower rangoli and rows of glowing diyas, quiet and sacred",
)
PICTURE_STYLE = ("Photorealistic cinematic film still, Indian festival, warm natural light, volumetric light, shot on "
                 "35mm cinema lens, film grain, camera pulled back, highly detailed, respectful, no deity faces, "
                 "no text, no letters, no logos, ")
MOTION = ". Gentle natural motion: flickering diya flames, swaying flowers and cloth, slow cinematic camera move, real film."
FESTIVAL_GPU_MINUTES = 45      # Kaggle: ~10 min start + ~3.5 min a clip; clips back later are left out
SLOW = 1.25                    # a clip plays at 0.8x speed
FADE = 0.4                     # crossfade from the clip's last frame into the camera move on the still


def picture_prompts(theme):
    place = PLACES.get(theme, PLACES["vishnu"])
    return [s.format(place=place) for s in SHOTS]


def pictures(theme, work, make=None):
    """Four festival pictures (Cloudflare FLUX). Returns their paths, or [] if they cannot be made today."""
    import media
    lines = [{"image": p} for p in picture_prompts(theme)]
    try:
        (make or (lambda ls: media.make_images(str(work), ls, style=PICTURE_STYLE)))(lines)
        paths = [media.image_file(str(work), x["image"]) for x in lines]
        if all(Path(p).exists() for p in paths):
            return paths
        print("Festival pictures: not all were made; the festival background is used", flush=True)
    except Exception as exc:  # noqa: BLE001 — the video never fails because of the pictures
        print(f"Festival pictures not made ({exc}); the festival background is used", flush=True)
    return []


def wide_still(path):
    """The picture as Kaggle's model wants it: 16:9, 832x480 (centre crop)."""
    import io
    im = Image.open(path).convert("RGB")
    k = max(832 / im.width, 480 / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - 832) // 2, (im.height - 480) // 2
    buf = io.BytesIO()
    im.crop((x, y, x + 832, y + 480)).save(buf, "JPEG", quality=92)
    return buf.getvalue()


def clip_jobs(paths, theme):
    """[(name, 832x480 picture bytes, prompt)] for Kaggle, one per festival picture."""
    prompts = picture_prompts(theme)
    return [(f"parv-{k + 1}", wide_still(p), prompts[k] + MOTION) for k, p in enumerate(paths)]


def prepare(events, where, day):
    """Owner: "pehle bhejo, baad mein jodo" — a day before the video is made, its four pictures are made and sent
    to Kaggle (no waiting). The video reuses the pictures and collects the clips (gpu_prep)."""
    import gpu_prep
    theme = facts(events)["theme"]
    pics = pictures(theme, where)                  # where/img
    return gpu_prep.send("parv", day, clip_jobs(pics, theme), (832, 480), where)


def start_clips(paths, theme, work, run=None, minutes=None, day=None, collect=None):
    """Kaggle only (owner: Hugging Face is kept for the story videos), in the background. Returns wait() which
    gives ({picture index: clip path}, report) once the clips are back or the time is up. The job sent a day early
    (gpu_prep) is collected when it is there for these pictures; otherwise the job is sent now."""
    import threading
    import time
    folder = Path(work) / "gpu"
    holder = {}
    deadline = time.monotonic() + (FESTIVAL_GPU_MINUTES if minutes is None else minutes) * 60

    def go():
        try:
            import gpu_pool
            import gpu_prep
            jobs = clip_jobs(paths, theme)
            early = (collect or gpu_prep.collect)("parv", day, jobs, folder, deadline) if day else None
            holder["report"] = early if early is not None else (run or (lambda j, o, d: gpu_pool.run(
                j, o, d, found=gpu_pool.providers(size=(832, 480), only=("kaggle",)))))(jobs, folder, deadline)   # long video only: free GPU (owner)
        except Exception as exc:  # noqa: BLE001 — never breaks the video
            holder["report"] = {"ok": False, "state": "error", "error": type(exc).__name__}
    th = threading.Thread(target=go, daemon=True)
    if paths:
        th.start()

    def wait():
        if paths:
            th.join(timeout=max(0.0, deadline - time.monotonic()))
        report = holder.get("report") or {"ok": False, "state": "not in time" if paths else "no pictures"}
        made = {k: folder / f"parv-{k + 1}.mp4" for k in range(len(paths))}
        made = {k: f for k, f in made.items() if f.exists() and f.stat().st_size > 2_000}   # an empty file is no clip
        return made, {k: v for k, v in report.items() if k != "clips"}
    return wait


class _PlainMove:
    """Slow zoom and drift when the depth camera (OpenCV) is not there."""

    def __init__(self, img, size, k):
        w, h = size
        im = img.convert("RGB")
        c = max(w / im.width, h / im.height) * 1.12
        self.big = im.resize((round(im.width * c), round(im.height * c)), Image.LANCZOS)
        self.w, self.h, self.k = w, h, k

    def frame(self, u):
        z = 1.0 + .06 * (u if self.k % 2 == 0 else 1 - u)          # push in, or pull back
        cw, ch = self.big.width / 1.12 / z, self.big.height / 1.12 / z   # the window that fills w x h
        drift = (u - .5) * (self.big.width - cw) * .6 * (1 if self.k % 2 else -1)
        cx, cy = (self.big.width - cw) / 2 + drift, (self.big.height - ch) / 2
        return self.big.crop((round(cx), round(cy), round(cx + cw), round(cy + ch))).resize((self.w, self.h), Image.BILINEAR)


def _moves(paths, size, day):
    """One camera move per picture: the depth camera when it is there, else a plain zoom."""
    out = []
    try:
        import depth_camera
        live = depth_camera.available()
    except Exception:  # noqa: BLE001
        live = False
    for k, p in enumerate(paths):
        img = Image.open(p).convert("RGB")
        if live:
            out.append(depth_camera.Shot(img, size, depth_camera.shot_for(k, day), depth_camera.depth(img)))
        else:
            out.append(_PlainMove(img, size, k))
    return out


class _Clip:
    """A clip's frames, read on first use in each render process (so frame(i) stays a function of i alone)."""

    def __init__(self, path):
        self.path, self.frames, self.fps = str(path), None, 24.0

    def load(self):
        if self.frames is None:
            import cv2
            cap = cv2.VideoCapture(self.path)
            self.fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
            frames = []
            while True:
                ok, fr = cap.read()
                if not ok:
                    break
                frames.append(fr[:, :, ::-1].copy())
            cap.release()
            self.frames = frames
        return self.frames

    def seconds(self):
        return len(self.load()) / self.fps * SLOW

    def at(self, s, size):
        fr = self.load()
        im = Image.fromarray(fr[min(len(fr) - 1, int(s / SLOW * self.fps))])
        w, h = size
        k = max(w / im.width, h / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.BILINEAR)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        return im.crop((x, y, x + w, y + h))


class _Frames:
    """Frame i of a video, as a pure function of i: the background, the hook card, the line's text and the closing
    card all depend only on the time i / FPS. So any range of frames can be drawn by any process, and the parts,
    joined in frame order, are the same video as one pass (owner: "dono ek jaisi ho, kabhi aage piche na ho")."""

    def __init__(self, lines, voices, f, theme, wide, ask, size, pictures=(), clips=None):
        import rashifal_3d
        self.w, self.h = size
        self.lines, self.f, self.wide = lines, f, wide
        self.starts, t = [], 0.0
        for _, sec in voices:
            self.starts.append(t)
            t += sec
        self.speech_end = t
        self.total = t + 2.0                                    # the bed's ॐ and bell close the video
        self.count = int(self.total * FPS)
        self.bg = festival_scene.Background(theme, self.w, self.h)
        self.sub = f"{f['label']} | {f['vaar']} | {f['tithi']}"     # the Devanagari font has no "·"
        self.hook_full = poster(self.w, self.h, f, scrim="light", ask=ask)
        self.hook = rashifal_3d.Reveal(self.hook_full, 0.0)
        self.end = end_card(self.w, self.h, f)
        self.layers = {}
        # the narration between the opening and closing cards, shared out equally among the pictures
        self.pics = _moves(pictures, size, int(f["date"].replace("-", ""))) if pictures else []
        self.span = (self.total - END - HOOK) / len(self.pics) if self.pics else 0.0
        self.clips = {k: _Clip(c) for k, c in (clips or {}).items() if wide and k < len(self.pics)}

    def picture(self, t, i):
        """The picture (or its real-motion clip) behind the text at time t, or None (festival background)."""
        if not self.pics or not HOOK <= t < self.total - END:
            return None
        k = min(len(self.pics) - 1, int((t - HOOK) / self.span))
        s = t - HOOK - k * self.span                                  # seconds into this picture's span
        size, clip = (self.w, self.h), self.clips.get(k)
        cd = min(clip.seconds(), self.span * .6) if clip else 0.0     # the clip never takes the whole span
        if s < cd:
            im = clip.at(s, size)
        else:
            u = (s - cd) / max(self.span - cd, 1e-6)
            im = self.pics[k].frame(min(1.0, u))
            if clip and s < cd + FADE:                                # no jump from the clip to the still
                im = Image.blend(clip.at(cd - 1e-3, size), im, (s - cd) / FADE)
        try:
            import depth_camera
            im = depth_camera.grade(im, .8, seed=i, letterbox=False)
        except Exception:  # noqa: BLE001 — the plain picture is fine
            pass
        return im

    def line_at(self, t):
        return max(j for j, s in enumerate(self.starts) if s <= t) if t < self.speech_end else None

    def frame(self, i):
        t = i / FPS
        w, h, k = self.w, self.h, self.line_at(t)
        title = (self.lines[k].get("chapter") if self.wide and k is not None else None) or self.f["name"]
        caption = self.lines[k].get("caption", "") if k is not None else ""
        im = self.bg.make(t).convert("RGBA")
        pic = self.picture(t, i)
        if pic is not None:                            # in from and back out to the festival background
            a = min(1.0, (t - HOOK) / .6, (self.total - END - t) / .6)
            pic = pic.convert("RGBA")
            im = pic if a >= 1 else Image.blend(im, pic, max(0.0, a))
            self.bg.parts.draw(im, t)                  # the festival's petals / sparkles stay in front
        if t < HOOK - .4:                              # opening: the bold card with the shubh rashis
            self.hook.draw(im, t)
        elif t < HOOK:                                 # ...fading out into the narration's titles
            im.alpha_composite(Image.blend(Image.new("RGBA", (w, h)), self.hook_full, (HOOK - t) / .4))
        elif t >= self.total - END:                    # closing: jaykara
            a = min(1.0, (t - (self.total - END)) / .4)
            im.alpha_composite(self.end if a >= 1 else Image.blend(Image.new("RGBA", self.end.size), self.end, a))
        else:
            key = (title, caption)
            if key not in self.layers:                 # only the current one is kept
                self.layers = {key: text_layer(w, h, title, self.sub, caption, self.wide, self.f["shubh_rashi"])}
            im.alpha_composite(self.layers[key])
        return im.convert("RGB")

    def encode(self, first, last, dst, threads):
        """Frames [first, last) to a silent mp4 (every part starts on a key frame, so the parts join cleanly)."""
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{self.w}x{self.h}", "-r", str(FPS), "-i", "-", "-frames:v", str(last - first), "-an",
               "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-threads", str(threads), "-pix_fmt", "yuv420p",
               str(dst)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for i in range(first, last):
                proc.stdin.write(self.frame(i).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"ffmpeg failed while rendering {dst}")


def _count_frames(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
                                   "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(path)])
    return int(out.decode().strip().split(",")[0])


def render(lines, voices, f, theme, dst, wide, work, ask=None, jobs=None, size=None, pictures=(), clips=None):
    """Background + per-line text over the whole narration. The frames are drawn in `jobs` parts at the same time
    (consecutive frame ranges), joined in order without re-encoding, and the one narration track goes on top."""
    import multiprocessing
    w, h = size or ((1920, 1080) if wide else (1080, 1920))
    tag = "long" if wide else "short"
    work.mkdir(parents=True, exist_ok=True)
    narration = work / f"narration-{tag}.wav"
    lst = work / f"voices-{tag}.txt"
    lst.write_text("".join(f"file '{Path(a).resolve()}'\n" for a, _ in voices), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(narration)], check=True)
    fr = _Frames(lines, voices, f, theme, wide, ask, (w, h), pictures, clips)
    jobs = max(1, min(jobs or JOBS, fr.count // (FPS * 5) or 1))          # parts of at least 5 s
    cuts = [fr.count * k // jobs for k in range(jobs + 1)]
    parts = [work / f"{tag}-part{k}.mp4" for k in range(jobs)]
    if jobs == 1:
        fr.encode(0, fr.count, parts[0], 2)
    else:
        ctx = multiprocessing.get_context("fork")         # each part shares the prepared cards, draws its own frames
        procs = [ctx.Process(target=fr.encode, args=(cuts[k], cuts[k + 1], parts[k], 1)) for k in range(jobs)]
        for pr in procs:
            pr.start()
        for pr in procs:
            pr.join()
        if any(pr.exitcode for pr in procs):
            raise RuntimeError(f"a render part failed for {dst}")
    for k, part in enumerate(parts):                      # every part is exactly its frame range, in order
        if _count_frames(part) != cuts[k + 1] - cuts[k]:
            raise RuntimeError(f"{part.name}: wrong frame count")
    joined = work / f"{tag}-video.mp4"
    plist = work / f"{tag}-parts.txt"
    plist.write_text("".join(f"file '{x.resolve()}'\n" for x in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(plist),
                    "-c", "copy", str(joined)], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(joined), "-i", str(narration),
                    "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{fr.count / FPS:.3f}", "-c:v", "copy",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", str(dst)], check=True)
    if _count_frames(dst) != fr.count:
        raise RuntimeError(f"{dst}: joined video has the wrong number of frames")
    return dst


def produce(events, out, ask=None, voice=None, make_pictures=None, gpu_run=None, gpu_minutes=None):
    """Make the Short and the long video for the events of one date. The four pictures are made first and sent to
    Kaggle; the script, the voices and the Short are made while Kaggle works; the long video takes the clips that
    are back by then."""
    import independent_quality as quality
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    f = facts(events)
    theme = f["theme"]
    script = work / "script.json"
    if script.exists():
        p = json.loads(script.read_text(encoding="utf-8"))
    else:
        p = write_script(f, ask)
        work.mkdir(parents=True, exist_ok=True)
        script.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    if voice is None:
        import bhakti_voice

        def voice(folder, lines):
            # owner's choice: C (Gemini Algenib, dry) for the Short, D (Gemini Sadaltager + mandir) for the long video
            profile = "pandit-long" if folder.endswith("long") else "pandit-short"
            # "mood" is part of every voice cache key (media.voice_file), also on the Microsoft / Kokoro fallbacks
            return bhakti_voice.make_voices(folder, [{"text": x["text"], "mood": "normal"} for x in lines], profile=profile)
    import gpu_prep
    gpu_prep.reuse("parv", f["date"], "img", work / "img")          # the pictures made a day early, if any
    pics = pictures(theme, work, make_pictures)
    clips_wait = start_clips(pics, theme, work, gpu_run, gpu_minutes, day=f["date"])
    report = {"facts": f, "pictures": len(pics)}
    rashi = f"गोचर अनुसार विशेष शुभ राशियाँ: {', '.join(f['shubh_rashi'])} (सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है)"
    for key, wide in (("short", False), ("long", True)):
        lines = p[key]
        voices = voice(str(work / f"voice-{key}"), lines)
        raw = work / f"{key}-raw.mp4"
        clips = None
        if wide:                                   # only the 16:9 video: a 16:9 clip cropped to 9:16 is too small
            clips, report["gpu"] = clips_wait()
            report["clips"] = sorted(f"parv-{k + 1}" for k in clips)
        while True:
            render(lines, voices, f, theme, raw, wide, work, p.get("hook"), pictures=pics, clips=clips)
            quality.verify_narration(raw)
            quality.finish_rashifal_audio(raw, out / f"{key}.mp4")
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                 "-of", "csv=p=0", str(out / f"{key}.mp4")]))
            if wide or dur <= SHORT_MAX or len(lines) <= 3:
                break
            # owner (15 Dec): no Short over 50 s. The opening (festival and date) and the last line stay;
            # the longest line in between is left out and the Short is made again.
            k = max(range(1, len(lines) - 1), key=lambda i: voices[i][1])
            print(f"short: {dur:.0f} s is over {SHORT_MAX:.0f} s; leaving out line {k + 1}", flush=True)
            lines, voices = lines[:k] + lines[k + 1:], voices[:k] + voices[k + 1:]
        import bhakti_voice
        report[key] = {"voice": bhakti_voice.LAST_PROVIDER, "seconds": round(dur, 1), "lines": len(lines), "words": sum(len(x["text"].split()) for x in lines)}
    if report["short"]["seconds"] > SHORT_MAX + 0.5:
        raise ValueError(f"Short is longer than {SHORT_MAX:.0f} s")
    thumbnail(out / "thumbnail.jpg", f, theme, ask=p.get("hook"))
    thumbnail(out / "short-cover.jpg", f, theme, (1080, 1920), ask=p.get("hook"))
    note = ("तारीख सरकारी सूची से मिलान की गई है।" if f["status"] == "VERIFIED"
            else "तिथि पंचांग गणना (दिल्ली) से; अपने स्थानीय पंचांग से भी मिला लें।")
    tags = ", ".join(p.get("tags", []))
    (out / "youtube.txt").write_text(
        f"===== long.mp4 (thumbnail.jpg) =====\n{p['title']}\n\n{p['description']}\n\n{rashi}\n{note}\n\nTags: {tags}\n\n"
        f"===== short.mp4 (short-cover.jpg) =====\n{p['short_title']} #shorts\n\n{p['description']}\n\n{rashi}\n{note}\n", encoding="utf-8")
    (out / "script.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    report["review"] = "स्वचालित जाँच पास; अपलोड से पहले एक बार देखें-सुनें।"
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    import argparse
    from datetime import date
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD: make the video for this date's events (app button)")
    ap.add_argument("--due", action="store_true", help="make videos for events 2 days from today (daily run)")
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.date:
        evs = [e for e in festivals.year_events(int(a.date[:4])) if e["date"] == a.date and e["video"]]
    else:
        evs = festivals.due(date.fromisoformat(a.today))
    if not evs:
        print("No event needs a video.")
        raise SystemExit(0)
    evs.sort(key=lambda e: festivals.KIND_ORDER[e["kind"]])
    print(json.dumps(produce(evs, a.out), ensure_ascii=False, indent=1))
