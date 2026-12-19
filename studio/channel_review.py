"""Daily channel review (owner, 19 Dec: "per day review karo humare channel or uske jaise channel aur dekho logo
ko is time kaisi video dekh rahe hai").

Reads, never writes: our two channels (their own OAuth tokens, read-only calls) and what similar channels published
in the last 7 days that people watch most (public data, the YOUTUBE_API_KEY). Writes review.json and review.md.

    python studio/channel_review.py OUT_DIR
"""
from __future__ import annotations

import collections
import datetime
import json
import os
import re
import statistics
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://www.googleapis.com/youtube/v3/"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
# what people type for each of our channels (kept small: one search costs 100 quota units)
QUERIES = {
    "भजन और भाग्य": ["आज का राशिफल", "राशिफल 2027", "भक्ति कहानी shorts", "भावुक कहानी भगवान", "हनुमान भजन shorts",
                     "आरती shorts", "व्रत कथा", "सनातन रहस्य"],
    "सच समझो": ["असली सच shorts", "क्या सच में", "नए नियम 1 जनवरी", "रोचक तथ्य shorts", "gas cylinder facts",
                "train facts hindi", "सरकारी योजना 2027", "विज्ञान तथ्य shorts"],
}
OURS = {"भजन और भाग्य": "YT_TOKEN_OWNER", "सच समझो": "YT_REFRESH_TOKEN_KHOJ"}
STOP = set("का की के है में से को और पर ये यह वह क्या क्यों कैसे एक हो तो भी ही नहीं shorts short facts hindi".split())


def get(path, params, token=None, opener=urlopen):
    if not token:
        params = dict(params, key=os.environ["YOUTUBE_API_KEY"])
    req = Request(API + path + "?" + urlencode(params), headers={"Authorization": "Bearer " + token} if token else {})
    with opener(req, timeout=60) as r:
        return json.load(r)


def access_token(refresh):
    body = urlencode({"client_id": os.environ["YOUTUBE_CLIENT_ID"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
                      "refresh_token": refresh, "grant_type": "refresh_token"}).encode()
    with urlopen(Request("https://oauth2.googleapis.com/token", data=body), timeout=60) as r:
        return json.load(r)["access_token"]


def seconds(iso):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    d, h, mi, s = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + s


def videos(ids, token=None):
    out = []
    for k in range(0, len(ids), 50):
        for v in get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids[k:k + 50])}, token)["items"]:
            s = v["statistics"]
            out.append(dict(id=v["id"], channel=v["snippet"]["channelTitle"], channel_id=v["snippet"]["channelId"],
                            title=v["snippet"]["title"], views=int(s.get("viewCount", 0)), likes=int(s.get("likeCount", 0)),
                            comments=int(s.get("commentCount", 0)), seconds=seconds(v["contentDetails"]["duration"]),
                            published=v["snippet"]["publishedAt"]))
    return out


def bucket(sec):
    return "≤60s" if sec <= 60 else "1–3 min" if sec <= 180 else "3–10 min" if sec <= 600 else ">10 min"


def summary(items, now):
    """What works: length buckets, title shapes, upload hours (IST) and the words of the best titles."""
    if not items:
        return {}
    per_day = lambda v: v["views"] / max(1.0, (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400)
    for v in items:
        v["views_per_day"] = round(per_day(v))
    med = lambda xs: int(statistics.median(xs)) if xs else 0
    by = collections.defaultdict(list)
    for v in items:
        by[bucket(v["seconds"])].append(v["views_per_day"])
    hours = collections.Counter(datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00")).astimezone(IST).hour
                                for v in sorted(items, key=lambda v: -v["views_per_day"])[:40])
    top = sorted(items, key=lambda v: -v["views_per_day"])[:40]
    words = collections.Counter(w for v in top for w in set(re.findall(r"[\u0900-\u097fA-Za-z0-9]+", v["title"].lower()))
                                if w not in STOP and len(w) > 2 and not w.isdigit())
    return dict(
        videos=len(items),
        length_median_views_per_day={k: (len(x), med(x)) for k, x in sorted(by.items())},
        question_title=(med([v["views_per_day"] for v in items if "?" in v["title"]]),
                        med([v["views_per_day"] for v in items if "?" not in v["title"]])),
        best_hours_ist=hours.most_common(5),
        top_words=words.most_common(20),
        top=[{k: v[k] for k in ("title", "channel", "views", "views_per_day", "seconds", "comments", "id")} for v in top[:15]],
    )


def our_channel(name, env):
    refresh = os.environ.get(env)
    if not refresh:
        return dict(error=f"{env} नहीं मिला")
    token = access_token(refresh)
    ch = get("channels", {"part": "snippet,statistics,contentDetails", "mine": "true"}, token)["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = get("playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": 20}, token).get("items", [])
    vids = videos([i["contentDetails"]["videoId"] for i in items], token)
    s = ch["statistics"]
    return dict(title=ch["snippet"]["title"], subscribers=int(s.get("subscriberCount", 0)), views=int(s.get("viewCount", 0)),
                videos=int(s.get("videoCount", 0)),
                latest=[{k: v[k] for k in ("title", "views", "likes", "comments", "seconds", "published")} for v in vids])


def review(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    since = (now - datetime.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = dict(date=now.astimezone(IST).date().isoformat(), ours={}, market={})
    for side, qs in QUERIES.items():
        try:
            out["ours"][side] = our_channel(side, OURS[side])
        except Exception as exc:  # noqa: BLE001 — one channel failing must not stop the review
            out["ours"][side] = dict(error=f"{type(exc).__name__}: {str(exc)[:200]}")
        ids = []
        for q in qs:
            ids += [i["id"]["videoId"] for i in get("search", {"part": "snippet", "q": q, "type": "video", "order": "viewCount",
                    "publishedAfter": since, "regionCode": "IN", "relevanceLanguage": "hi", "maxResults": 25})["items"]]
        out["market"][side] = summary(videos(list(dict.fromkeys(ids))), now)
    return out


def markdown(r):
    lines = [f"# चैनल रिव्यू {r['date']}", ""]
    for side, m in r["market"].items():
        o = r["ours"].get(side, {})
        lines += [f"## {side}", ""]
        if o.get("error"):
            lines += [f"हमारा चैनल: पढ़ नहीं पाए ({o['error']})", ""]
        else:
            lines += [f"हमारा चैनल: {o['subscribers']} subscribers, {o['views']} views, {o['videos']} videos", ""]
            lines += [f"- {v['views']} views · {v['seconds']}s · {v['title']}" for v in o["latest"][:8]] + [""]
        if m:
            lines += ["पिछले 7 दिन, मिलते-जुलते चैनल (views/दिन):", ""]
            lines += [f"- {v['views_per_day']}/दिन · {v['seconds']}s · {v['channel']} · {v['title']}" for v in m["top"][:10]]
            lines += ["", f"लंबाई: {m['length_median_views_per_day']}", f"'?' वाला शीर्षक बनाम बिना: {m['question_title']}",
                      f"अपलोड का समय (IST): {m['best_hours_ist']}", f"ज़्यादा चलने वाले शब्द: {[w for w, _ in m['top_words']]}", ""]
    return "\n".join(lines)


def main(argv=None):
    argv = argv or sys.argv[1:]
    out = Path(argv[0] if argv else ".")
    out.mkdir(parents=True, exist_ok=True)
    r = review()
    (out / "review.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "review.md").write_text(markdown(r), encoding="utf-8")
    print(markdown(r))


if __name__ == "__main__":
    main()
