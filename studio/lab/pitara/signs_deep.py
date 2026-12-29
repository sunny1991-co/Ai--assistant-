"""Read only (owner, 29 Dec: search once more, then the subject stays). A) the twelve signs: what new one-sign channels get; B) EVERY video of the channels that run: steady or one lucky hit?"""
import sys, datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ"); V = lambda v: int(v["statistics"].get("viewCount", 0)); ago = lambda s: (now - datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))).days
chunks = lambda l: [l[k:k + 50] for k in range(0, len(l), 50)]
def videos(ids): return [v for c in chunks(ids) for v in cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(c)})["items"]]
def channels(ids): return {c["id"]: c for k in chunks(ids) for c in cr.get("channels", {"part": "snippet,statistics,contentDetails", "id": ",".join(k)}).get("items", [])}
SEED = [('gKit0-Esf0s', 'rashifal'), ('dhBhisTR0Iw', 'rashifal'), ('ejNT9vRKnL8', 'rashifal'), ('1IppxU68A5k', 'rashifal'), ('hhXYx-JFDHU', 'rashifal'), ('JX50HQ7vH90', 'rashifal'), ('ZQXXZP6Q8_c', 'bhakti_katha'), ('Z4FHUdRKFrI', 'bhakti_katha'), ('bO9RPT57myc', 'bhakti_katha'), ('mB0iW044NoI', 'bhakti_katha'), ('uY-upZ1LhF8', 'bhakti_katha'), ('BQ9Z0Zu1hxE', 'bhakti_katha'), ('ioMTMA1Kj-0', '100_saal'), ('hhv-MGNd0M4', '100_saal'), ('IWxzAPI-iMs', '100_saal'), ('T7Ef8000JW0', '100_saal'), ('bc6gSvbmbN0', '100_saal'), ('58Evrshxwq8', '100_saal'), ('Gzv3zLR5cU8', 'itihas'), ('4I9EvfWU9Ac', 'itihas'), ('f-EUpJo9YhA', 'itihas'), ('HNVIjeR8lSw', 'itihas'), ('04tp41ZkndE', 'itihas'), ('HinQZabLR70', 'itihas'), ('EPPkYaDoD_k', 'business'), ('bJhlA7l8o-I', 'business'), ('c5IgTsSGgn8', 'business'), ('5CokP277xvU', 'business'), ('v62caWI1np4', 'business'), ('assO8wBrw6s', 'business'), ('OkzLRwFWHAQ', 'science3d'), ('SGxNIAa8Fk8', 'science3d'), ('jqhpxR24w98', 'science3d'), ('4KtFHOFQus4', 'science3d'), ('6moZrIDKGik', 'science3d'), ('FS0F6uuBKL0', 'science3d'), ('Hq2R67D6cVk', 'rahasya'), ('_xIvfl9Sj1E', 'rahasya'), ('ljuL9Tfosfw', 'rahasya'), ('zswvTLSvyjo', 'rahasya'), ('a2jA0D-5wRU', 'rahasya'), ('JhkQ6gSPfrw', 'rahasya')]
SG = "मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
def srch(s):
    try: return s, [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "type": "video", "q": s + " राशि", "order": "date", "publishedAfter": iso(12), "publishedBefore": iso(3), "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi"})["items"]]
    except Exception as e: print("ERR", s, str(e)[:90]); return s, []
with ThreadPoolExecutor(2) as x: R = dict(x.map(srch, SG))
av = {v["id"]: v for v in videos(list({i for l in R.values() for i in l}))}; ac = channels(list({v["snippet"]["channelId"] for v in av.values()}))
for s in SG:
    vs = [av[i] for i in R[s] if i in av and s in av[i]["snippet"]["title"]]; y = [v for v in vs if (c := ac.get(v["snippet"]["channelId"])) and ago(c["snippet"]["publishedAt"]) <= 250]
    m = lambda l: (len(l), round(median(map(V, l))) if l else None)
    lg = [v for v in y if cr.seconds(v["contentDetails"]["duration"]) > 180]; print("SIGN", s, "all", m(vs), "young", m(y), "young long", m(lg), "| new channels", len({v["snippet"]["channelId"] for v in y}), "| total views of all", sum(map(V, vs)))
kind = dict(SEED); sv = videos([i for i, _ in SEED]); W = {v["snippet"]["channelId"]: kind[v["id"]] for v in sv}
for v in sorted(av.values(), key=lambda v: -V(v)):
    c = v["snippet"]["channelId"]
    if len([1 for k in W.values() if k == "rashifal"]) < 14 and c in ac and ago(ac[c]["snippet"]["publishedAt"]) <= 250: W.setdefault(c, "rashifal")
cc = channels(list(W))
def deep(i):
    c = cc.get(i)
    if not c: return
    try: vs = videos([x["contentDetails"]["videoId"] for x in cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50})["items"]])
    except Exception as e: return f"DEEP {W[i]} ERR {str(e)[:50]}"
    vs = [v for v in vs if ago(v["snippet"]["publishedAt"]) >= 2]; w = sorted(map(V, vs)); s = c["statistics"]
    if not w: return
    d = median(cr.seconds(v["contentDetails"]["duration"]) for v in vs); hr = [int(v["snippet"]["publishedAt"][11:13]) for v in vs]; f = min(ago(v["snippet"]["publishedAt"]) for v in vs); l = max(ago(v["snippet"]["publishedAt"]) for v in vs); sg = [g for g in SG if sum(g in v["snippet"]["title"] for v in vs) > .5 * len(vs)]
    return f"DEEP {W[i]} | {c['snippet']['title'][:26]} {c['snippet'].get('customUrl')} | age {ago(c['snippet']['publishedAt'])} subs {s.get('subscriberCount')} videos {s['videoCount']} | last {len(w)}: median {median(w):.0f} low10 {w[len(w)//10]} max {w[-1]} over10k {100*sum(x>=10000 for x in w)//len(w)}% top1share {100*w[-1]//max(1,sum(w))}% | {d:.0f}s | {len(w)/max(1,l-f):.1f}/day | hourUTC {median(hr):.0f} | {sg}"
with ThreadPoolExecutor(6) as x:
    for r in sorted(filter(None, x.map(deep, W))): print(r)
