"""Read only, no search units: name, handle, picture, banner and text of the third channel, by its old and new handle."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import channel_review as cr
P = "snippet,brandingSettings,statistics"
for h in ("@examaddahindi", "@KhulaPitaraHindi", "@KhulaPitara", "@khulapitara1"):
    try: it = cr.get("channels", {"part": P, "forHandle": h}).get("items", [])
    except Exception as e: print("NAME", h, type(e).__name__, str(e)[:100]); continue
    for c in it:
        s, b = c["snippet"], c.get("brandingSettings", {}); print("NAME", h, "|", c["id"], "|", s["title"], "|", s.get("customUrl"), "|", c["statistics"].get("subscriberCount"), "subs", c["statistics"].get("videoCount"), "videos | made", s["publishedAt"][:10], "| banner", bool(b.get("image", {}).get("bannerExternalUrl")), "| icon", s["thumbnails"]["default"]["url"][:120], "|", json.dumps(s.get("description", "")[:300], ensure_ascii=False))
    if not it: print("NAME", h, "nobody")
import os
for n in ("YT_TOKEN_OWNER", "YT_REFRESH_TOKEN_KHOJ"):                      # our own two channels: public address only
    try: c = cr.get("channels", {"part": "snippet", "mine": "true"}, cr.access_token(os.environ[n]))["items"][0]; print("LINK", c["id"], c["snippet"]["title"], c["snippet"].get("customUrl"))
    except Exception as e: print("LINK", n, type(e).__name__)  # noqa: BLE001
