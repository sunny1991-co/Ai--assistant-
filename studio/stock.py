"""Free stock footage and photos from Pixabay for सच समझो (owner, 22 Dec: real footage like the top channels).

Pixabay Content License: free for commercial use, no attribution needed; the source page is still kept in the
package's credits. The key comes only from the PIXABAY_API_KEY secret and is never printed.

    python studio/stock.py check     → whether the key works (prints no key)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

VIDEOS = "https://pixabay.com/api/videos/"
PHOTOS = "https://pixabay.com/api/"


USER_AGENT = "Mozilla/5.0 (compatible; SachSamjhoStudio/1.0)"
NAMES = ("PIXABAY_API_KEY", "PIXABAY_API_KEY_2")   # owner (22 Dec): a second key in case the first stops


def keys():
    return [os.environ[n] for n in NAMES if os.environ.get(n)]


def _one(url, params, key, opener, sleep):
    """Pixabay allows about 100 requests a minute per key, with no daily cap: on 429 wait a minute and try once more."""
    import time
    q = urllib.parse.urlencode(dict(params, key=key))
    for attempt in range(2):
        try:
            # 22 Dec: both keys got 403 — Pixabay's front door refuses Python's default "Python-urllib" client name
            req = urllib.request.Request(f"{url}?{q}", headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with opener(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt:
                raise
            (sleep or time.sleep)(61)


def _get(url, params, key, opener=urllib.request.urlopen, sleep=None):
    """key: one key or a list; the next key is used only when one is refused (401/403) or still limited (429)."""
    tried = [key] if isinstance(key, str) else list(key)
    for k, one in enumerate(tried):
        try:
            return _one(url, params, one, opener, sleep)
        except urllib.error.HTTPError as exc:
            if exc.code not in (401, 403, 429) or k == len(tried) - 1:
                raise


def videos(query, key=None, per_page=10, opener=urllib.request.urlopen, tags=False):
    """[(page url, best mp4 url, width, height, seconds)] for a search (with tags=True, the hit's tags as a 6th item)."""
    key = key or keys()
    data = _get(VIDEOS, {"q": query, "per_page": per_page, "safesearch": "true"}, key, opener)
    out = []
    for hit in data.get("hits", []):
        files = hit.get("videos", {})
        best = next((files[s] for s in ("medium", "large", "small") if files.get(s, {}).get("url")), None)   # 720p is enough, quick
        if best:
            row = (hit.get("pageURL", ""), best["url"], best.get("width", 0), best.get("height", 0), hit.get("duration", 0))
            out.append(row + (hit.get("tags", ""),) if tags else row)
    return out


# words that say how a picture is framed, never what is in it: a search on them finds anything
FRAMING = set("""a an the of in on at to and with from by for into over under its their his her this that showing shown
view views shot shots close up closeup wide aerial top side front back angle cinematic illustration style realistic photo
photograph detailed scene image picture background foreground soft warm light lighting golden hour portrait vertical
composition essential subject centered centred camera high low macro slow motion beautiful""".split())


def words(prompt):
    """The content words of an English picture prompt, in order (no framing words, no duplicates)."""
    import re
    out = []
    for w in re.findall(r"[a-z]+", prompt.lower()):
        if len(w) > 2 and w not in FRAMING and w not in out:
            out.append(w)
    return out


def match(prompt, key=None, opener=urllib.request.urlopen, min_seconds=4):
    """The best clip for a picture prompt, or None. Searches its first 4, then 3, then 2 content words, and keeps a hit
    only when its own tags share a content word with the prompt (21–22 Dec: wrong pictures are worse than none)."""
    w = words(prompt)
    for n in (4, 3, 2):
        if len(w) < n:
            continue
        for row in videos(" ".join(w[:n]), key, per_page=10, opener=opener, tags=True):
            hit_words = set(words(row[5].replace(",", " ")))
            if row[4] >= min_seconds and hit_words & set(w[:n]):
                return row[:5]
    return None


def clips_for(lines, imgs, folder, have=None, key=None, opener=urllib.request.urlopen, fetch=None, log=print):
    """{picture path: clip path} of real stock footage for the pictures without a GPU clip; never stops a video."""
    have = dict(have or {})
    key = key if key is not None else keys()
    if not key:
        return have
    os.makedirs(folder, exist_ok=True)
    fetch = fetch or (lambda url, dst: urllib.request.urlretrieve(url, dst))
    credits = []
    for k, (line, img) in enumerate(zip(lines, imgs)):
        if img in have or not line.get("image"):
            continue
        try:
            row = match(line["image"], key, opener)
            if not row:
                continue
            dst = os.path.join(folder, f"stock-{k + 1:02d}.mp4")
            fetch(row[1], dst)
            if os.path.getsize(dst) > 20_000:
                have[img] = dst
                credits.append(row[0])
        except Exception as exc:  # noqa: BLE001
            log(f"stock clip {k + 1}: skipped ({type(exc).__name__})")
    log(f"Pixabay clips: {len(credits)}")
    if credits:
        with open(os.path.join(folder, "credits.txt"), "w", encoding="utf-8") as f:
            f.write("Pixabay (Pixabay Content License):\n" + "\n".join(dict.fromkeys(credits)) + "\n")
    return have


def _why(exc, key):
    """The first words of the server's answer, with any key removed (never printed)."""
    try:
        text = exc.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""
    import re
    text = re.sub(r"<[^>]+>", " ", text).replace(key, "***") if key else text
    return " ".join(text.split())[:120]


FREESOUND = "https://freesound.org/apiv2/search/text/"


def sounds(query, key=None, opener=urllib.request.urlopen, n=5):
    """[(page url, preview mp3 url, seconds)] of CC0 (public domain) Freesound effects for a query."""
    key = key or os.environ["FREESOUND_API_KEY"]
    q = urllib.parse.urlencode({"query": query, "filter": 'license:"Creative Commons 0"', "page_size": n,
                                "fields": "url,previews,duration", "token": key})
    req = urllib.request.Request(f"{FREESOUND}?{q}", headers={"User-Agent": USER_AGENT})
    with opener(req, timeout=30) as r:
        data = json.load(r)
    return [(x.get("url", ""), (x.get("previews") or {}).get("preview-hq-mp3", ""), x.get("duration", 0))
            for x in data.get("results", [])]


def check_freesound(key=None, opener=urllib.request.urlopen):
    key = key if key is not None else os.environ.get("FREESOUND_API_KEY", "")
    if not key:
        return "FREESOUND_API_KEY: खाली"
    try:
        found = sounds("temple bell", key, opener)
    except urllib.error.HTTPError as exc:
        return f"FREESOUND_API_KEY: भरी — काम नहीं कर रही (HTTP {exc.code}: {_why(exc, key)})"
    except Exception as exc:  # noqa: BLE001
        return f"FREESOUND_API_KEY: भरी — जाँच नहीं हो पाई ({type(exc).__name__})"
    return f"FREESOUND_API_KEY: भरी — ठीक ({len(found)} CC0 आवाज़ें मिलीं)"


GROQ_MODELS = "https://api.groq.com/openai/v1/models"


def check_groq(key=None, opener=urllib.request.urlopen):
    """Owner (22 Dec): a free Groq key for script writing, so Gemini's daily limit is kept for watching videos."""
    key = key if key is not None else os.environ.get("GROQ_API_KEY", "")
    if not key:
        return "GROQ_API_KEY: खाली"
    req = urllib.request.Request(GROQ_MODELS, headers={"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT})
    try:
        with opener(req, timeout=30) as r:
            ids = sorted(m.get("id", "") for m in json.load(r).get("data", []))
            n = len(ids)
    except urllib.error.HTTPError as exc:
        return f"GROQ_API_KEY: भरी — काम नहीं कर रही (HTTP {exc.code}: {_why(exc, key)})"
    except Exception as exc:  # noqa: BLE001
        return f"GROQ_API_KEY: भरी — जाँच नहीं हो पाई ({type(exc).__name__})"
    return f"GROQ_API_KEY: भरी — ठीक ({n} मॉडल: {', '.join(ids)})"


def check_one(name, key, opener=urllib.request.urlopen):
    """A short line about one key, never the key itself."""
    if not key:
        return f"{name}: खाली"
    try:
        found = videos("sky clouds", key, per_page=3, opener=opener)
    except urllib.error.HTTPError as exc:
        return f"{name}: भरी — काम नहीं कर रही (HTTP {exc.code}: {_why(exc, key)})"
    except Exception as exc:  # noqa: BLE001
        return f"{name}: भरी — जाँच नहीं हो पाई ({type(exc).__name__})"
    return f"{name}: भरी — ठीक ({len(found)} वीडियो मिले)"


def check(key=None, opener=urllib.request.urlopen):
    if key is not None:
        return check_one(NAMES[0], key, opener)
    return "\n".join([check_one(n, os.environ.get(n, ""), opener) for n in NAMES] + [check_freesound(opener=opener), check_groq(opener=opener)])


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        print(check())
    else:
        raise SystemExit(__doc__)
