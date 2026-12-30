"""Read only: what runs NOW among LONG Hindi films (owner, 30 Dec: 'youtube pr kya chal raha hai'): uploads of the last 30 days, 4 minutes and longer, against the usual of the same channel."""
import datetime, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import channel_review as cr
now = datetime.datetime.now(datetime.timezone.utc); root = Path(__file__).resolve().parents[1]
txt = "".join(p.read_text() for p in [*(root / "daily").glob("*.md"), *(root / "daily").glob("*.txt")])
H = sorted(set(re.findall(r"@([A-Za-z0-9_.-]{5,40})", txt)) | {"XAnimating"})[:140]
def ch(h):
    try: c = cr.get("channels", {"part": "snippet,statistics", "forHandle": "@" + h})["items"][0]; return h, c["id"], int(c["statistics"].get("subscriberCount", 0))
    except Exception: return None  # noqa: BLE001
def up(c):
    try: return c, [v for v in cr.channel_uploads(c[1], now, 30) if v["seconds"] >= 240]
    except Exception: return c, []  # noqa: BLE001
with ThreadPoolExecutor(8) as p: C = [c for c in p.map(ch, H) if c]; R = [r for r in p.map(up, C) if r[1]]
age = lambda v: (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400
print("CH channels", len(C), "with long films in 30 days", len(R))
for c, v in sorted(R, key=lambda r: -st.median(x["views"] for x in r[1])): print(f"CH {c[0]} | subs {c[2]} | films {len(v)} | median {st.median(x['views'] for x in v):.0f} | best {max(x['views'] for x in v)} | minutes {st.median(x['seconds'] for x in v)/60:.0f}")
A = sorted([(x["views"] / max(1, age(x)), c, x) for c, v in R for x in v], key=lambda a: -a[0])
for d, c, x in A[:70]: print(f"TOP {d:.0f}/day | {x['views']} | {age(x):.0f}d | {x['seconds']/60:.0f}m | {c[0]} {c[2]} | {x['title'][:110]}")
