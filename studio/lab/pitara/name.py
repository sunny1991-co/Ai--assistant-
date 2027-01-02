"""Read only, no search units: name, handle, picture, banner and text of the third channel, by its old and new handle."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import channel_review as cr
P = "snippet,brandingSettings,statistics"
for h in ():
    try: it = cr.get("channels", {"part": P, "forHandle": h}).get("items", [])
    except Exception as e: print("NAME", h, type(e).__name__, str(e)[:100]); continue
    for c in it:
        s, b = c["snippet"], c.get("brandingSettings", {}); print("NAME", h, "|", c["id"], "|", s["title"], "|", s.get("customUrl"), "|", c["statistics"].get("subscriberCount"), "subs", c["statistics"].get("videoCount"), "videos | made", s["publishedAt"][:10], "| banner", bool(b.get("image", {}).get("bannerExternalUrl")), "| icon", s["thumbnails"]["default"]["url"][:120], "|", json.dumps(s.get("description", "")[:300], ensure_ascii=False))
    if not it: print("NAME", h, "nobody")
for i in ("UCk_Q1sKby8oobREQxUYb88g", "UCcv0yqDmdtASDcYO_lxkwcA", "UC4j5WbHnOIwqDapfiiZAqmg"):      # 29 Dec: what the page of each of our channels says now
    c = cr.get("channels", {"part": P, "id": i})["items"][0]; b = c.get("brandingSettings", {}).get("channel", {})
    print("PAGE", c["snippet"]["title"], json.dumps({k: b.get(k) for k in ("description", "keywords", "country", "defaultLanguage", "unsubscribedTrailer")}, ensure_ascii=False))
# again 0651
