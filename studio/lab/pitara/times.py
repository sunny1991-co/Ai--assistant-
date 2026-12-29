"""Read only: at what time (IST) and on what day the model channels publish."""
import sys, datetime as D
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for k in ("vRaUvlebMkA", "1zDRcsfNzz8"):
    c = cr.get("videos", {"part": "snippet", "id": k})["items"][0]["snippet"]["channelId"]
    u = cr.get("channels", {"part": "contentDetails", "id": c})["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    p = [x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": u, "maxResults": 50})["items"]]
    for x in cr.get("videos", {"part": "snippet,statistics", "id": ",".join(p)})["items"]:
        t = D.datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z", "+00:00")) + D.timedelta(hours=5.5)
        print("TIME", x["snippet"]["channelTitle"][:10].replace(" ", "_"), t.strftime("%a %Y-%m-%d %H:%M"), x["statistics"]["viewCount"], x["snippet"]["title"][:50])
