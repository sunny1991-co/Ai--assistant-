"""Read only (owner, 29 Dec: which subjects run now, for two new channels?). For each subject: videos of the last 3 weeks taken by DATE, not by success; only channels younger than 200 days; what a new channel really gets."""
import sys, datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
T = {"rashifal": ["आज का राशिफल", "राशि 2027"], "bhakti_katha": ["महादेव की कथा", "रामायण की कहानी"], "bhajan": ["भजन नया", "krishna bhajan"], "100_saal": ["100 साल पहले", "पुराने ज़माने का भारत"], "itihas": ["इतिहास की सच्ची घटना", "history documentary hindi"], "business": ["business story hindi", "अमीर बनने की कहानी"], "science3d": ["कैसे काम करता है 3d", "science facts hindi"], "paisa": ["पैसा बचत निवेश", "personal finance hindi"], "ai_tech": ["AI tools hindi", "नई technology hindi"], "health": ["घरेलू नुस्खे सेहत", "health tips hindi"], "rahasya": ["रहस्य कहानी", "suspense kahani hindi"], "cartoon": ["cartoon kahani hindi", "नैतिक कहानी"]}
def one(j):
    t, q, a, b = j
    try: return [(t, i["id"]["videoId"]) for i in cr.get("search", {"part": "id", "type": "video", "q": q, "order": "date", "publishedAfter": iso(a), "publishedBefore": iso(b), "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi"})["items"]]
    except Exception as e: print("ERR", q, str(e)[:90]); return []
with ThreadPoolExecutor(6) as x: S = [p for r in x.map(one, [(t, q, a, b) for t, qs in T.items() for q in qs for a, b in ((21, 14), (10, 7))]) for p in r]
t_of = {}; [t_of.setdefault(v, t) for t, v in S]; ids = list(t_of); chunks = lambda l: [l[k:k + 50] for k in range(0, len(l), 50)]
with ThreadPoolExecutor(6) as x: VD = [v for r in x.map(lambda c: cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(c)})["items"], chunks(ids)) for v in r]
cs = list({v["snippet"]["channelId"] for v in VD})
with ThreadPoolExecutor(6) as x: CH = {c["id"]: c for r in x.map(lambda c: cr.get("channels", {"part": "snippet,statistics", "id": ",".join(c)}).get("items", []), chunks(cs)) for c in r}
age = lambda c: (now - datetime.datetime.fromisoformat(c["snippet"]["publishedAt"].replace("Z", "+00:00"))).days
print("SEEN videos", len(VD), "channels", len(CH))
for t in T:
    for kind in ("long", "short"):
        L = []
        for v in VD:
            c = CH.get(v["snippet"]["channelId"])
            if t_of[v["id"]] != t or not c or age(c) > 200: continue
            if (cr.seconds(v["contentDetails"]["duration"]) > 180) != (kind == "long"): continue
            L.append((int(v["statistics"].get("viewCount", 0)), int(c["statistics"].get("subscriberCount", 0)), v, c))
        if not L: print("T", t, kind, 0); continue
        w = [x[0] for x in L]; ch = {x[3]["id"]: x[1] for x in L}
        print(f"T {t} {kind} n={len(L)} median={median(w):.0f} over1000={100*sum(x>=1000 for x in w)/len(w):.0f}% over10000={100*sum(x>=10000 for x in w)/len(w):.0f}% channels={len(ch)} with1000subs={100*sum(x>=1000 for x in ch.values())/len(ch):.0f}%")
        for x in sorted(L, key=lambda x: -x[0])[:3]: print("   top", t, kind, x[0], x[1], age(x[3]), x[2]["id"], x[3]["snippet"]["title"][:25], "|", x[2]["snippet"]["title"][:65])
