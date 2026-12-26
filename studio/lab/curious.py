"""Read only: which curious stories run in Hindi now (5 searches). Shorts of the last 30 days, with the size of the channel."""
import datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); after = (now - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
Q = {"bharatkhoj": ["भारत में हुई खोज आविष्कार की कहानी hindi shorts"], "avishkar": ["पहली बार कैसे बना आविष्कार hindi ai animation"], "vigyanik": ["भारतीय वैज्ञानिक की खोज कहानी सी वी रमन hindi shorts"], "zero": ["शून्य की खोज आर्यभट्ट ब्रह्मगुप्त hindi shorts"], "pracheentech": ["प्राचीन भारत की तकनीक लौह स्तंभ रहस्य hindi shorts"]}
for g, qs in Q.items():
    ids = []
    for q in qs:
        try: ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "snippet", "q": q, "type": "video", "order": "viewCount", "videoDuration": "short", "publishedAfter": after, "regionCode": "IN", "relevanceLanguage": "hi", "maxResults": 50})["items"]]
        except Exception as e: print("ERR", q, type(e).__name__, str(e)[:120])  # noqa: BLE001,E701
    vs = [v for v in cr.videos(list(dict.fromkeys(ids))) if v["seconds"] <= 180]; s = sorted(v["views"] for v in vs)
    print(f"KIND {g} | {len(vs)} Shorts | median {s[len(s) // 2] if s else 0} | over 1 lakh {sum(x >= 1e5 for x in s)} | over 10 lakh {sum(x >= 1e6 for x in s)}")
    for v in sorted(vs, key=lambda v: -v["views"])[:22]: print(f"{g} | {v['views']} | {v.get('likes', '')} | {v['published'][:10]} | {v['seconds']}s | subs {v.get('subscribers', '')} | {v['id']} | {v['channel'][:22]} | {v['title'][:100]}")
