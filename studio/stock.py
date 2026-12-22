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


def _get(url, params, key, opener=urllib.request.urlopen):
    q = urllib.parse.urlencode(dict(params, key=key))
    with opener(f"{url}?{q}", timeout=30) as r:
        return json.load(r)


def videos(query, key=None, per_page=10, opener=urllib.request.urlopen):
    """[(page url, best mp4 url, width, height, seconds)] for a search, vertical-friendly sizes first."""
    key = key or os.environ["PIXABAY_API_KEY"]
    data = _get(VIDEOS, {"q": query, "per_page": per_page, "safesearch": "true"}, key, opener)
    out = []
    for hit in data.get("hits", []):
        files = hit.get("videos", {})
        best = next((files[s] for s in ("large", "medium", "small") if files.get(s, {}).get("url")), None)
        if best:
            out.append((hit.get("pageURL", ""), best["url"], best.get("width", 0), best.get("height", 0), hit.get("duration", 0)))
    return out


def check(key=None, opener=urllib.request.urlopen):
    """A short line about the key, never the key itself."""
    key = key if key is not None else os.environ.get("PIXABAY_API_KEY", "")
    if not key:
        return "PIXABAY_API_KEY: खाली"
    try:
        found = videos("sky clouds", key, per_page=3, opener=opener)
    except urllib.error.HTTPError as exc:
        return f"PIXABAY_API_KEY: भरी — काम नहीं कर रही (HTTP {exc.code})"
    except Exception as exc:  # noqa: BLE001
        return f"PIXABAY_API_KEY: भरी — जाँच नहीं हो पाई ({type(exc).__name__})"
    return f"PIXABAY_API_KEY: भरी — ठीक ({len(found)} वीडियो मिले)"


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        print(check())
    else:
        raise SystemExit(__doc__)
