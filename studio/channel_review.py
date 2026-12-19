"""Daily channel review (owner, 19 Dec: "per day review karo humare channel or uske jaise channel aur dekho logo
ko is time kaisi video dekh rahe hai").

Reads, never writes: our two channels (their own OAuth tokens, read-only calls) and what similar channels published
in the last 7 days that people watch most (public data, the YOUTUBE_API_KEY). Writes review.json and review.md.

    python studio/channel_review.py OUT_DIR
    python studio/channel_review.py compare OUT_DIR PACKAGES_DIR   → scorecard of our new videos vs today's winners

Owner (19 Dec): "pehle tum khud compare karo, uske baad public karna jab tumhe lage ki haan unse better bana li hai".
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
QUERIES = {     # per kind of video: (our channel, what people type)
    "राशिफल": ("भजन और भाग्य", ["आज का राशिफल", "राशिफल 2027", "राशि shorts"]),
    "कथा": ("भजन और भाग्य", ["भक्ति कहानी shorts", "भावुक कहानी भगवान", "व्रत कथा", "सनातन रहस्य"]),
    "भजन": ("भजन और भाग्य", ["हनुमान भजन shorts", "आरती shorts", "नया भजन"]),
    "सच": ("सच समझो", ["असली सच shorts", "क्या सच में", "नए नियम 1 जनवरी", "रोचक तथ्य shorts", "gas cylinder facts",
                      "train facts hindi", "सरकारी योजना 2027", "विज्ञान तथ्य shorts"]),
}
# lengths the owner chose on purpose: never a "loss" in the scorecard (the full Rashifal Short up to 179 s, 16 Dec)
OWNER_LENGTH = {("राशिफल", "short.mp4")}
OURS = {"भजन और भाग्य": "YT_TOKEN_OWNER", "सच समझो": "YT_REFRESH_TOKEN_KHOJ"}
STOP = set("का की के है में से को और पर ये यह वह क्या क्यों कैसे एक हो तो भी ही नहीं shorts short facts hindi".split())


UNITS = collections.Counter()   # official quota cost: search 100, everything we read here 1


def get(path, params, token=None, opener=urlopen):
    UNITS[path] += 100 if path == "search" else 1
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
                            published=v["snippet"]["publishedAt"],
                            thumb=((v["snippet"].get("thumbnails") or {}).get("high") or {}).get("url", ""),
                            description=v["snippet"].get("description", "")[:400], tags=v["snippet"].get("tags", [])[:12]))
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
        top=[{k: v.get(k) for k in ("title", "channel", "channel_id", "views", "views_per_day", "seconds", "comments", "id",
                                     "thumb", "description", "tags")}
             for v in top[:15]],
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


def top_comments(video_id, n=20):
    """What viewers say on a top video (public comments, most relevant first); [] when comments are off."""
    try:
        items = get("commentThreads", {"part": "snippet", "videoId": video_id, "order": "relevance", "maxResults": n,
                                       "textFormat": "plainText"})["items"]
    except Exception:  # noqa: BLE001 — comments disabled or the video is gone
        return []
    out = []
    for i in items:
        c = i["snippet"]["topLevelComment"]["snippet"]
        out.append(dict(text=" ".join(c.get("textDisplay", "").split())[:160], likes=int(c.get("likeCount", 0))))
    return sorted(out, key=lambda c: -c["likes"])


def channel_habits(channel_id, now):
    """How a winning channel works: size, age, uploads in the last 7 days, Shorts vs long, upload hours (IST)."""
    ch = get("channels", {"part": "snippet,statistics,contentDetails", "id": channel_id})["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = get("playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}).get("items", [])
    recent = videos([i["contentDetails"]["videoId"] for i in items])
    week = [v for v in recent if (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).days < 7]
    hours = collections.Counter(datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00")).astimezone(IST).hour
                                for v in week)
    s = ch["statistics"]
    return dict(channel=ch["snippet"]["title"], subscribers=int(s.get("subscriberCount", 0)),
                born=ch["snippet"]["publishedAt"][:10], uploads_7d=len(week),
                shorts_7d=sum(v["seconds"] <= 180 for v in week), long_7d=sum(v["seconds"] > 180 for v in week),
                hours_ist=[h for h, _ in hours.most_common(3)],
                median_views_7d=int(statistics.median([v["views"] for v in week])) if week else 0)


def deep(m, now, videos_n=5, channels_n=5):
    """Comments on the top videos and the habits of the top channels of one kind."""
    top = (m or {}).get("top", [])
    said = []
    for v in top[:videos_n]:
        cs = top_comments(v["id"])
        said.append(dict(id=v["id"], title=v["title"], comments=cs[:5]))
    words = collections.Counter(w for x in said for c in x["comments"]
                                for w in set(re.findall(r"[\u0900-\u097fA-Za-z]+", c["text"].lower()))
                                if w not in STOP and len(w) > 2)
    habits, seen = [], set()
    for v in top:
        if v.get("channel_id") and v["channel_id"] not in seen and len(seen) < channels_n:
            seen.add(v["channel_id"])
            try:
                habits.append(channel_habits(v["channel_id"], now))
            except Exception as exc:  # noqa: BLE001
                habits.append(dict(channel=v.get("channel"), error=type(exc).__name__))
    return dict(comments=said, comment_words=words.most_common(20), habits=habits)


# ---------- competitor watchlist (owner, 19 Dec: "unlimited youtube ko tumse connected rake") ----------
# A search costs 100 units; following a channel's uploads costs 3. So each day's winners are remembered and
# followed cheaply, and only one search per kind (rotating through QUERIES) looks for new channels.
WATCH_PER_KIND = 5   # owner (19 Dec): "Etni videos mt dekho, kuch top channel dekho"


def todays_query(qs, now):
    return qs[now.astimezone(IST).timetuple().tm_yday % len(qs)]


def watchlist_update(watch, market, date, per_kind=WATCH_PER_KIND):
    """Only a few top channels per kind: the channels behind today's best videos come first, then the ones
    followed before (most recently seen first), at most `per_kind` for each kind."""
    old = dict(watch or {})
    out = {}
    for kind, m in (market or {}).items():
        mine = []
        for v in (m or {}).get("top", []):
            cid = v.get("channel_id")
            if cid and cid not in mine and cid not in out:
                mine.append(cid)
        mine += [cid for cid, w in sorted(old.items(), key=lambda kv: kv[1]["last_seen"], reverse=True)
                 if w.get("kind") == kind and cid not in mine and cid not in out]
        for cid in mine[:per_kind]:
            title = next((v.get("channel", "") for v in (m or {}).get("top", []) if v.get("channel_id") == cid),
                         old.get(cid, {}).get("title", ""))
            seen_today = any(v.get("channel_id") == cid for v in (m or {}).get("top", []))
            out[cid] = dict(kind=kind, title=title, added=old.get(cid, {}).get("added", date),
                            last_seen=date if seen_today else old[cid]["last_seen"])
    return out


def channel_uploads(channel_id, now, days=7):
    """A watched channel's videos of the last `days` days with their breakout (views ÷ the channel's usual video):
    channels 1 + playlistItems 1 + videos 1 = 3 units."""
    ch = get("channels", {"part": "snippet,statistics,contentDetails", "id": channel_id})["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = get("playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}).get("items", [])
    recent = videos([i["contentDetails"]["videoId"] for i in items])
    usual = statistics.median([v["views"] for v in recent]) if recent else 0
    subs = int(ch["statistics"].get("subscriberCount", 0))
    out = []
    for v in recent:
        if (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).days < days:
            out.append(dict(v, subscribers=subs, breakout=round(v["views"] / max(usual, 1), 1)))
    return out


def review(now=None, watch=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    since = (now - datetime.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = dict(date=now.astimezone(IST).date().isoformat(), ours={}, market={})
    for side, env in OURS.items():
        try:
            out["ours"][side] = our_channel(side, env)
        except Exception as exc:  # noqa: BLE001 — one channel failing must not stop the review
            out["ours"][side] = dict(error=f"{type(exc).__name__}: {str(exc)[:200]}")
    watch = watch or {}
    for kind, (side, qs) in QUERIES.items():
        ids, failed = [], []
        q = todays_query(qs, now)
        try:
            ids += [i["id"]["videoId"] for i in get("search", {"part": "snippet", "q": q, "type": "video", "order": "viewCount",
                    "publishedAfter": since, "regionCode": "IN", "relevanceLanguage": "hi", "maxResults": 50})["items"]]
        except Exception as exc:  # noqa: BLE001 — e.g. 429 when the day's API quota is used up: keep what we have
            failed.append(f"{q}: {getattr(exc, 'code', type(exc).__name__)}")
        try:
            found = videos(list(dict.fromkeys(ids))) if ids else []
            followed = []
            for cid, w in watch.items():
                if w.get("kind") == kind:
                    try:
                        followed += channel_uploads(cid, now)
                    except Exception:  # noqa: BLE001 — a deleted or hidden channel is skipped
                        pass
            seen = {v["id"] for v in found}
            pool = found + [v for v in followed if v["id"] not in seen]
            m = dict(summary(pool, now) if pool else {}, side=side, query=q, followed_channels=sum(
                1 for w in watch.values() if w.get("kind") == kind), followed_videos=len(followed))
            m["breakouts"] = sorted(({k: v[k] for k in ("id", "title", "channel", "views", "subscribers", "breakout", "seconds")}
                                     for v in followed if v["breakout"] >= 5 and v["views"] >= 10000),
                                    key=lambda v: -v["breakout"])[:8]
            if pool:
                m["deep"] = deep(m, now)
        except Exception as exc:  # noqa: BLE001
            m = dict(side=side, error=f"{type(exc).__name__}: {str(exc)[:160]}")
        if failed:
            m["failed_searches"] = failed
        out["market"][kind] = m
    out["units"] = dict(UNITS, total=sum(UNITS.values()))   # UNITS already holds units, not calls
    return out


def markdown(r):
    lines = [f"# चैनल रिव्यू {r['date']}", ""]
    if r.get("units"):
        lines += [f"YouTube API खर्च आज: लगभग {r['units']['total']} units (रोज़ की सीमा 10,000)", ""]
    for side, o in r["ours"].items():
        lines += [f"## {side}", ""]
        if o.get("error"):
            lines += [f"हमारा चैनल: पढ़ नहीं पाए ({o['error']})", ""]
        else:
            lines += [f"हमारा चैनल: {o['subscribers']} subscribers, {o['views']} views, {o['videos']} videos", ""]
            lines += [f"- {v['views']} views · {v['seconds']}s · {v['title']}" for v in o["latest"][:8]] + [""]
    for kind, m in r["market"].items():
        lines += [f"## {kind} ({m.get('side', '')})", ""]
        if m.get("failed_searches") or m.get("error"):
            lines += [f"⚠️ कुछ खोज नहीं हो पाईं (YouTube API की आज की सीमा?): {m.get('failed_searches') or m.get('error')}", ""]
        if m.get("top"):
            lines += ["पिछले 7 दिन, मिलते-जुलते चैनल (views/दिन):", ""]
            lines += [f"- {v['views_per_day']}/दिन · {v['seconds']}s · {v['channel']} · {v['title']} · youtu.be/{v['id']}"
                      for v in m["top"][:10]]
            lines += ["", f"लंबाई: {m['length_median_views_per_day']}", f"'?' वाला शीर्षक बनाम बिना: {m['question_title']}",
                      f"अपलोड का समय (IST): {m['best_hours_ist']}", f"ज़्यादा चलने वाले शब्द: {[w for w, _ in m['top_words']]}", ""]
        if m.get("breakouts"):
            lines += [f"देखे गए चैनलों ({m.get('followed_channels', 0)}) की नई वीडियो जो अपने चैनल से कई गुना चलीं:", ""]
            lines += [f"- {v['breakout']}× · {v['views']} views · {v['seconds']}s · {v['channel']} ({v['subscribers']} subs) · "
                      f"{v['title']} · youtu.be/{v['id']}" for v in m["breakouts"]] + [""]
        d = m.get("deep") or {}
        if d.get("habits"):
            lines += ["जीतने वाले चैनलों की आदत (पिछले 7 दिन):", ""]
            for h in d["habits"]:
                lines.append(f"- {h.get('channel')}: पढ़ नहीं पाए" if h.get("error") else
                             f"- {h['channel']}: {h['subscribers']} subs, {h['born']} से, {h['uploads_7d']} वीडियो "
                             f"({h['shorts_7d']} Shorts, {h['long_7d']} लंबी), समय {h['hours_ist']}, आम views {h['median_views_7d']}")
            lines.append("")
        if d.get("comments"):
            lines += ["लोग क्या कह रहे हैं (टॉप वीडियो के कमेंट):", ""]
            for x in d["comments"]:
                for c in x["comments"][:3]:
                    lines.append(f"- 👍{c['likes']} {c['text']}  ({x['title'][:40]})")
            lines += ["", f"कमेंट में बार-बार: {[w for w, _ in d.get('comment_words', [])]}", ""]
        for v in m.get("top", [])[:3]:
            if v.get("description") or v.get("tags"):
                first = (v.get("description") or "").strip().splitlines()[:1]
                lines.append(f"- विवरण की पहली लाइन: {first[0][:120] if first else '-'} · टैग: {', '.join(v.get('tags') or [])[:120]}")
        lines.append("")
    return "\n".join(lines)


# ---------- our new videos vs today's winners ----------
GREETING = re.compile(r"^\s*(नमस्ते|नमस्कार|जय श्री|राम राम|हेलो|hello|आज\s+\d|\d{1,2}\s+\S+\s+20\d\d)", re.I)


def kind_of(package, title=""):
    """Which market a video of ours is compared with."""
    if package.startswith("khoj-"):
        return "सच"
    if "music" in package or re.search(r"नया (भजन|आरती|गाना)", title):
        return "भजन"
    if re.search(r"राशि", title) or package.startswith("varsh-short"):
        return "राशिफल"
    return "कथा"


def winning_band(m):
    """The length bucket with the most views per day among those with at least 5 videos."""
    bands = {k: med for k, (n, med) in (m or {}).get("length_median_views_per_day", {}).items() if n >= 5}
    return max(bands, key=bands.get) if bands else None


def first_line(script, video):
    stem = Path(video).stem
    for key in (stem, "short" if stem != "long" else "long", "long"):
        scenes = script.get(key) if isinstance(script, dict) else None
        if isinstance(scenes, list):
            for x in scenes:
                if isinstance(x, dict) and str(x.get("text", "")).strip():
                    return str(x["text"]).strip()
    return ""


def duration(path):
    import subprocess
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                             capture_output=True, text=True, timeout=60).stdout.strip()
        return float(out)
    except (ValueError, OSError, subprocess.SubprocessError):
        return 0.0


def score(package_dir, market, length_of=duration):
    """One row per video in a release package: what wins today vs what ours has. Each check True/False."""
    import youtube_upload
    import yt_title
    package_dir = Path(package_dir)
    meta_text = (package_dir / "youtube.txt").read_text(encoding="utf-8") if (package_dir / "youtube.txt").is_file() else ""
    script = {}
    if (package_dir / "script.json").is_file():
        try:
            script = json.loads((package_dir / "script.json").read_text(encoding="utf-8"))
        except ValueError:
            script = {}
    rows = []
    for video in sorted(p for p in package_dir.glob("*.mp4") if not p.stem.endswith("-en")):
        try:
            meta = youtube_upload.parse_metadata(meta_text, video.name)
        except ValueError as exc:
            rows.append(dict(package=package_dir.name, video=video.name, error=str(exc)))
            continue
        title = meta["title"]
        kind = kind_of(package_dir.name, title)
        m = market.get(kind) or {}
        band = winning_band(m)
        q_win = bool(m.get("question_title")) and m["question_title"][0] > m["question_title"][1]
        sec = length_of(video)
        line = first_line(script, video.name)
        checks = {   # True wins, False loses, None could not be checked (counts as not won)
            "शीर्षक हुक पहले": not yt_title.problems(title),
            "सवाल वाला शीर्षक": ("?" in title) if q_win else True,
            "जीतने वाली लंबाई": True if (kind, video.name) in OWNER_LENGTH or band is None else bucket(sec) == band,
            "पहली लाइन हुक": (not GREETING.search(line)) if line else None,
            "थंबनेल": any(package_dir.glob("thumbnail*.jpg")),
        }
        rows.append(dict(package=package_dir.name, video=video.name, kind=kind, title=title, seconds=round(sec), band=band,
                         title_problems=yt_title.problems(title), first_line=line[:120], checks=checks,
                         wins=all(v is True for v in checks.values())))
    return rows


def side_by_side(rows, market, thumbs_dir, out):
    """Our thumbnail next to today's top 3 of the same kind, at phone size (320 px wide each)."""
    from PIL import Image
    pics = []
    for r in rows:
        mine = sorted(Path(thumbs_dir, r["package"]).glob("thumbnail*.jpg"))
        theirs = sorted(Path(thumbs_dir, "theirs", r["kind"]).glob("*.jpg"))[:3]
        if mine:
            pics.append([mine[0]] + theirs)
    if not pics:
        return None
    sheet = Image.new("RGB", (4 * 330, len(pics) * 190), "white")
    for y, row in enumerate(pics):
        for x, path in enumerate(row):
            with Image.open(path) as im:
                sheet.paste(im.convert("RGB").resize((320, 180)), (x * 330, y * 190))
    sheet.save(out, quality=90)
    return out


