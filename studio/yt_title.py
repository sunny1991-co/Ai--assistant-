"""Last guard on YouTube titles (owner, 19 Dec channel review).

Titles that start with a date or the panchang ("16 दिसंबर 2026, बुधवार — शुक्ल पक्ष…", "November 25, 2026") or are
only hashtags ("#aaj ka rashifal") got 11–41 views; hook-first titles ("किस राशि पर ख़ास कृपा? | आज का राशिफल …")
got 500–1,000. `fix` moves the hook first, drops tail parts past MAX_LEN, and refuses a title with no words at all.
"""
from __future__ import annotations

import re

MAX_LEN = 70   # what search and the Shorts feed show before cutting the title

MONTHS = ("जनवरी फ़रवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर सितम्बर अक्टूबर अक्तूबर नवंबर नवम्बर दिसंबर दिसम्बर "
          "january february march april may june july august september october november december").split()
DAYS = "सोमवार मंगलवार बुधवार गुरुवार बृहस्पतिवार शुक्रवार शनिवार रविवार monday tuesday wednesday thursday friday saturday sunday".split()
PANCHANG = ("पक्ष", "तिथि", "प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पंचमी", "षष्ठी", "सप्तमी", "अष्टमी", "नवमी",
            "दशमी", "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी", "पूर्णिमा", "अमावस्या", "नक्षत्र", "योग", "करण")
_SPLIT = re.compile(r"\s+[|।—–-]\s+|,\s+")
_HASHTAGS = re.compile(r"#\S+")


def _words(seg):
    words = (w.strip("?!.:;,()\"'|—–-").lower() for w in _HASHTAGS.sub(" ", seg).split())
    return [w for w in words if w]


def is_date_or_panchang(seg):
    """A part made only of a date, weekday, year or panchang words (no hook)."""
    words = [w for w in _words(seg) if w]
    if not words:
        return True
    plain = [w for w in words if not (w.isdigit() or w in MONTHS or w in DAYS or any(p in w for p in PANCHANG)
                                      or w in {"शुक्ल", "कृष्ण", "का", "की", "के", "आज"})]
    return not plain


def problems(title):
    """Why a title would lose views; empty when it is fine."""
    t = _HASHTAGS.sub("", title).strip()
    out = []
    if title.lstrip().startswith("#") and not title.lstrip().lower().startswith("#shorts"):
        out.append("hashtag से शुरू")
    if not t:
        out.append("सिर्फ़ hashtag")
        return out
    parts = [p for p in _SPLIT.split(t) if p.strip()]
    if all(is_date_or_panchang(p) for p in parts):
        out.append("सिर्फ़ तारीख़/पंचांग")
    elif is_date_or_panchang(parts[0]):
        out.append("तारीख़/पंचांग से शुरू")
    if re.search(r"\bभाग\s*\d+", parts[0]) or re.match(r"^\s*(एपिसोड|episode|part)\s*\d+", t, re.I):
        out.append("सीरीज़ नंबर पहले, हुक नहीं")             # "श्रीराम कथा भाग 004 — …": 34–104 views (19 Dec review)
    if re.match(r"^\s*(वह|यह|ये|वो|इस|उस|इसे|उसे|इन|उन)\s", t):
        out.append("चीज़ का नाम नहीं, सर्वनाम से शुरू")      # "वह गोल छेद…" instead of "गैस सिलेंडर के नीचे छेद…"
    if len(t) > MAX_LEN:
        out.append(f"{MAX_LEN} अक्षर से लंबा")
    return out


def fix(title, fallback=""):
    """Hook part first, date/panchang parts after it, tail parts dropped past MAX_LEN. A title with no hook at all
    takes the first sentence of `fallback` (the description) as its hook. Raises ValueError when nothing is left."""
    tags = " ".join(_HASHTAGS.findall(title)) if re.search(r"#shorts\b", title, re.I) else ""
    tags = "#Shorts" if tags else ""
    # a leading "#aaj ka rashifal" was meant as words, not a tag
    t = re.sub(r"^\s*#(?!shorts\b)", "", title, flags=re.I)
    t = _HASHTAGS.sub("", t).strip(" |")
    parts = [p.strip() for p in re.split(r"\s+\|\s+", t) if p.strip()]
    hooks = [p for p in parts if not is_date_or_panchang(p)]
    dates = [p for p in parts if is_date_or_panchang(p) and _words(p)]
    if not hooks:
        first = re.split(r"(?<=[?।!.])\s", (fallback or "").strip(), maxsplit=1)[0].strip()
        if first and not is_date_or_panchang(first):
            hooks = [first[:MAX_LEN].rstrip()]
    if not hooks:
        raise ValueError(f"शीर्षक में कोई बात नहीं, सिर्फ़ तारीख़/hashtag: {title!r}")
    keep = [hooks[0]]
    for p in hooks[1:] + dates:
        if len(" | ".join(keep + [p])) <= MAX_LEN:
            keep.append(p)
    out = " | ".join(keep)
    if len(out) > MAX_LEN:
        out = out[:MAX_LEN].rsplit(" ", 1)[0].rstrip(" |,—-")
    return (out + " " + tags).strip()
