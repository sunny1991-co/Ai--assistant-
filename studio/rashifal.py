"""Daily Hindi horoscope short for the Sanatan gallery."""
from datetime import date
import math
import os
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFont

import writer

SIGNS = "मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
MONTHS = "जनवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
PREFIX = "दैनिक राशिफल "

BIRTHDAY = "जन्मदिन"
DO, DONT = "करें", "न करें"

def _hindi_line(value):
    return isinstance(value, str) and 3 <= len(value.split()) <= 14 and any("ऀ" <= ch <= "ॿ" for ch in value)

def _ask(prompt):
    try:
        raw, _, _ = writer.gemini(prompt, os.environ["GEMINI_API_KEY"])
    except (KeyError, RuntimeError, OSError, ValueError):
        raw, _ = writer.sarvam(prompt, os.environ["SARVAM_API_KEY"])
    return writer._json_from(raw)

def _check(data):
    values = data.get("short")
    if not isinstance(values, dict) or set(values) != set(SIGNS):
        raise ValueError("Daily horoscope must include each of the twelve signs")
    for sign in SIGNS:
        if not _hindi_line(values[sign]):
            raise ValueError("Invalid Hindi reading for " + sign)
    bday = data.get(BIRTHDAY)
    if not isinstance(bday, dict) or not all(isinstance(bday.get(k), list) and len(bday[k]) == 2 and all(map(_hindi_line, bday[k])) for k in (DO, DONT)):
        raise ValueError("Birthday section needs two Hindi lines each for करें and न करें")
    return values, bday

def plan(day):
    d = date.fromisoformat(day)
    label = f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    prompt = (f"Write an original playful Hindi entertainment horoscope for {label}. "
              "Return JSON with two top-level keys. Key short: an object with exactly these Hindi keys: " + ", ".join(SIGNS) +
              ". Each value is one distinctive 6–10 word Hindi sentence offering a gentle possibility "
              "about everyday life, relationships or creativity. Omit the sign name from its value. "
              f"Key {BIRTHDAY}: an object for people whose birthday is today, with exactly two keys, {DO} and {DONT}; "
              "each is a list of exactly two short (5–10 word) Hindi sentences of warm, general, everyday suggestions "
              "(what to do today / what to avoid today). "
              "Avoid medical, financial or legal advice, guaranteed events, invented planetary positions or fear.")
    # one retry: the birthday part is new and a model may skip it once
    try:
        values, bday = _check(_ask(prompt))
    except ValueError:
        values, bday = _check(_ask(prompt))
    scenes = []
    for i, sign in enumerate(SIGNS):
        value = values[sign]
        scenes.append(dict(text=f"{sign} राशि। {value.rstrip('।.!?')}।", image=f"@sign-{i}", mood="normal", reading=value))
    end = lambda x: x.strip().rstrip("।.!?") + "।"
    scenes.append(dict(text="जिनका आज जन्मदिन है, उन्हें ढेरों शुभकामनाएँ। आज क्या करें? " + " ".join(map(end, bday[DO])),
                       image="@birthday-0", mood="happy", items=[end(x) for x in bday[DO]], heading="क्या करें"))
    scenes.append(dict(text="और आज क्या न करें? " + " ".join(map(end, bday[DONT])),
                       image="@birthday-1", mood="normal", items=[end(x) for x in bday[DONT]], heading="क्या न करें"))
    description = (f"{label}: मेष से मीन तक, आज की 12 राशियाँ।\n\n🎂 जिनका आज जन्मदिन है — क्या करें: " + " ".join(map(end, bday[DO])) +
                   " क्या न करें: " + " ".join(map(end, bday[DONT])))
    return dict(title=f"{label} का राशिफल", short_title=f"आज की 12 राशियाँ + जन्मदिन विशेष · {label}",
                description=description, disclosure="मनोरंजन के लिए काल्पनिक दैनिक राशिफल; ज्योतिषीय दावा नहीं।",
                sources=[], short=scenes, long=[], continuity=label)

