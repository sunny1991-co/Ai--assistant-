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
              ". Each value is one distinctive 5–10 word Hindi sentence offering a gentle possibility "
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
        scenes.append(dict(text=f"{sign}। {value}", image=f"@sign-{i}", mood="normal"))
    return dict(title=f"{label} का राशिफल", short_title=f"आज की 12 राशियाँ · {label}",
                description="मनोरंजन के लिए काल्पनिक दैनिक राशिफल।", sources=[], short=scenes,
                long=[], continuity=label)

def draw_cards(work, label):
    dest = Path(work) / "img"
    dest.mkdir(exist_ok=True)
    for i, sign in enumerate(SIGNS):
        path = dest / f"sign-{i}.jpg"
        im = Image.new("RGB", (720, 1280), "#111628")
        draw = ImageDraw.Draw(im)
        for y in range(im.height):
            t = y / im.height
            draw.line((0, y, im.width, y), fill=(int(16+24*t),int(22+7*t),int(42+17*t)))
        stars = random.Random(i)
        for _ in range(160):
            x,y = stars.randrange(720), stars.randrange(1000)
            draw.ellipse((x,y,x+2,y+2),fill="#cab996")
        gold = "#e9c786"
        for r in (176,187,199):
            draw.ellipse((360-r,475-r,360+r,475+r),outline=gold,width=2)
        for n in range(48):
            a = math.tau*n/48
            outer = 210 if n%4==0 else 202
            draw.line((360+199*math.sin(a),475+199*math.cos(a),360+outer*math.sin(a),475+outer*math.cos(a)),fill=gold,width=2)
        def title(pos, text, size, color):
            draw.text(pos,text,anchor="mm",font=ImageFont.truetype(FONT,size),fill=color)
        title((360,220),label,34,gold)
        title((360,475),sign,76,"#fff1cf")
        title((360,770),"दैनिक राशिफल",55,gold)
        title((360,847),"मनोरंजन के लिए",30,"#c7bbba")
        im.save(path,quality=93)
