"""Owner (20 Dec): Exam Adda videos go to @examaddahindi only (renamed "खुला पिटारा", @khulapitarahindi, on 24 Dec; the id stays). Stops the upload when the token belongs to another
channel (the owner's other channels share the Google project)."""
import json, os, re, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import youtube_upload

WANT = os.environ.get("EXAMADDA_CHANNEL_ID", "UC4j5WbHnOIwqDapfiiZAqmg")


def pick_secret():
    """The first saved secret Google accepts for this client; for each, only its shape is printed (length, the
    GOCSPX- start, stray spaces, last 4 letters that the Cloud console shows anyway), never the secret."""
    names = ("YOUTUBE_CLIENT_SECRET", "SECRET_2")
    for n in names:
        v = os.environ.get(n) or ""
        if not v:
            print(f"{n}: empty", file=sys.stderr)
            continue
        print(f"{n}: {len(v)} letters, GOCSPX-={v.strip().startswith('GOCSPX-')}, spaces={v != v.strip()}, "
              f"ends ****{v.strip()[-4:]}", file=sys.stderr)
        os.environ["YOUTUBE_CLIENT_SECRET"] = v.strip()
        os.environ["YOUTUBE_REFRESH_TOKEN"] = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
        try:
            return youtube_upload.access_token()
        except urllib.error.HTTPError as e:
            body = json.loads(e.read() or b"{}")
            print(f"  Google: HTTP {e.code} {body.get('error')}: {body.get('error_description')}", file=sys.stderr)
    raise SystemExit("कोई भी secret Google ने नहीं माना")


def channel_token():
    token = pick_secret()
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                                 headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            items = json.loads(r.read()).get("items") or []
    except urllib.error.HTTPError as e:
        err = (json.loads(e.read() or b"{}").get("error") or {})
        raise SystemExit(f"YouTube API: HTTP {e.code} {err.get('message', '')[:400]}")
    if not items:
        raise SystemExit("इस token से कोई YouTube channel नहीं मिला")
    sn = items[0]["snippet"]
    handle = (sn.get("customUrl") or "").lower()
    print(f"channel: {sn.get('title')} ({handle})", file=sys.stderr)
    if items[0]["id"] != WANT:
        raise SystemExit(f"यह token {handle or sn.get('title')} का है, {WANT} का नहीं: अपलोड रोक दिया गया")
    return token, items[0]["id"]


# When each kind of video goes public (IST): news first thing in the morning, the Top 30 at lunch, the curious
# Short in the evening break, the day's one-topic class (long-<subject>.mp4) at the evening study hour; a second news Short repeats a question, so
# it is left out. Owner (20 Dec): "jaisi videos chale wo bnao, views or subscription badhao".
SLOTS = (("short-ca.mp4", "07:00"), ("long-marathon.mp4", "11:00"), ("long-ca-month.mp4", "11:00"),
         ("long-", "21:00"), ("short-top30.mp4", "13:00"), ("short-", "18:00"))
# In upload order: YouTube takes about 5 uploads a day for this channel, so the news and the topic classes go first.
# Owner (20 Dec): "din m 2 ya 3 topics pr videos": the day's classes at 21:00, 16:00 and 12:00. The hours are when
# the month's most-watched Hindi exam videos went up (API check, 20 Dec): Shorts 7, 18-19 and 13; long ones 21 and 16.
CLASS_TIMES = ("21:00", "16:00", "12:00", "10:00", "20:00")


