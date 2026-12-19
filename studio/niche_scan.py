"""Faceless niche scan (owner, 19 Dec: "Youtube k saare faceless channels m ya wo hindi/english jo hum unse better
bna skte hai aur unse jyada views or subscription le skte hai").

One run, read-only, public data (YOUTUBE_API_KEY): for each niche, what people watched most in the last 7 days and,
above all, whether SMALL channels broke out there (a video far above that channel's usual views). That is where a
new or young channel of ours has a real chance. Gemini then watches the top video of the best niches (video_watch).

    python studio/niche_scan.py OUT_DIR      → niches.json + niches.md

About 20 searches (100 units each) + 3 units per channel looked at: about 2,500 of the 10,000 daily units.
"""
from __future__ import annotations

import datetime
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import channel_review as cr  # noqa: E402

# niche → (language, searches, how well our pipeline does it: 3 ready today, 2 small change, 1 new work)
NICHES = {
    "घर की सुरक्षा": ("hi", ["गैस सिलेंडर सावधानी", "ये गलती मत करना घर"], 3),
    "स्कैम / साइबर अलर्ट": ("hi", ["ऑनलाइन फ्रॉड से बचें", "cyber fraud alert hindi"], 3),
    "नए नियम / सरकारी": ("hi", ["नए नियम 1 जनवरी 2027", "सरकारी योजना 2027"], 3),
    "राशिफल / ज्योतिष": ("hi", ["2027 राशिफल shorts"], 3),
    "भक्ति status / भजन": ("hi", ["हनुमान जी status shorts"], 2),
    "भावुक / पौराणिक कथा": ("hi", ["पौराणिक कथा shorts", "भावुक कहानी shorts"], 3),
    "इतिहास के रहस्य": ("hi", ["इतिहास के रहस्य shorts"], 3),
    "विज्ञान / रोचक तथ्य": ("hi", ["रोचक तथ्य shorts"], 3),
    "गीता / प्रेरणा": ("hi", ["गीता ज्ञान shorts"], 2),
    "Indian mythology (EN)": ("en", ["indian mythology story", "hindu mythology explained"], 2),
    "Bhagavad Gita lessons (EN)": ("en", ["bhagavad gita lessons"], 2),
    "History mysteries (EN)": ("en", ["history mysteries shorts"], 2),
    "Science facts (EN)": ("en", ["science facts shorts"], 2),
    "True stories (EN)": ("en", ["true story shorts"], 1),
}
# advertisers, viewers and YouTube's own rules make these a bad fit for an automatic faceless channel
RISKY = ("health", "स्वास्थ्य", "इलाज", "money", "शेयर", "crypto", "crime", "अपराध", "kids", "बच्चों")
SMALL = 50_000          # subscribers: a "small" channel
BREAKOUT = 5.0          # views ÷ the channel's usual views


def channel_base(channel_id):
    """Subscribers, age and the median views of the channel's last 50 uploads (3 quota units)."""
    ch = cr.get("channels", {"part": "snippet,statistics,contentDetails", "id": channel_id})["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = cr.get("playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}).get("items", [])
    views = [v["views"] for v in cr.videos([i["contentDetails"]["videoId"] for i in items])]
    s = ch["statistics"]
    return dict(subscribers=int(s.get("subscriberCount", 0)), born=ch["snippet"]["publishedAt"][:10],
                usual_views=int(statistics.median(views)) if views else 0, uploads=int(s.get("videoCount", 0)))


def breakout(views, usual):
    return round(views / max(usual, 1), 1)


