"""Read only (owner, 25 Dec: "some channels have few videos and yet many subscribers: why, and where are we wrong?").
Channels like ours with 5 to 80 videos: those with 1,000+ subscribers beside those that stay under 100, and our three.  python studio/lab/small.py   (about 21 searches)"""
import collections, datetime, json, os, random, re, statistics as st, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); ago = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
P = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
Q = {"bhakti": ["राशिफल", "कल का राशिफल", "राधा कृष्ण कहानी", "महादेव पार्वती कहानी ai", "बाल हनुमान", "आरती भजन ai"],
     "kyon": ["क्यों होता है", "रोचक तथ्य हिंदी", "body facts hindi animation", "science facts hindi 3d", "दिमाग शरीर कार्टून"],
     "kahani": ["पापा बेटी कहानी", "emotional story hindi ai", "hindi kahani cartoon", "moral story hindi animation"]}
OURS = {"bhakti": "UCk_Q1sKby8oobREQxUYb88g", "kyon": "UCcv0yqDmdtASDcYO_lxkwcA", "kahani": "UC4j5WbHnOIwqDapfiiZAqmg"}
def find(q, order, days):
    try: return [i["snippet"]["channelId"] for i in cr.get("search", {"part": "snippet", "q": q, "type": "video", "order": order, "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short", "publishedAfter": ago(days)})["items"]]
    except Exception as e: print("ERR search", q, str(e)[:80]); return []  # noqa: BLE001,E701
def chans(ids):
    out = []
    for k in range(0, len(ids), 50): out += cr.get("channels", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids[k:k + 50])}).get("items", [])
    return out
N = lambda c, k: int(c["statistics"].get(k, 0))
def study(c):
    try:
        pl = c["contentDetails"]["relatedPlaylists"]["uploads"]; ids = []; t = None
        for _ in range(2):
            r = cr.get("playlistItems", {"part": "contentDetails", "playlistId": pl, "maxResults": 50, **({"pageToken": t} if t else {})}); ids += [i["contentDetails"]["videoId"] for i in r["items"]]; t = r.get("nextPageToken")
            if not t: break
        v = sorted(cr.videos(ids), key=lambda x: x["published"])
    except Exception as e: return {"err": str(e)[:60]}  # noqa: BLE001
    if len(v) < 5: return {"err": "few"}
    days = max(1, (P(v[-1]["published"]) - P(v[0]["published"])).days); vw = [x["views"] for x in v]; tot = max(1, sum(vw)); top = sorted(v, key=lambda x: -x["views"])
    words = collections.Counter(w for x in v for w in {w for w in re.findall(r"[\w\u0900-\u097f]{3,}", x["title"].lower()) if w not in cr.STOP and w not in ("shorts", "viral", "trending", "short", "ytshorts", "shortvideo", "video", "youtubeshorts", "viralvideo")})
    big = next((i + 1 for i, x in enumerate(v) if x["views"] >= 100000), None)
    return dict(name=c["snippet"]["title"][:28], id=c["id"], subs=N(c, "subscriberCount"), n=N(c, "videoCount"), views=N(c, "viewCount"), made=c["snippet"]["publishedAt"][:10], country=c["snippet"].get("country"),
                first=v[0]["published"][:10], last=v[-1]["published"][:10], per_week=round(len(v) / days * 7, 1), per_video=round(N(c, "subscriberCount") / max(1, N(c, "videoCount"))), subs_per_1000=round(N(c, "subscriberCount") / max(1, N(c, "viewCount")) * 1000, 2),
                median=int(st.median(vw)), top3share=round(sum(sorted(vw)[-3:]) / tot, 2), first_lakh_at=big, sec=int(st.median(x["seconds"] for x in v)), shorts=round(sum(x["seconds"] <= 180 for x in v) / len(v), 2),
                likes_pct=round(sum(x["likes"] for x in v) / tot * 100, 2), comments_per_1000=round(sum(x["comments"] for x in v) / tot * 1000, 2), same_word=[f"{w} {n / len(v):.0%}" for w, n in words.most_common(3)],
                top=[f"{x['views']}|{x['seconds']}s|{x['id']}|{x['title'][:70]}" for x in top[:3]])
for g, qs in Q.items():
    jobs = [(q, "viewCount", 60) for q in qs] + [(q, "date", 25) for q in qs[:2]]
    with ThreadPoolExecutor(4) as p: ids = list(dict.fromkeys(i for r in p.map(lambda a: find(*a), jobs) for i in r))
    cs = [c for c in chans(ids) if not c["statistics"].get("hiddenSubscriberCount")]; few = [c for c in cs if 5 <= N(c, "videoCount") <= 80]
    win = sorted([c for c in few if N(c, "subscriberCount") >= 1000], key=lambda c: -N(c, "subscriberCount") / N(c, "videoCount")); low = [c for c in few if N(c, "subscriberCount") < 100]
    print(f"POOL {g} | channels found {len(cs)} | 5 to 80 videos {len(few)} | of them 1000+ subs {len(win)} | under 100 {len(low)}")
    random.seed(5); random.shuffle(low)
    for tag, part in (("WIN", win[:22]), ("LOW", low[:22]), ("OURS", chans([OURS[g]]))):
        with ThreadPoolExecutor(6) as p:
            for d in p.map(study, part):
                if "err" not in d: print(tag, g, json.dumps(d, ensure_ascii=False))
for name, ident, secret, refresh in (("khoj", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YT_REFRESH_TOKEN_KHOJ"), ("quiz", "QUIZ_ID", "QUIZ_SECRET", "QUIZ_TOKEN")):
    try:
        b = urllib.parse.urlencode({"client_id": os.environ[ident], "client_secret": os.environ[secret], "refresh_token": os.environ[refresh], "grant_type": "refresh_token"}).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=b), timeout=40)); print("SCOPE", name, r.get("scope"))
        if "yt-analytics" in r.get("scope", ""):
            u = "https://youtubeanalytics.googleapis.com/v2/reports?" + urllib.parse.urlencode({"ids": "channel==MINE", "startDate": "2026-10-01", "endDate": now.date().isoformat(), "metrics": "views,averageViewPercentage,subscribersGained", "dimensions": "video", "sort": "-views", "maxResults": 50})
            print("ANALYTICS", name, json.dumps(json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + r["access_token"]}), timeout=40)).get("rows")))
    except Exception as e: print("SCOPE", name, type(e).__name__, str(e)[:80])  # noqa: BLE001,E701
print("UNITS", dict(cr.UNITS))