def save_their_thumbs(market, out, opener=urlopen):
    for kind, m in market.items():
        folder = Path(out) / "theirs" / kind
        folder.mkdir(parents=True, exist_ok=True)
        for i, v in enumerate((m or {}).get("top", [])[:10]):
            if v.get("thumb", "").startswith("https://i.ytimg.com/"):
                try:
                    with opener(v["thumb"], timeout=30) as r:
                        (folder / f"{i:02d}.jpg").write_bytes(r.read())
                except OSError:
                    pass


def compare(review_dir, packages_dir):
    review_dir, packages_dir = Path(review_dir), Path(packages_dir)
    r = json.loads((review_dir / "review.json").read_text(encoding="utf-8"))
    save_their_thumbs(r["market"], packages_dir)
    rows = [row for d in sorted(p for p in packages_dir.iterdir() if p.is_dir() and p.name != "theirs")
            for row in score(d, r["market"])]
    (review_dir / "scorecard.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    side_by_side([x for x in rows if "checks" in x], r["market"], packages_dir, review_dir / "side-by-side.jpg")
    lines = ["", "## हमारी नई वीडियो बनाम आज के विजेता", ""]
    for x in rows:
        if "error" in x:
            lines.append(f"- {x['package']}/{x['video']}: पढ़ नहीं पाए ({x['error']})")
            continue
        miss = [k for k, ok in x["checks"].items() if ok is False] + x.get("title_problems", [])
        unknown = [k for k, ok in x["checks"].items() if ok is None]
        lines.append(f"- {'✅' if x['wins'] else '❌'} [{x['kind']}] {x['package']}/{x['video']} · {x['seconds']}s "
                     f"(जीतने वाली: {x['band']}) · {x['title']}" + (f" — कमी: {', '.join(miss)}" if miss else "")
                     + (f" — जाँच नहीं: {', '.join(unknown)}" if unknown else ""))
    if not rows:
        lines.append("- आज कोई नया पैकेज नहीं बना")
    with open(review_dir / "review.md", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return rows


def main(argv=None):
    argv = argv or sys.argv[1:]
    if argv and argv[0] == "compare":
        compare(argv[1], argv[2])
        return
    out = Path(argv[0] if argv else ".")
    out.mkdir(parents=True, exist_ok=True)
    wpath = Path(os.environ.get("COMPETITORS_FILE") or out / "competitors.json")
    watch = json.loads(wpath.read_text(encoding="utf-8")) if wpath.is_file() else {}
    r = review(watch=watch)
    watch = watchlist_update(watch, r["market"], r["date"])
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps(watch, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"watchlist: {len(watch)} channels; API units ≈ {r['units']['total']}")
    (out / "review.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "review.md").write_text(markdown(r), encoding="utf-8")
    print(markdown(r))


if __name__ == "__main__":
    main()
