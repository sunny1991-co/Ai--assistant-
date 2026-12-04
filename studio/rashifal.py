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

def plan(day):
    d = date.fromisoformat(day)
    label = f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    prompt = (f"Write an original playful Hindi entertainment horoscope for {label}. "
              "Return JSON with one top-level key named short. Its value is an object with exactly these Hindi keys: " + ", ".join(SIGNS) +
              ". Each value is one distinctive 6–10 word Hindi sentence offering a gentle possibility "
              "about everyday life, relationships or creativity. Omit the sign name from its value. "
              "Avoid medical, financial or legal advice, guaranteed events, invented planetary positions or fear.")
    try:
        raw, _, _ = writer.gemini(prompt, os.environ["GEMINI_API_KEY"])
    except (KeyError, RuntimeError, OSError, ValueError):
        raw, _ = writer.sarvam(prompt, os.environ["SARVAM_API_KEY"])
    values = writer._json_from(raw).get("short")
    if not isinstance(values, dict) or set(values) != set(SIGNS):
        raise ValueError("Daily horoscope must include each of the twelve signs")
    scenes = []
    for i, sign in enumerate(SIGNS):
        value = values[sign]
        if not isinstance(value, str) or not 3 <= len(value.split()) <= 14 or not any("ऀ" <= ch <= "ॿ" for ch in value):
            raise ValueError("Invalid Hindi reading for " + sign)
        scenes.append(dict(text=f"{sign} राशि। {value.rstrip('।.!?')}।", image=f"@sign-{i}", mood="normal", reading=value))
    return dict(title=f"{label} का राशिफल", short_title=f"आज की 12 राशियाँ · {label}",
                description="मनोरंजन के लिए काल्पनिक दैनिक राशिफल।", sources=[], short=scenes,
                long=[], continuity=label)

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
        title(540,1480,"मनोरंजन के लिए • ज्योतिषीय दावा नहीं",34,"#e0d5c2")
        im.save(path,quality=95)
