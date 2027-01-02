"""Read only (owner, 30 Dec: 'dusri kahani ya rashifal wala channel, sabse acha humare liye konsa rahega'): the SAME count for both kinds, with those that failed.
Newest uploads (order=date, 3-20 days old, longer than 4 minutes) of both subjects -> every Hindi channel 14-250 days old behind them -> ALL its long films of the last 60 days."""
import sys, datetime, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ"); ago = lambda s: (now - datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))).days
SG = "मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
Q = {"sign": [s + " राशि" for s in SG], "business": ["कंपनी की सच्ची कहानी", "business story hindi", "success story hindi company", "brand history hindi", "गरीब लड़के ने बनाई कंपनी", "case study hindi business animation"],
     "story": ["सच्ची घटना एनिमेशन कहानी", "true story hindi animation", "पुराने ज़माने का भारत", "असली कहानी भारत इतिहास", "indian history story hindi animated", "100 साल पहले भारत कैसे रहते थे"]}
def srch(a):
    k, q, d = a
    try: return k, [i["snippet"]["channelId"] for i in cr.get("search", {"part": "snippet", "type": "video", "q": q, "order": "date", "videoDuration": d, "publishedAfter": iso(20), "publishedBefore": iso(3), "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi"})["items"]]
    except Exception as e: print("ERR", q, d, str(e)[:120]); return k, []  # noqa: BLE001
with ThreadPoolExecutor(3) as x: R = list(x.map(srch, [(k, q, d) for k, l in Q.items() for q in l for d in ("medium", "long")]))
kind = {}
for k, l in R:
    for c in l: kind.setdefault(c, k)
ids = list(kind); C = [c for k in range(0, len(ids), 50) for c in cr.get("channels", {"part": "snippet,statistics", "id": ",".join(ids[k:k + 50])}).get("items", [])]
C = [c for c in C if 14 <= ago(c["snippet"]["publishedAt"]) <= 250]
def look(c):
    try: v = [x for x in cr.channel_uploads(c["id"], now, 60) if x["seconds"] >= 240 and ago(x["published"]) >= 2]
    except Exception: return None  # noqa: BLE001
    if len(v) < 3: return None
    k = kind[c["id"]]; w = sorted(x["views"] for x in v); T = " ".join(x["title"] for x in v)
    if not re.search("[\u0900-\u097f]", T) and "hindi" not in T.lower(): return None
    if k == "sign":
        own = [g for g in SG if sum(g in x["title"] for x in v) > .5 * len(v)]; k = "ONE-SIGN" if len(own) == 1 else "ALL-SIGNS"; own = own[0] if len(own) == 1 else ""
    else: own = ""
    return k, own, c["snippet"]["title"][:28], c["snippet"].get("customUrl"), ago(c["snippet"]["publishedAt"]), int(c["statistics"].get("subscriberCount", 0)), len(w), median(w), w[len(w) // 10], w[-1], median(x["seconds"] for x in v) / 60, v
with ThreadPoolExecutor(8) as x: L = [r for r in x.map(look, C) if r]
print("channels seen", len(ids), "young", len(C), "with three long films", len(L))
P = lambda l, f: f"{sum(map(f, l))}/{len(l)} = {100 * sum(map(f, l)) // max(1, len(l))}%"
for k in ("ONE-SIGN", "ALL-SIGNS", "business", "story"):
    l = [r for r in L if r[0] == k]
    if l: print("GROUP", k, "channels", len(l), "| middle channel's median", round(median(r[7] for r in l)), "| median over 1,000:", P(l, lambda r: r[7] >= 1000), "| over 5,000:", P(l, lambda r: r[7] >= 5000), "| 1,000 subs:", P(l, lambda r: r[5] >= 1000), "| one film over 1 lakh:", P(l, lambda r: r[9] >= 100000), "| minutes", round(median(r[10] for r in l)), "| films in 60 days", round(median(r[6] for r in l)))
for s in SG:
    l = [r for r in L if r[1] == s]; print("SIGN", s, "channels", len(l), "| medians", sorted((round(r[7]) for r in l), reverse=True))
for r in sorted(L, key=lambda r: (r[0], -r[7])): print(f"CH {r[0]} {r[1]} | {r[2]} {r[3]} | age {r[4]} subs {r[5]} | films {r[6]} median {r[7]:.0f} low {r[8]} best {r[9]} | {r[10]:.0f} min")
F = re.compile("सावधान|खतर|मौत|बर्बाद|धोखा|दुश्मन|रोओगे|भूलकर|बुरी|डर|संकट|गलती"); v = [x for r in L if r[0] == "ONE-SIGN" for x in r[11]]
for n, l in (("frightening", [x for x in v if F.search(x["title"])]), ("not frightening", [x for x in v if not F.search(x["title"])])):
    if l: print("TITLES", n, len(l), "median", round(median(x["views"] for x in l)))
for x in sorted((x for x in v if not F.search(x["title"])), key=lambda x: -x["views"])[:12]: print("CALM", x["views"], round(x["seconds"] / 60), "min", x["title"][:110])
