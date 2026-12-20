"""Ekadashi and festival poster Shorts for भजन और भाग्य (owner, 20 Dec: "Haan teeno banao").

The 20 Dec review: on similar channels a plain poster Short the day before an Ekadashi ("कल है मोक्षदा एकादशी —
तिथि और पारण का समय") gets far more views than our story videos, because people search for the time. One 14 s
vertical poster for TOMORROW's vrat or festival, made the day before: the name, the date and vaar, the tithi with
its start and end time, and for an Ekadashi the paran time, over the festival's own moving background
(festival_scene) and our own synthesized music (music_bed: no recording). No voice, no AI pictures.

Every time is COMPUTED here (Swiss Ephemeris, sidereal Lahiri, New Delhi sunrise; the same panchang the daily
Rashifal and festivals.py use) and the poster says so ("नई दिल्ली के समयानुसार"). Paran follows the usual rule:
on Dwadashi after sunrise, after Hari Vasara (the first quarter of Dwadashi) and within the morning (the first fifth
of the day), before Dwadashi ends. When those do not leave a window (Dwadashi ends before sunrise) no paran time is
shown, only the date and "पारण का समय अपने स्थानीय पंचांग से देखें". Only events festivals.auto_video allows
(never a big festival whose official date differs), and no grahan or sankranti (no times we can stand behind).

    python studio/vrat_poster.py topic YYYY-MM-DD      → the poster topic for that day (tomorrow's event) or nothing
    python studio/vrat_poster.py make  YYYY-MM-DD OUT  → OUT/short.mp4, thumbnail.jpg, youtube.txt, script.json
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import festival_scene                              # noqa: E402
import festivals                                   # noqa: E402
from panchang import DELHI, MONTHS, TITHIS, VAAR   # noqa: E402

PREFIX = "व्रत पोस्टर Short: "
W, H, FPS = 1080, 1920, 25
SECONDS = 14.0
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
KINDS = {"vrat": 0, "tyohar": 1, "jayanti": 2}      # what gets a poster, in this order of preference
JAYKARA = {"vishnu": "जय श्री हरि", "krishna": "राधे राधे", "ram": "जय श्री राम", "shiv": "हर हर महादेव",
           "hanuman": "जय बजरंगबली", "ganesh": "जय श्री गणेश", "devi": "जय माता दी", "lakshmi": "जय माँ लक्ष्मी",
           "chandra": "जय श्री हरि", "pitru": "जय पितृ देव", "guru": "जय गुरुदेव", "surya": "जय सूर्य देव"}
NOTE = "नई दिल्ली के समयानुसार | अपने शहर का समय स्थानीय पंचांग से मिलाएँ"


def event(day):
    """Tomorrow's poster event for a date (ISO), or None. An Ekadashi always wins over a jayanti on the same day."""
    target = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    evs = [e for e in festivals.year_events(int(target[:4]))
           if e["date"] == target and e["kind"] in KINDS and festivals.auto_video(e) and tithi_number(e["tithi"])]
    evs.sort(key=lambda e: (0 if "एकादशी" in e["name"] else 1, KINDS[e["kind"]]))
    return evs[0] if evs else None


def topic(day):
    e = event(day)
    return PREFIX + e["name"] + " " + e["date"] if e else ""


def tithi_number(label):
    """1..30 from a festivals tithi label such as "मार्गशीर्ष शुक्ल एकादशी", or None."""
    words = label.split()
    if not words:
        return None
    if words[-1] == "पूर्णिमा":
        return 15
    if words[-1] == "अमावस्या":
        return 30
    if words[-1] in TITHIS and len(words) >= 2 and words[-2] in ("शुक्ल", "कृष्ण"):
        return TITHIS.index(words[-1]) + 1 + (15 if words[-2] == "कृष्ण" else 0)
    return None


def _swe():
    return festivals._swe()


def _elong(swe, jd):
    return (festivals._lon(swe, jd, swe.MOON) - festivals._lon(swe, jd, swe.SUN)) % 360


def _crossing(swe, jd, deg):
    """The moment nearest jd when the Moon-Sun elongation reaches deg (a tithi boundary)."""
    t = jd
    for _ in range(12):
        t -= ((_elong(swe, t) - deg + 180) % 360 - 180) / festivals.SYNODIC_DEG_PER_DAY
    return t


def _sun(swe, d):
    """(sunrise, sunset) of a civil date at New Delhi, as Julian days."""
    jd0 = festivals._jd_day(swe, d)
    rise = swe.rise_trans(jd0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, DELHI, flags=swe.FLG_MOSEPH)[1][0]
    sset = swe.rise_trans(rise, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, DELHI, flags=swe.FLG_MOSEPH)[1][0]
    return rise, sset


