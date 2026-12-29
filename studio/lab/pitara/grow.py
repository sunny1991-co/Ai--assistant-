"""Read only (owner, 29 Dec: which channel grows fastest in a short time, and whose videos can we beat?). Young channels found by searches of the last 30 days, ranked by subscribers and views per day of life."""
import sys, datetime, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ"); age = lambda s: max(1, (now - datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))).days)
Q = ["सच्ची घटना कहानी", "true story hindi documentary", "business story hindi", "AI कहानी हिंदी cinematic", "रोचक तथ्य 3d animation", "how it works 3d animation hindi", "इतिहास की कहानी", "पौराणिक कथा ai", "marble race", "simulation ball race shorts", "survival story hindi", "अमीर कैसे बना सच्ची कहानी", "science experiment animation hindi", "rahasya kahani hindi"]
C = {}
for q in Q:
    for dur in ("medium", "short"):
        try:
            for i in cr.get("search", {"part": "snippet", "type": "video", "q": q, "order": "viewCount", "publishedAfter": iso(30), "maxResults": 50, "regionCode": "IN", "videoDuration": dur, **({} if "race" in q else {"relevanceLanguage": "hi"})})["items"]: C.setdefault(i["snippet"]["channelId"], set()).add(q)
        except Exception as e: print("ERR", q, dur, type(e).__name__, str(e)[:120])
ids = list(C); R = []
for k in range(0, len(ids), 50):
    for c in cr.get("channels", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids[k:k + 50]), "maxResults": 50}).get("items", []):
        s = c["statistics"]; a = age(c["snippet"]["publishedAt"]); n = int(s.get("videoCount", 0)); v = int(s.get("viewCount", 0)); u = int(s.get("subscriberCount", 0))
        if a <= 270 and n >= 3 and u >= 1000: R.append((u / a, a, u, v, n, c))
print("GROW channels seen", len(ids), "young", len(R))
R.sort(key=lambda r: -r[0])
for g, a, u, v, n, c in R[:36]:
    try: p = [x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50})["items"]]; vs = cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(p)})["items"]
    except Exception: vs = []
    top = sorted(vs, key=lambda x: -int(x["statistics"].get("viewCount", 0)))[:3]; first = min((x["snippet"]["publishedAt"][:10] for x in vs), default="")
    print(f"GROW {g:.0f} subs/day | age {a}d | subs {u} | views {v} | videos {n} | per video {v // n} | first of last 50 {first} | {c['snippet'].get('customUrl')} | {c['snippet']['title'][:40]} | {c['id']} | {sorted(C[c['id']])[:2]} | TOP " + " ; ".join(f"{x['id']} {x['statistics'].get('viewCount')} {cr.seconds(x['contentDetails']['duration'])}s {x['snippet']['title'][:70]}" for x in top))
