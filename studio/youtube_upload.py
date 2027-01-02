#!/usr/bin/env python3
"""Upload a checked Rashifal video to YouTube with resumable upload."""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    import review_lock
    import yt_title
except ModuleNotFoundError:        # imported as studio.youtube_upload (tests/test_youtube_thumbnail.py)
    from studio import review_lock
    from studio import yt_title

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
THUMB_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
API_URL = "https://www.googleapis.com/youtube/v3"
CHUNK_SIZE = 8 * 1024 * 1024


def request(url, data=None, headers=None, method=None, timeout=90):
    req = Request(url, data=data, headers=headers or {}, method=method)
    return urlopen(req, timeout=timeout)


def access_token():
    fields = {
        "client_id": os.environ["YOUTUBE_CLIENT_ID"],
        "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }
    with request(TOKEN_URL, urlencode(fields).encode(),
                 {"Content-Type": "application/x-www-form-urlencoded"}) as r:
        payload = json.loads(r.read())
    if not payload.get("access_token"):
        raise RuntimeError("Google OAuth ने access token नहीं दिया")
    return payload["access_token"]


# series names that independent.py writes above the title (festival_video.py blocks start with the title itself)
BRAND_LINES = {"नया रूप", "सनातन रहस्य", "भक्ति और भाग्य"}
INTERNAL = ("अपलोड करते समय:", "अपलोड का सुझाव:", "अपलोड के बाद:", "विवरण:")
DEFAULT_COMMENT = "🙏 आपको यह वीडियो कैसा लगा? कमेंट में ज़रूर लिखिए।"


def _block(lines, video_name):
    """The youtube.txt part for this video file: '===== <file> (<thumb>) =====' blocks, else the whole text."""
    marks = [(i, re.match(r"===== (\S+\.mp4) \(([^)]*)\) =====", line)) for i, line in enumerate(lines)]
    marks = [(i, m) for i, m in marks if m]
    if not marks:
        return lines, None
    pick = next(((i, m) for i, m in marks if m.group(1) == video_name), marks[0])
    end = next((i for i, _ in marks if i > pick[0]), len(lines))
    return lines[pick[0] + 1:end], pick[1].group(2)


def _shorts_title(title):
    title = re.sub(r"\s*#shorts\b", "", title, flags=re.I).strip()
    return (title[:91] + " #Shorts").strip()


def parse_metadata(text, video_name="long.mp4"):
    """youtube.txt → title, description, tags, comment and thumbnail for one video file. Internal notes
    (Short title, pinned comment, upload tips) never reach the public description."""
    short = not video_name.startswith("long")
    lines = text.splitlines()
    # Music Studio writes the complete title as its first line, followed by
    # a blank line and the original lyrics/AI disclosure.
    if lines and " | नया " in lines[0]:
        title = _shorts_title(lines[0].strip()) if short else lines[0].strip()
        description = re.sub(r"\n{3,}", "\n\n", "\n".join(lines[2:]).strip())
        return dict(title=title[:100], description=description[:5000], tags=[], comment=DEFAULT_COMMENT, thumbnail=None)
    lines, thumb = _block(lines, video_name)
    nonempty = [i for i, line in enumerate(lines) if line.strip()]
    if len(nonempty) < 2:
        raise ValueError("youtube.txt में शीर्षक/विवरण नहीं मिला")
    first = lines[nonempty[0]].strip()
    if first.startswith("शीर्षक:"):                       # Sach Samjho (khoj.py): labelled lines
        title, start = first.split(":", 1)[1].strip(), nonempty[0] + 1
    elif first in BRAND_LINES:                              # independent.py: series name, then the title
        title, start = lines[nonempty[1]].strip(), nonempty[1] + 1
    else:                                                   # festival_video.py: the title first
        title, start = first, nonempty[0] + 1
    short_title, comment, tags, keep = "", "", [], []
    for line in lines[start:]:
        if line.startswith(("टैग:", "Tags:")):
            tags = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
        elif line.startswith("Short का शीर्षक:"):
            short_title = line.split(":", 1)[1].strip()
        elif line.startswith("पिन करने वाला कमेंट:"):
            comment = line.split(":", 1)[1].strip()
        elif not line.startswith(INTERNAL):
            keep.append(line)
    if short:
        title = _shorts_title(short_title or title)
    if not title:
        raise ValueError("youtube.txt में शीर्षक नहीं मिला")
    comment = comment or DEFAULT_COMMENT
    description = re.sub(r"\n{3,}", "\n\n", "\n".join(keep).strip())
    if comment not in description:
        description = comment + "\n\n" + description
    return dict(title=title[:100], description=description[:5000], tags=tags[:30], comment=comment, thumbnail=thumb)


def unique_title(token, title):
    """Never re-use a title already on the channel (two videos with one title split their views)."""
    try:
        ch = json.loads(request(API_URL + "/channels?" + urlencode({"part": "contentDetails", "mine": "true"}),
                                headers={"Authorization": "Bearer " + token}).read())
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        items = json.loads(request(API_URL + "/playlistItems?" + urlencode(
            {"part": "snippet", "playlistId": uploads, "maxResults": 50}),
            headers={"Authorization": "Bearer " + token}).read()).get("items", [])
    except Exception as exc:
        print("पुराने शीर्षक नहीं मिले, जाँच छोड़ी:", type(exc).__name__)
        return title
    seen = {i["snippet"]["title"].strip() for i in items}
    n = 2
    base, candidate = title, title
    while candidate in seen:
        tail = f" (भाग {n})"
        candidate = base[:100 - len(tail)] + tail
        n += 1
    return candidate


def post_comment(token, channel_id, video_id, text):
    body = json.dumps({"snippet": {"channelId": channel_id, "videoId": video_id,
                                   "topLevelComment": {"snippet": {"textOriginal": text}}}}, ensure_ascii=False).encode()
    with request(API_URL + "/commentThreads?part=snippet", body, {
        "Authorization": "Bearer " + token, "Content-Type": "application/json; charset=UTF-8"}, method="POST") as r:
        r.read()


def youtube_thumbnail(path, out):
    """Prepare a YouTube-safe 16:9 JPEG while preserving the original portrait artwork."""
    from PIL import Image, ImageFilter

    with Image.open(path) as source:
        image = source.convert("RGB")
    if image.width == 1280 and image.height == 720:
        return path
    width, height = image.size
    if width <= 0 or height <= 0:
        raise ValueError("थंबनेल का आकार सही नहीं है")
    canvas_w, canvas_h = 1280, 720
    scale = max(canvas_w / width, canvas_h / height)
    bg = image.resize((round(width * scale), round(height * scale)), Image.Resampling.LANCZOS)
    left = (bg.width - canvas_w) // 2
    top = (bg.height - canvas_h) // 2
    bg = bg.crop((left, top, left + canvas_w, top + canvas_h)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.eval(bg, lambda value: int(value * 0.58))
    fg_scale = min(canvas_h / height, canvas_w / width)
    fg = image.resize((round(width * fg_scale), round(height * fg_scale)), Image.Resampling.LANCZOS)
    bg.paste(fg, ((canvas_w - fg.width) // 2, (canvas_h - fg.height) // 2))
    target = out / "thumbnail-youtube.jpg"
    bg.save(target, "JPEG", quality=88, optimize=True, progressive=True)
    if target.stat().st_size > 2_000_000:
        bg.save(target, "JPEG", quality=80, optimize=True)
    return target


def set_thumbnail(token, video_id, path):
    if not path.is_file():
        print("Thumbnail upload छोड़ा: फ़ाइल नहीं मिली")
        return False
    body = path.read_bytes()
    url = f"{THUMB_URL}?videoId={video_id}&uploadType=media"
    try:
        with request(url, body, {
            "Authorization": "Bearer " + token,
            "Content-Type": "image/jpeg",
            "Content-Length": str(len(body)),
        }, method="POST") as r:
            r.read()
    except HTTPError as exc:
        # Keep Google's actionable error reason in the Actions log; never log OAuth data.
        detail = exc.read().decode("utf-8", "replace")[:1000]
        raise RuntimeError(f"YouTube thumbnail API ने HTTP {exc.code} लौटाया: {detail}") from exc
    return True


def initial_privacy(privacy):
    if privacy not in {"private", "unlisted", "public"}:
        raise ValueError("privacy केवल private, unlisted या public हो सकती है")
    return "private" if privacy == "public" else privacy


def publish_public(token, video_id, privacy="public"):
    # videos.update replaces the whole status part: a field left out is cleared, so the AI disclosure and the
    # not-for-kids flag are sent again with the new privacy (owner's rule: every upload stays marked as AI).
    body = json.dumps({"id": video_id, "status": {"privacyStatus": privacy, "containsSyntheticMedia": True,
                                                  "selfDeclaredMadeForKids": False}}).encode()
    url = API_URL + "/videos?" + urlencode({"part": "status"})
    with request(url, body, {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json; charset=UTF-8",
    }, method="PUT") as response:
        result = json.loads(response.read())
    confirmed = (result.get("status") or {}).get("privacyStatus")
    if confirmed != privacy:
        raise RuntimeError(f"YouTube ने {privacy} स्थिति की पुष्टि नहीं की")
    return result


def publish_at():
    """YOUTUBE_PUBLISH_AT (RFC 3339, in the future): YouTube itself makes the private upload public then
    (Exam Adda, 20 Dec: each video at the hour its viewers study). Empty or past: public right away."""
    when = os.environ.get("YOUTUBE_PUBLISH_AT", "").strip()
    if not when:
        return ""
    from datetime import datetime, timezone, timedelta
    try:
        t = datetime.fromisoformat(when.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return when if t > datetime.now(timezone.utc) + timedelta(minutes=15) else ""


def upload_video(token, video, title, description, tags, privacy):
    staged_privacy = initial_privacy(privacy)
    metadata = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": os.environ.get("YOUTUBE_CATEGORY") or "22",
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": staged_privacy,
            **({"publishAt": publish_at()} if privacy == "public" and publish_at() else {}),
            # owner's rule: every upload is marked "Altered or synthetic content = Yes" (AI voice and pictures)
            "containsSyntheticMedia": True,
            "selfDeclaredMadeForKids": False,
        },
    }
    encoded = json.dumps(metadata, ensure_ascii=False).encode("utf-8")
    start_url = UPLOAD_URL + "?" + urlencode({"uploadType": "resumable", "part": "snippet,status"})
    with request(start_url, encoded, {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": str(video.stat().st_size),
    }, method="POST") as response:
        session_url = response.headers.get("Location")
    if not session_url:
        raise RuntimeError("YouTube ने resumable upload URL नहीं दिया")

    size = video.stat().st_size
    offset = 0
    no_progress = 0
    with video.open("rb") as stream:
        while offset < size:
            stream.seek(offset)
            chunk = stream.read(min(CHUNK_SIZE, size - offset))
            end = offset + len(chunk) - 1
            headers = {
                "Authorization": "Bearer " + token,
                "Content-Type": "video/mp4",
                "Content-Length": str(len(chunk)),
                "Content-Range": f"bytes {offset}-{end}/{size}",
            }
            try:
                with request(session_url, chunk, headers, method="PUT", timeout=300) as response:
                    payload = json.loads(response.read())
                    return payload
            except HTTPError as exc:
                if exc.code == 308:
                    received = exc.headers.get("Range", "")
                    match = re.search(r"bytes=0-(\d+)", received)
                    new_offset = int(match.group(1)) + 1 if match else end + 1
                    no_progress = no_progress + 1 if new_offset <= offset else 0
                    if no_progress > 8:
                        raise RuntimeError("YouTube upload में लगातार प्रगति नहीं हुई")
                    offset = new_offset
                    continue
                if exc.code in (500, 502, 503, 504, 429):
                    time.sleep(2)
                    # Query resumable session status before resending.
                    try:
                        with request(session_url, b"", {
                            "Authorization": "Bearer " + token,
                            "Content-Length": "0",
                            "Content-Range": f"bytes */{size}",
                        }, method="PUT", timeout=90) as response:
                            payload = json.loads(response.read())
                            return payload
                    except HTTPError as probe:
                        if probe.code == 308:
                            received = probe.headers.get("Range", "")
                            match = re.search(r"bytes=0-(\d+)", received)
                            new_offset = int(match.group(1)) + 1 if match else 0
                            no_progress = no_progress + 1 if new_offset <= offset else 0
                            if no_progress > 8:
                                raise RuntimeError("YouTube resumable session आगे नहीं बढ़ा")
                            offset = new_offset
                            continue
                raise
            except URLError:
                time.sleep(2)
                # Ask the resumable session how much YouTube has received.
                try:
                    with request(session_url, b"", {
                        "Authorization": "Bearer " + token,
                        "Content-Length": "0",
                        "Content-Range": f"bytes */{size}",
                    }, method="PUT", timeout=90) as response:
                        return json.loads(response.read())
                except HTTPError as probe:
                    if probe.code == 308:
                        received = probe.headers.get("Range", "")
                        match = re.search(r"bytes=0-(\d+)", received)
                        new_offset = int(match.group(1)) + 1 if match else 0
                        no_progress = no_progress + 1 if new_offset <= offset else 0
                        if no_progress > 8:
                            raise RuntimeError("YouTube resumable session आगे नहीं बढ़ा")
                        offset = new_offset
                        continue
                    raise
    raise RuntimeError("YouTube upload अधूरा रहा")


# Owner (20 Dec): "upload karo daily". Both channels upload through one Google project: 10,000 units a day
# (reset at midnight Pacific), about 1,600 for an upload plus ~100 for the thumbnail and comment. At most
# DAILY_CAP uploads a Pacific day, counted with one git tag per upload; the tag is made BEFORE uploading and
# counted after, so two jobs running at once can never both take the last slot.
DAILY_CAP = 5
GITHUB_API = "https://api.github.com"


def _gh(path, data=None, method=None):
    headers = {"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"}
    body = json.dumps(data).encode() if data is not None else None
    if body:
        headers["Content-Type"] = "application/json"
    with request(f"{GITHUB_API}/repos/{os.environ['GITHUB_REPOSITORY']}/{path}", body, headers, method) as r:
        raw = r.read()
    return json.loads(raw) if raw else None


def pacific_day(now=None):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return (now or datetime.now(ZoneInfo("UTC"))).astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()


def reserve_slot(video_name, cap=None, gh=None, day=None):
    """Takes one of today's upload slots. Returns the tag name, or None when today's slots are used up.
    Needs GH_TOKEN, GITHUB_REPOSITORY and GITHUB_SHA (set in every workflow job)."""
    gh = gh or _gh
    cap = int(os.environ.get("YOUTUBE_DAILY_CAP", DAILY_CAP)) if cap is None else cap
    pool = re.sub(r"[^a-z0-9-]", "", os.environ.get("YOUTUBE_QUOTA_POOL", "").lower())  # a channel in its own Google project
    prefix = f"yt-quota/{pool + '/' if pool else ''}{day or pacific_day()}/"
    name = prefix + re.sub(r"[^A-Za-z0-9._-]", "-", f"{os.environ.get('GITHUB_RUN_ID', 'local')}-"
                                                     f"{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}-{os.environ.get('GITHUB_JOB', 'job')}-"
                                                     f"{video_name}-{int(time.time() * 1000) % 100000}")
    gh("git/refs", {"ref": "refs/tags/" + name, "sha": os.environ["GITHUB_SHA"]})
    taken = gh(f"git/matching-refs/tags/{prefix}") or []
    if len(taken) > cap:
        gh(f"git/refs/tags/{name}", method="DELETE")
        return None
    return name


def thumbnail_only(video_id, path):
    """Set the thumbnail of a video uploaded earlier (e.g. after the channel's phone verification)."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id or ""):
        raise ValueError("video id 11 अक्षर का होना चाहिए")
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"थंबनेल नहीं मिली: {path}")
    return set_thumbnail(access_token(), video_id, youtube_thumbnail(path, path.parent))


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) == 3 and argv[0] == "--thumbnail":
        ok = thumbnail_only(argv[1], argv[2])
        print("थंबनेल लग गई" if ok else "थंबनेल नहीं लगी")
        return 0 if ok else 1
    if len(argv) == 3 and argv[0] == "--privacy":
        # Owner (21 Dec): a video goes public only after it was watched whole, compared and reviewed.
        video_id, privacy = argv[1], argv[2]
        if not re.fullmatch(r"[A-Za-z0-9_-]{6,20}", video_id) or privacy not in {"private", "public"}:
            raise ValueError("उपयोग: --privacy VIDEO_ID private|public")
        if privacy == "public":
            review_lock.require(os.environ.get("REVIEW_VIDEO") or "none.mp4", video_id)     # 23 Dec: a written pass, always
        publish_public(access_token(), video_id, privacy)
        print(f"{video_id}: {privacy}")
        return 0
    if len(argv) != 1:
        raise SystemExit("उपयोग: youtube_upload.py OUTPUT_DIR")
    out = Path(argv[0])
    video = Path(os.environ.get("YOUTUBE_VIDEO_FILE", "short.mp4"))
    if not video.is_absolute():
        video = out / video
    if os.environ.get("YOUTUBE_PRIVACY_STATUS", "private").strip().lower() != "private":
        review_lock.require(video)         # owner (23 Dec): nothing public (or unlisted) before its whole review
    metadata_file = out / "youtube.txt"
    if not video.is_file() or video.stat().st_size == 0:
        raise FileNotFoundError(f"जाँच किया हुआ वीडियो नहीं मिला: {video}")
    if not metadata_file.is_file():
        raise FileNotFoundError(f"YouTube metadata नहीं मिली: {metadata_file}")
    qc_file = out / "final-check.json"
    if not qc_file.is_file():
        raise FileNotFoundError("final-check.json नहीं मिली; वीडियो अपलोड नहीं होगी")
    qc = json.loads(qc_file.read_text(encoding="utf-8"))
    if qc.get("ok") is not True:
        raise RuntimeError("अंतिम वीडियो QC पास नहीं हुई; अपलोड रोक दिया गया")
    meta = parse_metadata(metadata_file.read_text(encoding="utf-8"), video.name)
    if not meta["title"] or not meta["description"]:
        raise ValueError("शीर्षक या विवरण खाली है; अपलोड रोक दिया गया")
    # the block's own thumbnail (thumbnail-lucky.jpg for lucky.mp4), else the main one
    named = out / meta["thumbnail"] if meta["thumbnail"] else None
    main_thumbnail = out / "thumbnail.jpg"
    thumbnails = [p for p in (named, main_thumbnail) if p and p.is_file()] or sorted(
        p for p in out.glob("thumbnail*.jpg") if p.name != "thumbnail-youtube.jpg")
    upload_thumbnail = youtube_thumbnail(thumbnails[0], out) if thumbnails else None
    privacy = os.environ.get("YOUTUBE_PRIVACY_STATUS", "private").strip().lower()
    staged_privacy = initial_privacy(privacy)
    if os.environ.get("YOUTUBE_DAILY_CAP") is not None or os.environ.get("GITHUB_ACTIONS") == "true":
        slot = reserve_slot(video.name)
        if not slot:
            print(f"::notice::आज के YouTube अपलोड पूरे ({os.environ.get('YOUTUBE_DAILY_CAP', DAILY_CAP)}); "
                  f"{video.name} आज अपलोड नहीं होगी (वीडियो release में रखी है)")
            return
        print("अपलोड स्लॉट:", slot)
    token = access_token()
    # last guard (19 Dec review): hook first, never date/panchang/hashtag-only, at most yt_title.MAX_LEN
    body = meta["description"].replace(meta["comment"] or "\0", "", 1).strip()
    title = yt_title.fix(meta["title"], body)
    if title != meta["title"]:
        print(f"::warning::शीर्षक सुधारा: {meta['title']!r} → {title!r} ({', '.join(yt_title.problems(meta['title']))})")
    title = unique_title(token, title)
    result = upload_video(token, video, title, meta["description"], meta["tags"], privacy)
    video_id = result.get("id")
    if not video_id:
        raise RuntimeError("YouTube response में video ID नहीं मिली")
    record = {
        "video_id": video_id,
        "title": title,
        "privacy_status": staged_privacy,
        "requested_privacy_status": privacy,
        "thumbnail_uploaded": False,
        "thumbnail_error": None,
        "comment_posted": False,
        "url": f"https://youtu.be/{video_id}",
    }
    result_file = out / "youtube-upload-result.json"
    result_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    # A missing custom thumbnail (e.g. channel not phone-verified) must not leave a checked video Private:
    # Shorts are shown with a frame of the video anyway.
    try:
        record["thumbnail_uploaded"] = bool(upload_thumbnail) and set_thumbnail(token, video_id, upload_thumbnail)
    except Exception as exc:
        record["thumbnail_error"] = f"{type(exc).__name__}: {exc}"[:500]
        print("::warning::थंबनेल सेट नहीं हुई (channel को youtube.com/verify पर फ़ोन से verify करें):", record["thumbnail_error"])
    if privacy == "public" and publish_at():
        record["publish_at"] = publish_at()      # YouTube makes it public at that time
    elif privacy == "public":
        publish_public(token, video_id)
        record["privacy_status"] = "public"
        record["published_public"] = True
    try:
        post_comment(token, (result.get("snippet") or {}).get("channelId", ""), video_id, meta["comment"])
        record["comment_posted"] = True
    except Exception as exc:
        print("::warning::कमेंट नहीं डला:", type(exc).__name__)
    result_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