def tithi_span(swe, n, d):
    """(start, end) Julian days of tithi n that covers or touches civil date d (searched from its noon)."""
    noon = festivals._jd_day(swe, d) + 0.5
    start = _crossing(swe, noon, (n - 1) * 12 % 360)
    end = _crossing(swe, start + 0.5, n * 12 % 360)
    if end <= start:
        end = _crossing(swe, start + 1.0, n * 12 % 360)
    return start, end


def paran(swe, ekadashi_end, d):
    """The paran window (start, end) on the day after Ekadashi date d, or None when the rule leaves no window."""
    n = festivals._tithi_at(swe, ekadashi_end + 1e-3)                # 12 or 27: Dwadashi
    dwadashi_end = _crossing(swe, ekadashi_end + 0.5, n * 12 % 360)
    hari_vasara_end = ekadashi_end + (dwadashi_end - ekadashi_end) / 4
    rise, sset = _sun(swe, d + timedelta(days=1))
    a, b = max(rise, hari_vasara_end), min(rise + (sset - rise) / 5, dwadashi_end)
    return (a, b) if b - a >= 20 / 1440 else None                    # at least 20 minutes


def clock(swe, jd, with_date=True):
    """"20 दिसंबर, रात 8:15" in IST, 12-hour clock with the part of the day."""
    y, m, d, h = swe.revjul(jd + 5.5 / 24)
    minutes = round(h * 60)
    if minutes >= 24 * 60:          # rounding past midnight
        y, m, d, _ = swe.revjul(jd + 5.5 / 24 + 0.01)
        minutes -= 24 * 60
    hh, mm = divmod(minutes, 60)
    part = "सुबह" if 4 <= hh < 12 else "दोपहर" if 12 <= hh < 16 else "शाम" if 16 <= hh < 19 else "रात"
    text = f"{part} {(hh - 1) % 12 + 1}:{mm:02d}"
    return f"{int(d)} {MONTHS[int(m) - 1]}, {text}" if with_date else text


def facts(day):
    """Everything the poster shows, for tomorrow's event; None when there is none."""
    e = event(day)
    if not e:
        return None
    swe = _swe()
    d = date.fromisoformat(e["date"])
    n = tithi_number(e["tithi"])
    start, end = tithi_span(swe, n, d)
    tithi_name = e["tithi"].split()[-1]
    out = dict(name=e["name"], date=e["date"], label=f"{d.day} {MONTHS[d.month - 1]} {d.year}", vaar=VAAR[d.weekday()],
               tithi=e["tithi"], tithi_name=tithi_name, start=clock(swe, start), end=clock(swe, end),
               theme=e["theme"] if e["theme"] in festival_scene.THEMES else "vishnu",
               jaykara=JAYKARA.get(e["theme"], "जय श्री हरि"), status=e["status"], source=e["source"],
               paran=None, paran_date=None)
    if "एकादशी" in e["name"]:
        nxt = d + timedelta(days=1)
        out["paran_date"] = f"{nxt.day} {MONTHS[nxt.month - 1]}, {VAAR[nxt.weekday()]}"
        window = paran(swe, end, d)
        if window:
            out["paran"] = f"{clock(swe, window[0], False)} से {clock(swe, window[1], False)} तक"
    return out


def _font(size):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)


