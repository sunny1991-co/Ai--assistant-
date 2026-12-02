"""script.md: the one file the owner reads and edits. Simple blocks, Hindi labels.

# <विषय>
शीर्षक: ...
विवरण: ...
टैग: a, b, c

## स्रोत
- नाम — https://...

## SHORT            (and later ## LONG)
### 1
भाव: खुश           (सामान्य / खुश / हँसी / दुख / गुस्सा / हैरानी / शर्म)
बोल: हिंदी लाइन
चित्र: English picture prompt      ("पिछला" = same picture as the line before, "@name" = img/name.jpg)
बैज: optional big text on the picture
कदम: optional small label (e.g. कदम 1)
चाल: optional move (दौड़ / कूद / चल / जादू / उछल / बाहर); empty = automatic
अंदाज़: optional फ़िल्मी (dhol, cinema bars, Khoji comes close) or शायरी (two lines "मिसरा / मिसरा", sitar, card)
"""
import re

MOODS = {"सामान्य": "normal", "खुश": "happy", "हँसी": "laugh", "दुख": "sad", "गुस्सा": "angry", "हैरानी": "wow", "शर्म": "shy"}
MOVES = {"दौड़": "run", "कूद": "jump", "चल": "walk", "जादू": "magic", "उछल": "pop", "बाहर": "exit"}
HI_MOOD = {v: k for k, v in MOODS.items()}
HI_MOVE = {v: k for k, v in MOVES.items()}
KEYS = {"भाव": "mood", "बोल": "text", "चित्र": "image", "बैज": "badge", "कदम": "tag", "चाल": "move", "अंदाज़": "style"}
STYLES = {"फ़िल्मी": "filmy", "फिल्मी": "filmy", "शायरी": "shayari"}
HI_STYLE = {"filmy": "फ़िल्मी", "shayari": "शायरी"}
LAUGH_WORDS = re.compile(r"(?:(?<=\s)|^)(?:हा\s*हा(?:\s*हा)*|ही\s*ही|हे\s*हे|हाहा+)(?=[\s!,.।…?]|$)[!,.।…]*\s*")


def clean_text(t):
    """No written laughs ('हा हा', 'हे हे'): Khoji shows a laugh with his face, not by reading it out."""
    t = LAUGH_WORDS.sub("", t).strip()
    return re.sub(r"\s{2,}", " ", t)


def parse(md):
    s = {"topic": "", "title": "", "description": "", "tags": [], "sources": [], "short": [], "long": []}
    sec = None
    cur = None
    for raw in md.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("### "):
            if sec in ("short", "long"):
                cur = {"mood": "normal", "text": "", "image": "पिछला", "badge": "", "tag": "", "move": "", "style": ""}
                s[sec].append(cur)
            continue
        if line.startswith("## "):
            name = line[3:].strip().upper()
            sec = "short" if name.startswith("SHORT") else "long" if name.startswith("LONG") else "src" if "स्रोत" in line else "notes" if "जाँच" in line else None
            cur = None
            continue
        if line.startswith("# "):
            s["topic"] = line[2:].strip()
            continue
        if sec == "notes":
            s.setdefault("notes", []).append(line.lstrip("- ").strip())
            continue
        if sec == "src" and line.startswith("-"):
            item = line.lstrip("- ").strip()
            m = re.search(r"https?://\S+", item)
            s["sources"].append({"name": item[:m.start()].strip(" —-:") if m else item, "url": m.group(0) if m else ""})
            continue
        m = re.match(r"^([^\s:]+)\s*:\s*(.*)$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if cur is not None and k in KEYS:
            key = KEYS[k]
            if key == "mood":
                v = MOODS.get(v, "normal")
            elif key == "move":
                v = MOVES.get(v, "")
            elif key == "style":
                v = STYLES.get(v, "")
            elif key == "text":
                v = clean_text(v)
            cur[key] = v
        elif cur is None and sec is None:
            if k == "शीर्षक":
                s["title"] = v
            elif k == "शॉर्ट-शीर्षक":
                s["short_title"] = v
            elif k == "मुखचित्र-दृश्य":
                s["thumbnail_scene"] = v
            elif k == "थंबनेल":
                s["thumbnail_text"] = v
            elif k == "विवरण":
                s["description"] = v
            elif k == "टैग":
                s["tags"] = [x.strip() for x in v.split(",") if x.strip()]
    for sec in ("short", "long"):
        s[sec] = [l for l in s[sec] if l["text"]]
        prev = None
        for l in s[sec]:
            if l["image"] in ("", "पिछला"):
                l["image"] = prev or "@" + "missing"
            prev = l["image"]
    return s


def dump(s):
    out = [f"# {s.get('topic', '')}", f"शीर्षक: {s.get('title', '')}", f"विवरण: {s.get('description', '')}", f"टैग: {', '.join(s.get('tags', []))}", "", "## स्रोत"]
    for key, label in (("short_title", "शॉर्ट-शीर्षक"), ("thumbnail_text", "थंबनेल"), ("thumbnail_scene", "मुखचित्र-दृश्य")):
        if s.get(key):
            out.insert(-2, f"{label}: {s[key]}")
    for src in s.get("sources", []):
        out.append(f"- {src.get('name', '')} — {src.get('url', '')}".rstrip(" —"))
    if s.get("notes"):
        out += ["", "## जाँच (AI ने क्या सुधारा)"] + [f"- {' '.join(str(n).split())}" for n in s["notes"]]
    for sec, head in (("short", "## SHORT"), ("long", "## LONG (6-7 मिनट)")):
        out += ["", head]
        prev = None
        for i, l in enumerate(s.get(sec, []), 1):
            out += ["", f"### {i}", f"भाव: {HI_MOOD.get(l.get('mood', 'normal'), 'सामान्य')}", f"बोल: {clean_text(l.get('text', ''))}"]
            img = l.get("image", "")
            out.append(f"चित्र: {'पिछला' if img == prev else img}")
            prev = img
            if l.get("badge"):
                out.append(f"बैज: {l['badge']}")
            if l.get("style") in HI_STYLE:
                out.append(f"अंदाज़: {HI_STYLE[l['style']]}")
            if l.get("tag"):
                out.append(f"कदम: {l['tag']}")
            if l.get("move"):
                out.append(f"चाल: {HI_MOVE.get(l['move'], '')}")
    return "\n".join(out) + "\n"
