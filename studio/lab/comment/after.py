"""After a Short is public: check with the API that it is, and write the channel's first comment once.
python after.py CHANNEL VIDEO_ID YOUTUBE_TXT"""
import json, sys
from pathlib import Path
from urllib.parse import urlencode
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import youtube_upload as y
ch, vid, txt = sys.argv[1:4]
tok = y.access_token(); H = {"Authorization": "Bearer " + tok}
def get(path, **q): return json.loads(y.request(f"{y.API_URL}/{path}?{urlencode(q)}", headers=H).read())
me = get("channels", part="id,snippet", mine="true")["items"][0]
v = get("videos", part="snippet,status,statistics", id=vid)["items"][0]
if v["snippet"]["channelId"] != me["id"]: raise SystemExit("another channel's video")
print("STATE", ch, vid, v["status"]["privacyStatus"], v["status"].get("uploadStatus"), v["statistics"].get("viewCount"), "views |", v["snippet"]["title"])
if v["status"]["privacyStatus"] != "public": raise SystemExit("not public")
if int(v["statistics"].get("commentCount", 0)): print("COMMENT there already"); raise SystemExit(0)
try:
    y.post_comment(tok, me["id"], vid, y.parse_metadata(Path(txt).read_text(encoding="utf-8"), "short.mp4")["comment"]); print("COMMENT written", ch)
except Exception as e: print("COMMENT failed", type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:300] if hasattr(e, "read") else ""))  # noqa: BLE001,E701
