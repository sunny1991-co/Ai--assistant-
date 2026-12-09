"""Festival / vrat videos: one Short (9:16, about 1 minute) and one long video (16:9, 5-8 min)
for a calendar event from festivals.py, on that festival's own moving background
(festival_scene.py), with the channel's narrator (bhakti_voice) and the synthesized
music bed (no copyrighted music).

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

from PIL import Image, ImageDraw, ImageFont

import festival_scene
import festivals

FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
FPS = 30
SHORT_WORDS = (110, 190)
LONG_WORDS = (650, 1150)
FORBIDDEN = [
    (re.compile(r"\d{1,2}\s*[:.]\s*\d{2}|\d+\s*बजे|बजकर|मुहूर्त\s*(?:है|रहेगा|होगा)\s*\d"), "समय/मुहूर्त"),
    (re.compile(r"॥|\|\|"), "श्लोक/चौपाई"),
    (re.compile(r"गारंटी|पक्का\s+(?:मिलेगा|होगा)|निश्चित\s+रूप\s+से|100\s*%|ज़रूर\s+मिलेगा|जरूर\s+मिलेगा"), "गारंटी वाला दावा"),
]


def facts(events):
    main = events[0]
    return {"date": main["date"], "label": _label(main["date"]), "vaar": main["vaar"], "name": main["name"],
            "kind": main["kind"], "theme": main["theme"], "tithi": main["tithi"], "note": main.get("note", ""),
            "also": [e["name"] for e in events[1:]], "status": main["status"], "source": main["source"]}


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
    नियम:
    - कोई घड़ी का समय, मुहूर्त का समय या "इतने बजे" मत लिखिए (वह यहाँ सत्यापित नहीं है)। कहिए "अपने स्थानीय पंचांग से मुहूर्त देख लें"।
    - कोई श्लोक, चौपाई या ग्रंथ का उद्धरण मत लिखिए; केवल प्रचलित नाम-मंत्र (जैसे "ॐ नमः शिवाय") ठीक हैं।
    - कोई गारंटी या पक्का फल मत बताइए ("पक्का मिलेगा", "निश्चित रूप से") — "माना जाता है", "परंपरा है" कहिए।
    - भाषा सरल, आदरपूर्ण, बोलचाल की हिंदी। किसी दूसरे धर्म या परंपरा की निंदा नहीं।
    - सेहत से जुड़ी बात हो तो कहिए कि व्रत अपनी सेहत के अनुसार रखें।
    केवल JSON लौटाइए:
    {{"title": "YouTube शीर्षक (60 अक्षर तक, तारीख सहित)",
      "short_title": "Short का शीर्षक (50 अक्षर तक)",
      "description": "3-4 वाक्य का विवरण",
      "tags": ["10 से 15 हिंदी/अंग्रेज़ी टैग"],
      "short": [{{"text": "बोलने की पंक्ति", "caption": "स्क्रीन पर 3-6 शब्द"}}],
      "long": [{{"chapter": "अध्याय का नाम", "text": "बोलने की पंक्ति", "caption": "स्क्रीन पर 3-6 शब्द"}}]}}
    short: 6-8 पंक्तियाँ, कुल {SHORT_WORDS[0]}-{SHORT_WORDS[1]} शब्द (लगभग 1 मिनट): शुरुआत में ही पर्व और तारीख, फिर महत्व, 2-3 सरल बातें क्या करें, अंत में जयकारा।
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
    for k in ("title", "short_title", "description"):
        if not isinstance(p.get(k), str) or not p[k].strip():
            bad.append(f"{k} खाली")
    return bad


def write_script(f, ask=None):
    ask = ask or _ask
    base = prompt(f)
    reply = ask(base)
    problems = check(reply)
    if problems:
        print("Script needs one rewrite: " + ", ".join(problems), flush=True)
        reply = ask(base + "\n\nपिछले उत्तर में ये कमियाँ थीं, इन्हें ठीक करके पूरा JSON फिर से दीजिए: " + "; ".join(problems))
        problems = check(reply)
    if problems:
        raise ValueError("Festival script failed the checks: " + ", ".join(problems))
    return reply


def _ask(text):
    """Gemini first, then Cloudflare, then Sarvam (the channel's existing writers)."""
    import writer
    key = os.environ.get("GEMINI_API_KEY")
    raw = None
    if key:
        try:
            raw, _ = writer.gemini_plain(text, key)
        except Exception as exc:  # noqa: BLE001
            print(f"Gemini unavailable ({str(exc)[:80]})", flush=True)
    if raw is None and os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):
        try:
            raw, _ = writer.cloudflare(text, os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"])
        except Exception as exc:  # noqa: BLE001
            print(f"Cloudflare unavailable ({str(exc)[:80]})", flush=True)
    if raw is None:
        raw, _ = writer.sarvam(text, os.environ["SARVAM_API_KEY"])
    p = writer._json_from(raw)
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


def text_layer(w, h, title, sub, caption, wide):
    """Title band at the top, the line's caption low on screen (Shorts keep clear of the right column)."""
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    tf, sf, cf = _font(int(h * (.075 if wide else .040))), _font(int(h * (.040 if wide else .022))), _font(int(h * (.060 if wide else .036)))
    usable = w * (.84 if wide else .78)
    x0 = (w - usable) / 2 if wide else w * .06
    y = h * .05
    for line in _wrap(d, title, tf, usable):
        d.text((x0 + 3, y + 3), line, font=tf, fill=(0, 0, 0, 170))
        d.text((x0, y), line, font=tf, fill=(255, 226, 150, 255))
        y += tf.size * 1.25
    d.text((x0, y + 4), sub, font=sf, fill=(255, 255, 255, 220))
    if caption:
        lines = _wrap(d, caption, cf, usable)
        bh = len(lines) * cf.size * 1.3 + 40
        by = h * (.80 if wide else .70)
        d.rounded_rectangle((x0 - 24, by - 20, x0 + usable + 24, by + bh - 20), radius=28, fill=(0, 0, 0, 120))
        for i, line in enumerate(lines):
            d.text((x0, by + i * cf.size * 1.3), line, font=cf, fill=(255, 255, 255, 255))
    return im


def thumbnail(dst, f, theme):
    scene = festival_scene.Background(theme, 1280, 720)
    scene.glyph = None                                   # the title takes the centre
    bg = scene.make(4.0).convert("RGBA")
    d = ImageDraw.Draw(bg)
    big, small = _font(92), _font(48)
    lines = _wrap(d, f["name"], big, 1150)
    y = 360 - len(lines) * 58
    for line in lines:
        tw = d.textlength(line, font=big)
        d.text(((1280 - tw) / 2 + 4, y + 4), line, font=big, fill=(0, 0, 0, 200))
        d.text(((1280 - tw) / 2, y), line, font=big, fill=(255, 222, 130, 255))
        y += 116
    sub = f"{f['label']} | {f['vaar']}"
    tw = d.textlength(sub, font=small)
    d.rounded_rectangle(((1280 - tw) / 2 - 24, y + 10, (1280 + tw) / 2 + 24, y + 86), radius=20, fill=(120, 20, 10, 220))
    d.text(((1280 - tw) / 2, y + 18), sub, font=small, fill=(255, 255, 255, 255))
    bg.convert("RGB").save(dst, quality=92)


def _seconds(path):
    with wave.open(str(path)) as wav:
        return wav.getnframes() / wav.getframerate()


def render(lines, voices, f, theme, dst, wide, work):
    """Background + per-line text over the whole narration in one pass (the background never jumps)."""
    w, h = (1920, 1080) if wide else (1080, 1920)
    work.mkdir(parents=True, exist_ok=True)
    narration = work / f"narration-{'long' if wide else 'short'}.wav"
    lst = work / f"voices-{'long' if wide else 'short'}.txt"
    lst.write_text("".join(f"file '{Path(a).resolve()}'\n" for a, _ in voices), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(narration)], check=True)
    starts, t = [], 0.0
    for _, sec in voices:
        starts.append(t)
        t += sec
    total = t + 2.0                                    # the bed's ॐ and bell close the video
    bg = festival_scene.Background(theme, w, h)
    sub = f"{f['label']} | {f['vaar']} | {f['tithi']}"     # the Devanagari font has no "·"
    layers = {}
    frames = int(total * FPS)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", str(FPS), "-i", "-", "-i", str(narration), "-map", "0:v", "-map", "1:a", "-af", "apad",
           "-frames:v", str(frames), "-t", f"{frames / FPS:.3f}", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
           "-threads", "2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", str(dst)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            t = i / FPS
            k = max(j for j, s in enumerate(starts) if s <= t) if t < starts[-1] + voices[-1][1] else None
            title = (lines[k].get("chapter") if wide and k is not None else None) or f["name"]
            caption = lines[k].get("caption", "") if k is not None else ""
            key = (title, caption)
            if key not in layers:
                layers = {key: text_layer(w, h, title, sub, caption, wide)}   # keep only the current one
            frame = bg.make(t).convert("RGBA")
            frame.alpha_composite(layers[key])
            proc.stdin.write(frame.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"ffmpeg failed while rendering {dst}")
    return dst


