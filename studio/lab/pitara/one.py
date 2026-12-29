"""Read only, no search units: one channel the owner sent. Age, numbers, last 50 videos."""
import sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for h in ("@rishidocs-n8q",):
    c = cr.get("channels", {"part": "snippet,statistics,contentDetails,brandingSettings", "forHandle": h})["items"][0]; s = c["statistics"]
    print("ONE", h, c["id"], "|", c["snippet"]["title"], "| made", c["snippet"]["publishedAt"][:10], "| subs", s.get("subscriberCount"), "| views", s["viewCount"], "| videos", s["videoCount"], "|", c["snippet"].get("country"), "|", c["snippet"]["description"][:400].replace("\n", " "))
    p = [x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50})["items"]]
    for x in cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(p)})["items"]: print("ONE", x["snippet"]["publishedAt"][:16], "|", x["statistics"].get("viewCount"), "| likes", x["statistics"].get("likeCount"), "| com", x["statistics"].get("commentCount"), "|", cr.seconds(x["contentDetails"]["duration"]), "s |", x["id"], "|", x["snippet"]["title"][:100])
    print("ONE DESC", x["snippet"]["description"][:600].replace("\n", " / "))
