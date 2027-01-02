"""Puts description and keywords of pages.json on one channel page (owner's yes, 29 Dec 2026: "description bhi laga do"). Everything else on the page stays.  pages.py sanatan|khoj|quiz"""
import json, os, sys, urllib.error, urllib.request
sys.path.insert(0, "studio"); import youtube_upload as yu
ch = sys.argv[1]; want = json.load(open("studio/lab/pages.json"))[ch]; U = "https://www.googleapis.com/youtube/v3/channels?part=brandingSettings"
def tok():
    for s in (os.environ["YOUTUBE_CLIENT_SECRET"], os.environ.get("SECRET_2", "")):
        if not s: continue
        os.environ["YOUTUBE_CLIENT_SECRET"] = s
        try: return yu.access_token()
        except Exception as e: print("PAGE", ch, "sign-in", type(e).__name__, getattr(e, "code", ""))
    sys.exit(1)
def call(url, body=None):
    r = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Authorization": "Bearer " + T, "Content-Type": "application/json; charset=UTF-8"}, method="PUT" if body else "GET")
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: print("PAGE", ch, "HTTP", e.code, e.read()[:400].decode(errors="replace").replace("\n", " ")); sys.exit(1)
T = tok(); mine = [c for c in call(U + "&mine=true").get("items", []) if c["id"] == want["id"]]
if not mine: sys.exit(f"PAGE {ch}: this sign-in is another channel, nothing changed")
b = mine[0].get("brandingSettings") or {}; c = b.setdefault("channel", {}); print("PAGE", ch, "BEFORE", json.dumps(c, ensure_ascii=False))
c.update(description=want["description"], keywords=want["keywords"]); call(U, {"id": want["id"], "brandingSettings": {"channel": c}})
n = call(U + "&mine=true")["items"][0]["brandingSettings"]["channel"]; print("PAGE", ch, "DONE", n.get("description", "").strip() == want["description"].strip(), n.get("keywords") == want["keywords"], n.get("title"))