def produce(events, out, ask=None, voice=None):
    """Make the Short and the long video for the events of one date."""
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
            return bhakti_voice.make_voices(folder, [{"text": x["text"]} for x in lines], profile="pravachan")
    report = {"facts": f}
    for key, wide in (("short", False), ("long", True)):
        lines = p[key]
        voices = voice(str(work / f"voice-{key}"), lines)
        raw = work / f"{key}-raw.mp4"
        render(lines, voices, f, theme, raw, wide, work)
        quality.verify_narration(raw)
        quality.finish_rashifal_audio(raw, out / f"{key}.mp4")
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", str(out / f"{key}.mp4")]))
        report[key] = {"seconds": round(dur, 1), "lines": len(lines), "words": sum(len(x["text"].split()) for x in lines)}
    if report["short"]["seconds"] > 179:
        raise ValueError("Short is longer than 179 s")
    thumbnail(out / "thumbnail.jpg", f, theme)
    note = ("तारीख सरकारी सूची से मिलान की गई है।" if f["status"] == "VERIFIED"
            else "तिथि पंचांग गणना (दिल्ली) से; अपने स्थानीय पंचांग से भी मिला लें।")
    tags = ", ".join(p.get("tags", []))
    (out / "youtube.txt").write_text(
        f"===== long.mp4 (thumbnail.jpg) =====\n{p['title']}\n\n{p['description']}\n\n{note}\n\nTags: {tags}\n\n"
        f"===== short.mp4 =====\n{p['short_title']} #shorts\n\n{p['description']}\n\n{note}\n", encoding="utf-8")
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