def draw_cards(work, label, scenes=None):
    dest = Path(work) / "img"
    dest.mkdir(exist_ok=True)
    for i, sign in enumerate(SIGNS):
        path = dest / f"sign-{i}.jpg"
        im = Image.new("RGB", (1080, 1920), "#101a32")
        draw = ImageDraw.Draw(im)
        for y in range(im.height):
            t = y / im.height
            draw.line((0,y,1080,y),fill=(int(13+22*t),int(23+10*t),int(46+21*t)))
        gold, white = "#edcc88", "#fff8e9"
        def font(size):
            return ImageFont.truetype(FONT,size)
        def title(x,y,text,size,color):
            draw.text((x,y),text,anchor="mm",font=font(size),fill=color)
        def wrap(text, size, width):
            rows, row = [], ""
            for word in text.split():
                test = (row+" "+word).strip()
                if row and draw.textlength(test,font=font(size)) > width:
                    rows.append(row)
                    row = word
                else:
                    row = test
            if row:
                rows.append(row)
            return rows
        draw.rounded_rectangle((64,110,1016,1550),radius=44,outline="#a38353",width=3)
        title(540,205,"आज का राशिफल",66,gold)
        title(540,300,label,40,white)
        for r in (146,157,168):
            draw.ellipse((540-r,560-r,540+r,560+r),outline=gold,width=3)
        for n in range(12):
            a=math.tau*n/12
            x,y=540+157*math.sin(a),560+157*math.cos(a)
            draw.ellipse((x-5,y-5,x+5,y+5),fill=gold)
        title(540,560,sign,75,white)
        title(540,820,f"{i+1:02d} / 12",42,gold)
        draw.rounded_rectangle((110,900,970,1300),radius=26,fill="#24324b")
        reading=(scenes[i].get("reading") or scenes[i]["text"].split("।",1)[-1].strip()) if scenes else "आज की राशि"
        size=58
        rows=wrap(reading,size,740)
        while len(rows)>4 and size>42:
            size-=4
            rows=wrap(reading,size,740)
        for n,row in enumerate(rows):
            title(540,1100+(n-(len(rows)-1)/2)*82,row,size,white)
        for n in range(12):
            x=130+n*70
            draw.rounded_rectangle((x,1380,x+48,1390),radius=5,fill=gold if n<=i else "#465570")
        title(540,1480,"मनोरंजन के लिए — ज्योतिषीय दावा नहीं",34,"#e0d5c2")
        im.save(path,quality=95)
    for scene in (scenes or [])[len(SIGNS):]:
        if str(scene.get("image", "")).startswith("@birthday-"):
            birthday_card(dest / (scene["image"][1:] + ".jpg"), label, scene.get("heading", ""), scene.get("items", []))

def birthday_card(path, label, heading, items):
    """Same look as the sign cards: header, date, a drawn cake (no emoji font needed), the two lines."""
    im = Image.new("RGB", (1080, 1920), "#101a32")
    draw = ImageDraw.Draw(im)
    for y in range(im.height):
        t = y / im.height
        draw.line((0,y,1080,y),fill=(int(40+20*t),int(18+12*t),int(46+21*t)))
    gold, white = "#edcc88", "#fff8e9"
    font = lambda size: ImageFont.truetype(FONT,size)
    title = lambda x,y,text,size,color: draw.text((x,y),text,anchor="mm",font=font(size),fill=color)
    def wrap(text, size, width):
        rows, row = [], ""
        for word in text.split():
            test = (row+" "+word).strip()
            if row and draw.textlength(test,font=font(size)) > width:
                rows.append(row); row = word
            else:
                row = test
        return rows + ([row] if row else [])
    draw.rounded_rectangle((64,110,1016,1550),radius=44,outline="#a38353",width=3)
    title(540,205,"जन्मदिन विशेष",66,gold)
    title(540,300,label,40,white)
    # cake: two tiers, icing, three candles with flames
    draw.rounded_rectangle((380,560,700,680),radius=18,fill="#d9a7c7")
    draw.rounded_rectangle((420,470,660,570),radius=16,fill="#f2d3e4")
    draw.rectangle((380,560,700,585),fill=white)
    for x in (470,540,610):
        draw.rectangle((x-7,410,x+7,470),fill=gold)
        draw.ellipse((x-11,382,x+11,414),fill="#ffb347")
    title(540,760,"जिनका आज जन्मदिन है",48,white)
    title(540,840,heading,54,gold)
    draw.rounded_rectangle((110,900,970,1400),radius=26,fill="#3a2b4b")
    size, rows = 50, []
    while True:
        rows = [r for k, item in enumerate(items, 1) for r in ([(f"{k}. " + w) if n == 0 else w for n, w in enumerate(wrap(item, size, 720))])]
        if len(rows) <= 6 or size <= 38:
            break
        size -= 4
    for n,row in enumerate(rows):
        title(540,1150+(n-(len(rows)-1)/2)*74,row,size,white)
    title(540,1480,"मनोरंजन के लिए — ज्योतिषीय दावा नहीं",34,"#e0d5c2")
    im.save(path,quality=95)
