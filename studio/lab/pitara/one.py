"""Read only: ids of the films the owner wants looked at (30 Dec: how do the two model channels make theirs?)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
for h, n in (("animoneyteam", 4), ("hinexpofficial", 2), ("kumbhrashi9", 2), ("meshchakra", 2), ("divyabhagyadarshan", 2)):
    c = cr.get("channels", {"part": "contentDetails", "forHandle": "@" + h})["items"][0]
    ids = [x["contentDetails"]["videoId"] for p in [cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50})] for x in p["items"]]
    vs = sorted(cr.get("videos", {"part": "snippet,statistics", "id": ",".join(ids)})["items"], key=lambda v: -int(v["statistics"].get("viewCount", 0)))
    for v in [v for k, v in enumerate(vs) if k < n or "BALAJI" in v["snippet"]["title"].upper()]: print("ID |", h, "|", v["id"], "|", v["statistics"].get("viewCount"), "|", v["snippet"]["title"][:80])
