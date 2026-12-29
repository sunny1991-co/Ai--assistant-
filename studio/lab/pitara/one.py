"""Read only: our bhakti channel's videos beside two Rashifal channels (views, likes, length, time)."""
import sys, datetime as D
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
C = [("OURS", "UCk_Q1sKby8oobREQxUYb88g")] + [("RIVAL", cr.get("videos", {"part": "snippet", "id": k})["items"][0]["snippet"]["channelId"]) for k in ("ARKXPYaHtik", "ZmApWJpqpdQ")]
for n, c in C:
    h = cr.get("channels", {"part": "snippet,statistics,contentDetails", "id": c})["items"][0]; print("ONE ==", n, h["snippet"]["title"], h["snippet"]["publishedAt"][:10], h["statistics"].get("subscriberCount"), h["statistics"]["viewCount"], h["statistics"]["videoCount"])
    p = [x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": h["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 30})["items"]]
    for x in cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(p)})["items"]:
        t = D.datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z", "+00:00")) + D.timedelta(hours=5.5); s = x["statistics"]
        print("ONE", n, t.strftime("%d%b %H:%M"), s.get("viewCount"), "L", s.get("likeCount"), "C", s.get("commentCount"), cr.seconds(x["contentDetails"]["duration"]), "s", x["snippet"]["title"][:75])