def _center(draw, y, text, size, fill=(255, 255, 255, 255), stroke=(50, 15, 0, 255), max_w=W - 120):
    while size > 30 and draw.textlength(text, font=_font(size)) > max_w:
        size -= 4
    f = _font(size)
    draw.text(((W - draw.textlength(text, font=f)) / 2, y), text, font=f, fill=fill,
              stroke_width=max(2, size // 16), stroke_fill=stroke)
    return y + size * 1.45


def card(path, f):
    """The poster text layer (transparent PNG over the moving background)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gold, cream = (255, 214, 90, 255), (255, 244, 220, 255)
    d.rounded_rectangle((W / 2 - 170, 150, W / 2 + 170, 260), 50, fill=(200, 40, 20, 230))
    _center(d, 160, "कल है", 70, cream)
    y = _center(d, 300, f["name"], 112, gold)
    y = _center(d, y, f"{f['label']}, {f['vaar']}", 62, cream)
    y += 30
    d.rounded_rectangle((60, y, W - 60, y + 330), 36, fill=(0, 0, 0, 165))
    y = _center(d, y + 24, f"{f['tithi_name']} तिथि", 64, gold)
    y = _center(d, y, f"प्रारंभ: {f['start']}", 56)
    y = _center(d, y, f"समाप्त: {f['end']}", 56)
    y += 70
    if f["paran_date"]:
        d.rounded_rectangle((60, y, W - 60, y + 270), 36, fill=(120, 20, 10, 190))
        yy = _center(d, y + 24, "व्रत पारण", 64, gold)
        yy = _center(d, yy, f["paran_date"], 54)
        _center(d, yy, f["paran"] or "समय अपने स्थानीय पंचांग से देखें", 54 if f["paran"] else 46)
        y += 330
    _center(d, max(y, H - 430), f"कमेंट में लिखें: {f['jaykara']}", 66, gold)
    _center(d, H - 250, NOTE, 34, (235, 235, 235, 255))
    im.save(path)
    return path


def _run(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def youtube_text(f):
    year = f["date"][:4]
    title = f"{f['name']} {year} कब है? तिथि और पारण का समय" if f["paran_date"] else f"{f['name']} {year} कब है? तिथि और समय"
    title = (title + f" | {f['label'].rsplit(' ', 1)[0]}")[:95]
    lines = [f"🙏 {f['name']} — {f['label']}, {f['vaar']}", "",
             f"{f['tithi']}", f"तिथि प्रारंभ: {f['start']}", f"तिथि समाप्त: {f['end']}"]
    if f["paran_date"]:
        lines += [f"व्रत पारण: {f['paran_date']}" + (f", {f['paran']}" if f["paran"] else " (समय स्थानीय पंचांग से देखें)")]
    lines += ["", "समय नई दिल्ली के सूर्योदय के अनुसार पंचांग गणना (स्विस एफ़ेमेरिस, लाहिड़ी अयनांश) से हैं; आपके शहर में कुछ "
              "मिनट का अंतर हो सकता है, स्थानीय पंचांग से मिलाएँ।"
              + (" पारण: द्वादशी में सूर्योदय के बाद, हरि वासर समाप्त होने पर, प्रातःकाल में।" if f["paran"] else ""),
              "", "पृष्ठभूमि और संगीत हमारे अपने बनाए हुए हैं (कोई फ़िल्मी गीत या रिकॉर्डिंग नहीं)।", "",
              "#एकादशी #व्रत #पंचांग #सनातन #shorts" if f["paran_date"] else "#व्रत #त्योहार #पंचांग #सनातन #shorts", "",
              f"टैग: {f['name']}, {f['name']} {year}, {f['name']} कब है, पारण का समय, एकादशी व्रत, आज का पंचांग, vrat, ekadashi",
              "", f"Short का शीर्षक: {title}",
              f"पिन करने वाला कमेंट: 🙏 {f['jaykara']}! आप यह व्रत रखेंगे? कमेंट में लिखिए: {f['jaykara']}"]
    return f"शीर्षक: {title}\n\n" + "\n".join(lines) + "\n"


def thumbnail(frame, f, dst):
    from PIL import Image, ImageOps
    import independent_quality
    canvas = ImageOps.fit(Image.open(frame).convert("RGB"), (1280, 720), Image.LANCZOS, centering=(.5, .3))
    independent_quality.thumb_text(canvas, f"{f['name']} कब है?", FONT)
    canvas.save(dst, quality=92)
    return dst


def make(day, out, work=None):
    """Make the poster Short for tomorrow's event; raises when there is none."""
    import bal_hanuman
    f = facts(day)
    if not f:
        raise SystemExit(f"No vrat or festival poster for the day after {day}")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(work or out.parent / f"{out.name}-work")
    work.mkdir(parents=True, exist_ok=True)
    festival_scene.render(f["theme"], SECONDS, work / "bg.mp4", W, H, FPS)
    card(work / "card.png", f)
    sound = bal_hanuman.music(work / "music.wav", SECONDS, seed=date.fromisoformat(f["date"]).toordinal() % 97)
    _run("-i", work / "bg.mp4", "-loop", "1", "-framerate", FPS, "-t", f"{SECONDS:.2f}", "-i", work / "card.png", "-i", sound, "-filter_complex",
         "[1:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1[t];[0:v][t]overlay=0:0,format=yuv420p[v];"
         "[2:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-r", FPS,
         "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{SECONDS:.2f}", "-movflags", "+faststart", out / "short.mp4")
    _run("-ss", "3", "-i", out / "short.mp4", "-frames:v", "1", work / "frame.jpg")
    thumbnail(work / "frame.jpg", f, out / "thumbnail.jpg")
    (out / "youtube.txt").write_text(youtube_text(f), encoding="utf-8")
    (out / "script.json").write_text(json.dumps(dict(day=day, topic=topic(day), seconds=SECONDS, facts=f,
                                                     voice="none (music only)", music="original, synthesized (music_bed)"),
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    return out / "short.mp4"


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "topic":
        print(topic(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] == "make":
        print(make(sys.argv[2], sys.argv[3]))
    else:
        raise SystemExit(__doc__)
