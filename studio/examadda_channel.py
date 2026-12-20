"""Owner (20 Dec): Exam Adda videos go to @examaddahindi only. Stops the upload when the token belongs to another
channel (the owner's other channels share the Google project)."""
import json, os, re, sys, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import youtube_upload

WANT = os.environ.get("EXAMADDA_HANDLE", "@examaddahindi").lower()


def pick_secret():
    """The first saved secret Google accepts for this client; for each, only its shape is printed (length, the
    GOCSPX- start, stray spaces, last 4 letters that the Cloud console shows anyway), never the secret."""
    names = ("YOUTUBE_CLIENT_SECRET", "SECRET_2")
    for n in names:
        v = os.environ.get(n) or ""
        if not v:
            print(f"{n}: empty")
            continue
        print(f"{n}: {len(v)} letters, GOCSPX-={v.strip().startswith('GOCSPX-')}, spaces={v != v.strip()}, "
              f"ends ****{v.strip()[-4:]}")
        os.environ["YOUTUBE_CLIENT_SECRET"] = v.strip()
        os.environ["YOUTUBE_REFRESH_TOKEN"] = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
        try:
            return youtube_upload.access_token()
        except urllib.error.HTTPError as e:
            body = json.loads(e.read() or b"{}")
            print(f"  Google: HTTP {e.code} {body.get('error')}: {body.get('error_description')}")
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
    print(f"channel: {sn.get('title')} ({handle})")
    if handle != WANT:
        raise SystemExit(f"यह token {handle or sn.get('title')} का है, {WANT} का नहीं: अपलोड रोक दिया गया")
    return token, items[0]["id"]


# When each kind of video goes public (IST): news first thing in the morning, the Top 30 at lunch, the curious
# Short in the evening break, the full class at the evening study hour; a second news Short repeats a question, so
# it is left out. Owner (20 Dec): "jaisi videos chale wo bnao, views or subscription badhao".
SLOTS = (("short-ca.mp4", "08:00"), ("long-marathon.mp4", "11:00"), ("long-ca-month.mp4", "11:00"),
         ("short-top30.mp4", "13:00"), ("short-", "17:30"), ("long-day.mp4", "19:30"))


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
    lines = [f"## Exam Adda रिपोर्ट ({dt.date.today()})", "",
             f"- सब्सक्राइबर: **{subs}** (मोनेटाइज़ के लिए 1,000; बाक़ी {max(0, 1000 - subs)})",
             f"- कुल व्यूज़: **{views}**", f"- वीडियो: {n}", ""]
    up = api(token, f"channels?part=contentDetails&id={channel_id}")["items"][0]["contentDetails"]
    pl = up["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           api(token, f"playlistItems?part=contentDetails&maxResults=20&playlistId={pl}").get("items", [])]
    if ids:
        lines.append("| वीडियो | व्यूज़ | लाइक | कमेंट |")
        lines.append("|---|---|---|---|")
        for v in api(token, "videos?part=snippet,statistics&id=" + ",".join(ids)).get("items", []):
            s_ = v["statistics"]
            lines.append(f"| [{v['snippet']['title'][:60]}](https://youtu.be/{v['id']}) | {s_.get('viewCount', 0)} | "
                         f"{s_.get('likeCount', 0)} | {s_.get('commentCount', 0)} |")
    if csv_path:
        new = not os.path.exists(csv_path)
        with open(csv_path, "a") as f:
            if new:
                f.write("date,subscribers,views,videos\n")
            f.write(f"{dt.date.today()},{subs},{views},{n}\n")
    return "\n".join(lines)


def main(argv):
    token, channel_id = channel_token()
    if argv[:1] == ["plan"]:
        for f, at in plan(argv[1], argv[2]):
            print(f, at)
    elif argv[:1] == ["report"]:
        print(report(token, channel_id, argv[1] if len(argv) > 1 else None))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
