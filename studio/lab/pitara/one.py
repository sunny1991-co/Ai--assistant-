"""Read only (owner, 29 Dec night: search a little more). Every film of the story channels: which SUBJECT gets views; and all films of the one-sign channels. No search units."""
import sys, datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); V = lambda v: int(v["statistics"].get("viewCount", 0)); ago = lambda s: (now - datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))).days
STORY = "animoneyteam dhandhatales histonixm rishidocs-n8q jayanshinsight pastforwardindia-1 kissakaal-d8l storyindia-999 zindaitihaas prachinhistoryfiles hinexpofficial".split()
SIGN = "kumbhrashi9 meshchakra meshrashi-l3w divyabhagyadarshan".split()
def one(h):
    try:
        c = cr.get("channels", {"part": "snippet,statistics,contentDetails", "forHandle": "@" + h})["items"][0]
        ids = [x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50})["items"]]
        vs = cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids)})["items"]
    except Exception as e: return [f"## {h} ERR {str(e)[:80]}"]
    s = c["statistics"]; out = [f"## @{h} | age {ago(c['snippet']['publishedAt'])} | subs {s.get('subscriberCount')} | videos {s['videoCount']} | median {median(map(V, vs)) if vs else 0:.0f}"]
    vs.sort(key=lambda v: -V(v)); n = 17 if h in STORY else 8
    for v in vs[:n] + (vs[-4:] if len(vs) > n + 4 else []): out.append(f"{V(v):>9} | {ago(v['snippet']['publishedAt'])}d | {cr.seconds(v['contentDetails']['duration']) / 60:.1f}m | {v['snippet']['publishedAt'][11:16]} | {v['snippet']['title'][:105]}")
    return out
with ThreadPoolExecutor(5) as x:
    for r in x.map(one, STORY + SIGN): print("\n".join(r))
