"""Read only (owner, 29 Dec: does the way we go lead to growth?). A) how the first films of the model channels ran; B) base rate: young Hindi channels found by newest uploads, NOT by success; C) our own videos by kind and age."""
import sys, datetime
from pathlib import Path
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); D = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00")); V = lambda x: int(x["statistics"].get("viewCount", 0))
iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
def chan(**k): return cr.get("channels", {"part": "snippet,statistics,contentDetails", "maxResults": 50, **k}).get("items", [])
def vids(c, n=50):
    try: p = [x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": n})["items"]]
    except Exception: return []
    return sorted(cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(p)})["items"], key=lambda x: x["snippet"]["publishedAt"]) if p else []
for h in ("@rishidocs-n8q", "@jayanshinsight"):
    for c in chan(forHandle=h):
        print("MODEL", h, c["statistics"], c["snippet"]["publishedAt"][:10])
        for i, x in enumerate(vids(c)): print("M", h[1:6], i + 1, x["snippet"]["publishedAt"][:10], V(x), x["contentDetails"]["duration"], x["snippet"]["title"][:60])
C = {}
for q in ("सच्ची कहानी", "business story hindi", "राशिफल", "रामचरितमानस कथा", "रोचक तथ्य", "इतिहास कहानी"):
    for a, b in ((20, 17), (6, 4)):
        try:
            for i in cr.get("search", {"part": "snippet", "type": "video", "q": q, "order": "date", "publishedAfter": iso(a), "publishedBefore": iso(b), "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi"})["items"]: C.setdefault(i["snippet"]["channelId"], q)
        except Exception as e: print("ERR", q, type(e).__name__, str(e)[:100])
ids = list(C); L = []
for k in range(0, len(ids), 50):
    for c in chan(id=",".join(ids[k:k + 50])):
        a = (now - D(c["snippet"]["publishedAt"])).days; s = c["statistics"]; n = int(s.get("videoCount", 0))
        if 45 <= a <= 180 and n >= 10: L.append((a, int(s.get("subscriberCount", 0)), int(s.get("viewCount", 0)), n, C[c["id"]], c["snippet"]["title"][:30]))
S = sorted(x[1] for x in L); print("BASE seen", len(ids), "young with 10+ videos", len(L), "median subs", median(S) if S else None, "| under 50:", sum(x < 50 for x in S), "| 50-999:", sum(50 <= x < 1000 for x in S), "| 1000+:", sum(x >= 1000 for x in S), "| 10000+:", sum(x >= 10000 for x in S))
for x in sorted(L, key=lambda x: -x[1])[:12]: print("BASE top", x)
for h, i in (("bhajan", "UCk_Q1sKby8oobREQxUYb88g"), ("sach", "UCcv0yqDmdtASDcYO_lxkwcA"), ("pitara", "UC4j5WbHnOIwqDapfiiZAqmg")):
    for c in chan(id=i):
        print("OWN", h, c["snippet"]["publishedAt"][:10], c["statistics"])
        for x in vids(c): print("O", h, x["snippet"]["publishedAt"][:16], V(x), x["contentDetails"]["duration"], x["snippet"]["title"][:55])
