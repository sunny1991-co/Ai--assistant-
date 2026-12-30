"""Read only, no search units: what is running NOW. Small channels that had hits: their uploads of the last 7 days by views per hour; plus YouTube's own India chart and Google Trends India.  python studio/lab/themes.py"""
import datetime, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc)
SEEDS = {"bhakti": ["DHHEK728h8M", "G9-gfknYA9g", "0qD-KYCbaoA", "MR0i_2CHLO8", "LpmuGPfroLA", "kwS9pgAbk8M", "3up8F-UJB58", "151CDzOOPmY", "IdoOXP6PTuw", "WIqglT-uGwI", "c_zire2vZTg", "-sqvLQcGf0I", "iHP-b81s0d4", "_IMjTzK9cow", "0BJgRlV8Bb8", "Om_GghFNK9I", "f9WhgpkXD3Q", "ddwzm9Cn-m0", "wur67mY8d_Q", "TbyJlFZ8WcQ", "nUQTNnM2wAM", "PDeftiQpKj8", "MqZMy76g894", "7OCzcTQQ35c", "1_tB0_dB2tQ", "4MpZ1fGn87g", "P-l3DhNYVu8", "OKQYiTyc1k8", "hcekKmIap2Q", "1b45V7pWvAE", "udUveQF5XDs", "qXjX_t1gyrk"], "body": ["nh8HrZ5LTRo", "LBf3_GhpOig", "AyHBWMxRPgc", "f1ud5yFOYHw", "tI5yK505vq4", "GnCuDpYZCmY", "wlVWugBed5s", "MawjtYJMA8s", "SwfdeW6CIjY", "jsLR9L62Aok", "gEwQ4l2ztxs", "gj-EtpOnxo0", "9_WRD_uDMZ0", "ELfCEntTtgM"], "story": ["XyzWUyr_rLo", "I60PBKt88ow", "PEkkCwk_J0w", "QTampXdxtmA", "nh8HrZ5LTRo", "LxwOdHFgzks", "ioKb_pqGLI4", "lV4TiM6iNa0", "jlMVQxhuoAE", "z5bUSXc_q0Y", "g7idh0naf-s", "TQ5AlhRY6Mk", "EUqGsPqnCxY", "ZvDFOWzLZ74", "5_RHitKftcM", "zD5AoN47GAc", "0E5HwdPMQM8", "OGKDevOAiJ0", "LtNZC4Z6HA8", "yhwxe3NMJQ0", "N3nyw3azagc", "7TXLB6nJuug", "lTcYbUGKPDU", "hZL5J3rXXY8", "DVA8YapDXA4", "zswvTLSvyjo", "bQgJw1sNQwU", "rZhRuODDbow", "-BFc9nFIDYA", "BcqVyIg62G8", "gOZQUA1qX_U", "LEZfphumxhc"]}
hours = lambda v: max(6, (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 3600)
def line(tag, v): return f"{tag} | {v['views'] / hours(v):.0f}/h | {v['views']} | {hours(v) / 24:.1f}d | {v['seconds']}s | subs {v.get('subscribers', '')} | x{v.get('breakout', '')} | {v['id']} | {v['channel'][:24]} | {v['title'][:110]}"
def up(c):
    try: return [v for v in cr.channel_uploads(c, now, 7) if v["seconds"] <= 180]
    except Exception as e: print("ERR", c, type(e).__name__, str(e)[:60]); return []  # noqa: BLE001,E701
for g, ids in SEEDS.items():
    ch = list(dict.fromkeys(v["channel_id"] for v in cr.videos(ids)))
    with ThreadPoolExecutor(6) as p: vs = [v for r in p.map(up, ch) for v in r]
    print(f"NOW {g} | channels {len(ch)} | Shorts in 7 days {len(vs)} | 1 lakh+ {sum(v['views'] >= 1e5 for v in vs)}")
    for v in sorted(vs, key=lambda v: -v["views"] / hours(v))[:22]: print(line("NOW " + g, v))
for cat in ("", "24", "27", "28", "1", "22"):
    try:
        r = cr.get("videos", {"part": "snippet,statistics,contentDetails", "chart": "mostPopular", "regionCode": "IN", "maxResults": 50, **({"videoCategoryId": cat} if cat else {})})["items"]
        for i in r[:12]: print(f"CHART {cat or 'all'} | {i['statistics'].get('viewCount')} | {cr.seconds(i['contentDetails']['duration'])}s | {i['snippet']['channelTitle'][:24]} | {i['snippet']['title'][:100]}")
    except Exception as e: print("CHART", cat, type(e).__name__, str(e)[:80])  # noqa: BLE001,E701
try:
    x = urllib.request.urlopen(urllib.request.Request("https://trends.google.com/trending/rss?geo=IN", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode()
    for i in re.findall(r"<item>(.*?)</item>", x, re.S)[:25]: print("GOOGLE |", " | ".join(re.sub("<.*?>", "", t)[:110] for t in re.findall(r"<title>.*?</title>|<ht:approx_traffic>.*?</ht:approx_traffic>|<ht:news_item_title>.*?</ht:news_item_title>", i, re.S)[:3]))
except Exception as e: print("GOOGLE", type(e).__name__, str(e)[:80])  # noqa: BLE001,E701
# looked: 25 Dec morning

# Best hour (owner, 25 Dec: publish when most people are active): Shorts of the last 30 days by the IST hour of upload, each against the median of its own channel
import statistics as st
def up30(c):
    try: return [v for v in cr.channel_uploads(c, now, 30) if v["seconds"] <= 180]
    except Exception: return []  # noqa: BLE001
IST = datetime.timedelta(hours=5, minutes=30)
for g, ids in SEEDS.items():
    ch = list(dict.fromkeys(v["channel_id"] for v in cr.videos(ids)))
    with ThreadPoolExecutor(6) as p: per = [r for r in p.map(up30, ch) if len(r) >= 6]
    H = {}
    for r in per:
        r = [v for v in r if hours(v) >= 48]
        if len(r) < 6: continue
        m = max(1, st.median(v["views"] for v in r))
        for v in r: H.setdefault((datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00")) + IST).hour, []).append((v["views"] / m, v["channel_id"]))
    print(f"HOUR {g} channels {len(per)} | " + " | ".join(f"{h:02d}h n{len(x)} ch{len({c for _, c in x})} med x{st.median(a for a, _ in x):.2f} hit {sum(a >= 5 for a, _ in x) / len(x) * 100:.0f}%" for h, x in sorted(H.items())))
# trend look 26 Dec
# daily look 28 Dec 09:25 IST
# trend look 28 Dec 16:58 IST
# trend look 29 Dec 09:25 IST
# trend look 30 Dec 09:25 IST