def plan(day, out):
    """[(file, publishAt in UTC)] for the day's checked videos."""
    from datetime import datetime, timedelta, timezone
    files = sorted(f for f in os.listdir(out) if f.endswith(".mp4"))
    picked, used = [], set()
    for prefix, at in SLOTS:
        for f in files:
            if f in used or not f.startswith(prefix) or re.match(r"short-ca-\d", f):
                continue
            ist = datetime.fromisoformat(f"{day}T{at}:00+05:30")
            if prefix == "long-":                    # each topic class at its own hour
                n = sum(1 for g, _ in picked if g.startswith("long-") and g not in ("long-marathon.mp4", "long-ca-month.mp4"))
                ist = datetime.fromisoformat(f"{day}T{CLASS_TIMES[min(n, len(CLASS_TIMES) - 1)]}:00+05:30")
            picked.append((f, ist.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
            used.add(f)
            if prefix == "short-":
                at = (ist + timedelta(hours=1)).strftime("%H:%M")   # a second curious Short an hour later
    return picked


def api(token, path):
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/" + path,
                                 headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def report(token, channel_id, csv_path=None):
    """The channel's numbers today and each recent video's views, for the owner (monetisation: 1,000
    subscribers and 4,000 watch hours in a year, or 10 million Shorts views in 90 days)."""
    import datetime as dt
    st = api(token, f"channels?part=statistics&id={channel_id}")["items"][0]["statistics"]
    subs, views, n = int(st.get("subscriberCount", 0)), int(st.get("viewCount", 0)), int(st.get("videoCount", 0))
    prev = None                       # the last earlier day's row, for the day's growth
    if csv_path and os.path.exists(csv_path):
        rows = [r.split(",") for r in open(csv_path).read().split()[1:] if r.count(",") == 3]
        rows = [r for r in rows if r[0] != str(dt.date.today())]
        prev = rows[-1] if rows else None
    lines = [f"## Exam Adda रिपोर्ट ({dt.date.today()})", "",
             f"- सब्सक्राइबर: **{subs}** (मोनेटाइज़ के लिए 1,000; बाक़ी {max(0, 1000 - subs)})",
             f"- कुल व्यूज़: **{views}**", f"- वीडियो: {n}", ""]
    if prev:
        lines.insert(2, f"- पिछली रिपोर्ट ({prev[0]}) से: सब्सक्राइबर **{subs - int(prev[1]):+d}**, "
                        f"व्यूज़ **{views - int(prev[2]):+d}**, नई वीडियो {n - int(prev[3]):+d}")
    up = api(token, f"channels?part=contentDetails&id={channel_id}")["items"][0]["contentDetails"]
    pl = up["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           api(token, f"playlistItems?part=contentDetails&maxResults=20&playlistId={pl}").get("items", [])]
    if ids:
        lines.append("| वीडियो | व्यूज़ | लाइक | कमेंट |")
        lines.append("|---|---|---|---|")
        for v in api(token, "videos?part=snippet,statistics&id=" + ",".join(ids)).get("items", []):
            s_ = v["statistics"]
            lines.append(f"| [{v['snippet']['title'][:60].replace('|', '·')}](https://youtu.be/{v['id']}) | {s_.get('viewCount', 0)} | "
                         f"{s_.get('likeCount', 0)} | {s_.get('commentCount', 0)} |")
    if csv_path:                      # one row a day: a second run the same day replaces it
        old = open(csv_path).read().split() if os.path.exists(csv_path) else ["date,subscribers,views,videos"]
        keep = [r for r in old if not r.startswith(f"{dt.date.today()},")]
        with open(csv_path, "w") as f:
            f.write("\n".join(keep + [f"{dt.date.today()},{subs},{views},{n}"]) + "\n")
    return "\n".join(lines)


# Owner (20 Dec): "channel manage karo". Playlists keep a viewer on the channel (one video plays the next).
PLAYLISTS = (("short-ca", "करंट अफेयर्स 2026 🔥 | Current Affairs in Hindi"),
             ("long-ca-month", "करंट अफेयर्स 2026 🔥 | Current Affairs in Hindi"),
             ("short-top30", "Top 30 सवाल | GK Questions in Hindi"),
             ("short-math", "Maths Tricks 🔥 | गणित की आसान ट्रिक"),
             ("short-reasoning", "Reasoning Tricks | रीज़निंग की आसान ट्रिक"),
             ("short-gk", "GK Quiz | सामान्य ज्ञान के ज़रूरी सवाल"),
             ("short-science", "Science GK | विज्ञान के ज़रूरी सवाल"),
             ("short-computer", "Computer GK | कंप्यूटर के ज़रूरी सवाल"),
             ("long-marathon", "हर रविवार: मैराथन रिवीजन | SSC, Railway, Police"),
             ("long-day", "रोज़ की पूरी तैयारी | SSC, Railway, Police Daily Class"),
             # owner (20 Dec): "ek ek alag topic bnao": a topic class goes with its subject's Shorts
             ("long-math", "Maths Tricks 🔥 | गणित की आसान ट्रिक"),
             ("long-reasoning", "Reasoning Tricks | रीज़निंग की आसान ट्रिक"),
             ("long-gk", "GK Quiz | सामान्य ज्ञान के ज़रूरी सवाल"),
             ("long-science", "Science GK | विज्ञान के ज़रूरी सवाल"),
             ("long-computer", "Computer GK | कंप्यूटर के ज़रूरी सवाल"))
PLAYLIST_NOTE = ("Exam Adda: SSC, Railway, Police और राज्य परीक्षाओं की रोज़ की तैयारी, हिंदी में। "
                 "मुफ़्त मॉक टेस्ट: https://smartfile-tools.pages.dev/hi/tools/mock-test/")


def send(token, path, body, method="POST"):
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/" + path, data=json.dumps(body).encode(),
                                 method=method, headers={"Authorization": "Bearer " + token,
                                                         "Content-Type": "application/json; charset=UTF-8"})
    for attempt in (1, 2):                        # a playlist made a second ago can still be refused once
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            why = e.read()[:500].decode(errors="replace")
            if attempt == 2 or e.code not in (403, 404, 409, 500, 503):
                sys.exit(f"YouTube refused {path.split('?')[0]}: HTTP {e.code} {why}")
            print(f"YouTube said HTTP {e.code}; trying again: {why[:200]}")
            import time; time.sleep(8)


def playlist_for(video_file):
    return next((t for prefix, t in PLAYLISTS if video_file.startswith(prefix)), None)


def add_to_playlist(token, video_file, video_id):
    """The video goes into its subject's playlist (made the first time, public)."""
    title = playlist_for(video_file)
    if not title:
        return None
    have = {p["snippet"]["title"]: p["id"] for p in
            api(token, "playlists?part=snippet&mine=true&maxResults=50").get("items", [])}
    pid = have.get(title) or send(token, "playlists?part=snippet,status", {
        "snippet": {"title": title, "description": PLAYLIST_NOTE, "defaultLanguage": "hi"},
        "status": {"privacyStatus": "public"}})["id"]
    send(token, "playlistItems?part=snippet",
         {"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
    print(f"{video_file} → {title}")
    return pid


def channel_text():
    """Description and keywords from studio/channel/channel-details.md (the owner's channel page text)."""
    md = open(os.path.join(os.path.dirname(__file__), "channel", "channel-details.md"), encoding="utf-8").read()
    desc = md.split("## विवरण", 1)[1].split("\n", 1)[1].split("\n## ", 1)[0].strip()
    words = md.split("## चैनल कीवर्ड", 1)[1].split("\n", 1)[1].split("\n## ", 1)[0].strip()
    keys = " ".join(f'"{w.strip()}"' if " " in w.strip() else w.strip() for w in words.split(",") if w.strip())
    return desc, keys


def setup(token, channel_id):
    """The channel's description, keywords, language and country, and its banner."""
    desc, keys = channel_text()
    cur = api(token, f"channels?part=brandingSettings&id={channel_id}")["items"][0]
    b = cur.get("brandingSettings") or {}
    ch = b.setdefault("channel", {})
    ch.update(description=desc[:1000], keywords=keys[:500], defaultLanguage="hi", country="IN")
    send(token, "channels?part=brandingSettings", {"id": channel_id, "brandingSettings": b}, method="PUT")
    print("description and keywords set")
    banner = os.path.join(os.path.dirname(__file__), "channel", "exam-adda-banner.jpg")
    try:
        req = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/channelBanners/insert",
                                     data=open(banner, "rb").read(), method="POST",
                                     headers={"Authorization": "Bearer " + token, "Content-Type": "image/jpeg"})
        with urllib.request.urlopen(req, timeout=120) as r:
            url = json.loads(r.read())["url"]
        b.setdefault("image", {})["bannerExternalUrl"] = url
        send(token, "channels?part=brandingSettings", {"id": channel_id, "brandingSettings": b}, method="PUT")
        print("banner set")
    except urllib.error.HTTPError as e:
        print(f"::warning::banner not set: HTTP {e.code} {e.read()[:300]!r}")


def thumbnail_file(out, video_file):
    """The thumbnail the upload would use: the video's own (youtube.txt), else thumbnail.jpg, else any."""
    from pathlib import Path
    out = Path(out)
    txt = out / "youtube.txt"
    named = youtube_upload.parse_metadata(txt.read_text(encoding="utf-8"), video_file)["thumbnail"] if txt.is_file() else None
    found = [p for p in ((out / named) if named else None, out / "thumbnail.jpg") if p and p.is_file()] or sorted(
        p for p in out.glob("thumbnail*.jpg") if p.name != "thumbnail-youtube.jpg")
    return found[0] if found else None


def thumbs(token, out, pairs):
    """Owner (20 Dec) verified the channel: earlier uploads get the thumbnail they could not get then."""
    failed = 0
    for video_file, vid in pairs:
        src = thumbnail_file(out, video_file)
        if not src:
            print(f"::warning::{video_file}: no thumbnail in the release"); failed += 1; continue
        try:
            youtube_upload.set_thumbnail(token, vid, youtube_upload.youtube_thumbnail(src, __import__("pathlib").Path(out)))
            print(f"{video_file} ({vid}): thumbnail {src.name} set")
        except RuntimeError as e:
            print(f"::warning::{video_file}: {e}"); failed += 1
    return failed


# Owner (20 Dec): "tum dekho another channels kaise kar rahe hai" / "Youtube k api se toh connect kr diya tha":
# what the most-watched Hindi exam-prep videos of the last month look like, from public YouTube data (search.list
# is 100 quota units a call, so RESEARCH_QUERIES stays short).
RESEARCH_QUERIES = ("gk quiz hindi", "current affairs today hindi", "maths trick ssc", "reasoning trick ssc",
                    "science gk hindi", "computer gk hindi", "gk questions shorts",
                    # 23 Dec, owner: "hamare jaise channels ko observe karo": faceless quiz channels like ours
                    "current affairs quiz shorts", "maths quiz shorts hindi")
LIKE_US = 200_000          # "a channel like ours": under this many subscribers (no big teacher brand)


def duration_seconds(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def research(token, out_md, days=30, queries=RESEARCH_QUERIES):
    """Top videos per query (most viewed, published in the last `days`, Hindi, India) with views, length, views per
    day, the channel's subscribers, and the title. Writes markdown; returns the rows."""
    import datetime as dt
    from urllib.parse import quote
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows, seen = [], set()
    for q in queries:
        found = api(token, f"search?part=id&type=video&maxResults=15&order=viewCount&regionCode=IN"
                           f"&relevanceLanguage=hi&publishedAfter={after}&q={quote(q)}").get("items", [])
        ids = [i["id"]["videoId"] for i in found if i["id"].get("videoId") and i["id"]["videoId"] not in seen]
        seen.update(ids)
        if not ids:
            continue
        vids = api(token, "videos?part=snippet,statistics,contentDetails&id=" + ",".join(ids)).get("items", [])
        chans = {c["id"]: c for c in api(token, "channels?part=statistics,snippet&id=" +
                                         ",".join({v["snippet"]["channelId"] for v in vids})).get("items", [])}
        for v in vids:
            sn, st = v["snippet"], v.get("statistics", {})
            age = max(1, (dt.datetime.now(dt.timezone.utc) -
                          dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))).days)
            ch = chans.get(sn["channelId"], {})
            chapters = re.findall(r"(?m)^\s*(?:\d+:)?\d{1,2}:\d\d\s*[-–|:)]?\s*(.{3,60})$", sn.get("description", ""))
            rows.append({"query": q, "id": v["id"], "title": sn["title"], "chapters": chapters[:12],
                         "opening": re.sub(r"\s+", " ", sn.get("description", ""))[:160], "tags": (sn.get("tags") or [])[:8], "channel": ch.get("snippet", {}).get("title", ""),
                         "subs": int(ch.get("statistics", {}).get("subscriberCount", 0) or 0),
                         "views": int(st.get("viewCount", 0) or 0), "likes": int(st.get("likeCount", 0) or 0),
                         "comments": int(st.get("commentCount", 0) or 0), "seconds": duration_seconds(v["contentDetails"].get("duration")),
                         "per_day": int(st.get("viewCount", 0) or 0) // age,
                         "hour": (dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00")) +
                                  dt.timedelta(hours=5, minutes=30)).hour})
    md = [f"# Hindi exam-prep: the most-watched videos of the last {days} days", "",
          f"YouTube Data API, {dt.date.today()}. Queries: " + ", ".join(queries), ""]
    for label, part in (("Shorts (≤ 3 min)", [r for r in rows if r["seconds"] <= 180]),
                        ("Long videos", [r for r in rows if r["seconds"] > 180])):
        part = sorted(part, key=lambda r: -r["per_day"])
        md += [f"## {label}: {len(part)} videos", ""]
        if part:
            lens = sorted(r["seconds"] for r in part)
            hours = {}
            for r in part[:30]:
                hours[r["hour"]] = hours.get(r["hour"], 0) + 1
            md += [f"- median length {lens[len(lens) // 2] // 60} min {lens[len(lens) // 2] % 60} s; "
                   f"publish hours (IST) of the top 30: " + ", ".join(f"{h}:00×{n}" for h, n in sorted(hours.items(), key=lambda x: -x[1])[:5]), "",
                   "| views/day | views | length | channel (subs) | title |", "|---|---|---|---|---|"]
            for r in part[:25]:
                md.append(f"| {r['per_day']:,} | {r['views']:,} | {r['seconds'] // 60}:{r['seconds'] % 60:02d} | "
                          f"{r['channel'][:30].replace('|', '·')} ({r['subs']:,}) | "
                          f"[{r['title'][:80].replace('|', '·')}](https://youtu.be/{r['id']}) |")
            md.append("")
    # 23 Dec, owner: "hamare jaise channels ko observe karo ki vah kis prakar ki a rahe hain aur views a rahe hain
    # subscribe kar rahe hain log": small channels whose videos win now, and what views each subscriber brings
    small = sorted((r for r in rows if 0 < r["subs"] < LIKE_US), key=lambda r: -r["per_day"])
    md += [f"## Channels like ours (under {LIKE_US:,} subscribers): {len(small)} videos", "",
           "| views/day | length | likes | comments | channel (subs) | title |", "|---|---|---|---|---|---|"]
    for r in small[:25]:
        md.append(f"| {r['per_day']:,} | {r['seconds'] // 60}:{r['seconds'] % 60:02d} | {r['likes']:,} | "
                  f"{r['comments']:,} | {r['channel'][:30].replace('|', '·')} ({r['subs']:,}) | "
                  f"[{r['title'][:80].replace('|', '·')}](https://youtu.be/{r['id']}) |")
    md.append("")
    with open(os.path.splitext(out_md)[0] + ".json", "w", encoding="utf-8") as f:   # for the daily side-by-side
        json.dump([{k: r[k] for k in ("id", "title", "channel", "subs", "per_day", "seconds", "query")} for r in
                   sorted(rows, key=lambda r: -r["per_day"])], f, ensure_ascii=False, indent=1)
    # how the winners are built: their chapters (the screenplay) and how their descriptions open
    md += ["## How the top videos are built", "",
           "YouTube's API gives no audio or transcript of other channels' videos; chapters and descriptions show the "
           "running order.", ""]
    for r in sorted(rows, key=lambda r: -r["per_day"])[:20]:
        if r["chapters"] or r["opening"]:
            md.append(f"- **{r['title'][:70]}** ({r['seconds'] // 60} min, {r['per_day']:,}/day)")
            if r["chapters"]:
                md.append("  - chapters: " + " → ".join(c.strip() for c in r["chapters"]))
            md.append(f"  - description opens: {r['opening']}")
            if r["tags"]:
                md.append("  - tags: " + ", ".join(r["tags"]))
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    return rows


# Owner (20 Dec): "script or voice kis trha ki hai, screenplay kaisa hai ... audio or transcript k liye koi aur
# rasta dekho". The Data API gives no audio or captions of other channels' videos; Gemini can watch a public YouTube
# video from its link (a Google feature), so it describes how each winner is made. Notes only, never copied.
WATCH = """You are studying a successful Hindi exam-prep YouTube video to learn its format (not to copy it).
Watch it and answer in Hindi (Devanagari) with English terms where natural, as short bullet points:
1. पहले 3 सेकंड (hook): exactly what is seen and heard.
2. आवाज़: human or AI voice? male/female, speed (slow/normal/fast), tone (teacher, excited, calm), background music.
3. स्क्रिप्ट: how the narrator talks (sentence length, "आप"/"दोस्तों", questions to the viewer); quote 2-3 typical
   lines (at most 10 words each).
4. स्क्रीनप्ले: the running order with rough timestamps (intro, teaching, each question, answer reveal, outro).
5. सवाल-जवाब: how long a question stays before its answer, timer or countdown, how the answer is shown.
6. स्क्रीन: text size and colours, pictures or plain background, animation, where text sits.
7. CTA: what it asks the viewer to do (comment, subscribe, part 2) and when.
8. क्यों चलती है: the 3 strongest reasons this video gets views.
Do not reproduce long passages of the video's words."""


def watch(video_ids, out_md, key=None, ask=None):
    """Gemini watches each public video (by its YouTube link) and describes its hook, voice, script, screenplay,
    question timing, screen and call to action. Writes markdown."""
    import writer
    keys = writer._gemini_keys(key or os.environ.get("GEMINI_API_KEY"))

    def gemini_watch(vid):
        last = None
        for k in keys:
            for model in writer.PLAIN_MODELS:
                body = {"contents": [{"role": "user", "parts": [
                    {"fileData": {"fileUri": f"https://www.youtube.com/watch?v={vid}"}}, {"text": WATCH}]}],
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 3000}}
                d = None
                for wait in (0, 20, 60):                # Google's "high demand" (503) passes: wait and try again
                    time.sleep(wait)
                    try:
                        d = writer._post(f"{writer.GEM}/{model}:generateContent?key={k}", body, {}, timeout=300)
                        break
                    except writer.ApiError as e:
                        last = e
                        if e.code not in (500, 503):
                            break
                if d is None:
                    if last is not None and writer._quota_error(last):
                        break
                    continue
                parts = ((d.get("candidates") or [{}])[0].get("content") or {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    return text
        why = re.findall(r'"quotaId":\s*"([^"]+)"|"retryDelay":\s*"([^"]+)"', str(last))
        limits = ", ".join(a or f"retry in {b}" for a, b in why)     # which limit: per minute or per day
        raise RuntimeError(f"Gemini could not watch {vid}: " + (f"limit {limits}" if limits else str(last)[:300]))
    ask = ask or gemini_watch
    head = ("# How the winning Hindi exam videos are made (Gemini watched them)\n\n"
            "Notes on format only, for making our own videos better. Nothing here is copied into our videos.\n\n")
    sections = {}                                # notes already there stay; a video watched again is replaced
    if os.path.exists(out_md):
        for part in open(out_md, encoding="utf-8").read().split("## https://youtu.be/")[1:]:
            sections[part.split("\n", 1)[0].strip()] = part.split("\n", 1)[1].strip()
    for vid in video_ids:
        try:
            sections[vid] = ask(vid).strip()
            print(f"{vid}: watched")
        except Exception as e:  # noqa: BLE001 — one video Gemini cannot open never costs the others
            if not sections.get(vid) or sections[vid].startswith("(not watched"):
                sections[vid] = f"(not watched: {type(e).__name__}: {str(e)[:200]})"
            print(f"::warning::{vid}: {e}")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(head + "".join(f"## https://youtu.be/{v}\n\n{t}\n\n" for v, t in sections.items()))


def main(argv):
    if argv[:1] == ["watch"]:
        return watch(argv[2:], argv[1])
    token, channel_id = channel_token()
    if argv[:1] == ["plan"]:
        for f, at in plan(argv[1], argv[2]):
            print(f, at)
    elif argv[:1] == ["playlist"]:
        add_to_playlist(token, argv[1], argv[2])
    elif argv[:1] == ["research"]:              # research OUT.md
        print(f"{len(research(token, argv[1]))} videos")
    elif argv[:1] == ["thumbs"]:                # thumbs OUT file=videoId ...
        sys.exit(1 if thumbs(token, argv[1], [a.split("=", 1) for a in argv[2:]]) else 0)
    elif argv[:1] == ["setup"]:
        setup(token, channel_id)
        for f, vid in (a.split("=", 1) for a in argv[1:]):     # earlier uploads: file=video_id
            add_to_playlist(token, f, vid)
    elif argv[:1] == ["hide"]:                  # hide videoId ... (failed the review: private, not deleted)
        bad = 0
        for vid in argv[1:]:
            found = api(token, f"videos?part=status&id={vid}").get("items") or []
            if not found:                       # deleted on YouTube already: nothing left to hide
                print(f"{vid}: not on the channel (deleted?)")
                continue
            try:
                youtube_upload.publish_public(token, vid, "private")
                print(f"{vid}: private")
            except urllib.error.HTTPError as e:
                bad += 1
                print(f"{vid}: HTTP {e.code} {e.read()[:400]!r}", file=sys.stderr)
        return 1 if bad else 0
    elif argv[:1] == ["report"]:
        print(report(token, channel_id, argv[1] if len(argv) > 1 else None))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