def judge(name, top, fit):
    """One niche: demand, how often small channels broke out, Shorts or long, and a rank score."""
    small = [v for v in top if v.get("subscribers") is not None and v["subscribers"] < SMALL
             and v.get("breakout", 0) >= BREAKOUT and v["views_per_day"] >= 5000]
    vpd = [v["views_per_day"] for v in top] or [0]
    risky = any(w in name.lower() for w in RISKY)
    shorts = sum(v["seconds"] <= 180 for v in top)
    return dict(niche=name, fit=fit, risky=risky, median_views_per_day=int(statistics.median(vpd)),
                small_breakouts=len(small), shorts=shorts, long=len(top) - shorts,
                score=0 if risky else round(len(small) * 3 + min(5.0, statistics.median(vpd) / 50000) + fit, 1),
                examples=sorted(small, key=lambda v: -v["views_per_day"])[:3] or top[:2])


def scan(now=None, per_niche=8):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    since = (now - datetime.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, bases = [], {}
    for name, (lang, queries, fit) in NICHES.items():
        ids, failed = [], []
        for q in queries:
            try:
                ids += [i["id"]["videoId"] for i in cr.get("search", {
                    "part": "snippet", "q": q, "type": "video", "order": "viewCount", "publishedAfter": since,
                    "regionCode": "IN", "relevanceLanguage": lang, "maxResults": 25})["items"]]
            except Exception as exc:  # noqa: BLE001 — e.g. 429: keep what we have
                failed.append(f"{q}: {getattr(exc, 'code', type(exc).__name__)}")
        top = []
        if ids:
            s = cr.summary(cr.videos(list(dict.fromkeys(ids))), now)
            top = s.get("top", [])[:per_niche]
            for v in top:
                try:
                    bases.setdefault(v["channel_id"], channel_base(v["channel_id"]))
                    b = bases[v["channel_id"]]
                    v.update(subscribers=b["subscribers"], born=b["born"], usual_views=b["usual_views"],
                             breakout=breakout(v["views"], b["usual_views"]))
                except Exception:  # noqa: BLE001
                    v.update(subscribers=None)
        row = judge(name, top, fit)
        row["failed_searches"] = failed
        row["lang"] = lang
        out.append(row)
    return sorted(out, key=lambda r: -r["score"])


def markdown(rows, date):
    lines = [f"# फेसलेस niche स्कैन {date} (पिछले 7 दिन, असली YouTube आँकड़े)", "",
             "score = छोटे चैनलों के breakout ×3 + मांग (आम views/दिन ÷ 50,000, अधिकतम 5) + हमारे सिस्टम से बनाना कितना आसान (1-3)", "",
             "| # | niche | score | छोटे चैनल breakout (≥5×, <50k subs) | आम views/दिन | Shorts/लंबी | हमारे लिए आसान |",
             "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        lines.append(f"| {i} | {r['niche']}{' ⚠️ जोखिम' if r['risky'] else ''} | {r['score']} | {r['small_breakouts']} | "
                     f"{r['median_views_per_day']} | {r['shorts']}/{r['long']} | {r['fit']} |")
    lines.append("")
    for r in rows[:8]:
        lines += [f"## {r['niche']}", ""]
        if r["failed_searches"]:
            lines.append(f"⚠️ खोज नहीं हुई: {r['failed_searches']}")
        for v in r["examples"]:
            lines.append(f"- {v['views_per_day']}/दिन · {v['seconds']}s · {v['channel']} ({v.get('subscribers')} subs, "
                         f"{v.get('born', '?')} से) · breakout {v.get('breakout', '?')}× · {v['title']} · youtu.be/{v['id']}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    argv = argv or sys.argv[1:]
    out = Path(argv[0] if argv else ".")
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    rows = scan(now)
    (out / "niches.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    text = markdown(rows, now.astimezone(cr.IST).date().isoformat())
    (out / "niches.md").write_text(text, encoding="utf-8")
    # Gemini watches the top video of the best 6 niches, in the same format as the daily review
    market = {r["niche"]: {"top": r["examples"][:1]} for r in rows[:6] if not r["risky"] and r["examples"]}
    (out / "review.json").write_text(json.dumps(dict(market=market), ensure_ascii=False), encoding="utf-8")
    (out / "review.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
