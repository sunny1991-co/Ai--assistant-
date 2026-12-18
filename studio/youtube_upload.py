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

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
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


def parse_metadata(text):
    lines = text.splitlines()
    # Music Studio writes the complete title as its first line, followed by
    # a blank line and the original lyrics/AI disclosure.
    if lines and " | नया " in lines[0]:
        title = lines[0].strip()
        description = "\n".join(lines[2:]).strip()
        description = re.sub(r"\n{3,}", "\n\n", description)
        return title[:100], description[:5000], []
    try:
        marker = next(i for i, line in enumerate(lines) if line.startswith("===== ") and ".mp4" in line)
        lines = lines[marker + 1:]
    except StopIteration:
        pass
    nonempty = [i for i, line in enumerate(lines) if line.strip()]
    if len(nonempty) < 2:
        raise ValueError("youtube.txt में शीर्षक/विवरण नहीं मिला")
    title_index = nonempty[1]  # first line is the channel/series name
    title = lines[title_index].strip()
    description_lines, tags = [], []
    for line in lines[title_index + 1:]:
        if line.startswith("टैग:"):
            tags = [x.strip() for x in line.split(":", 1)[1].split(",") if x.strip()]
        elif not line.startswith(("अपलोड करते समय:", "अपलोड का सुझाव:", "अपलोड के बाद:")):
            description_lines.append(line)
    description = "\n".join(description_lines).strip()
    description = re.sub(r"\n{3,}", "\n\n", description)
    if not title:
        raise ValueError("youtube.txt में शीर्षक नहीं मिला")
    return title[:100], description[:5000], tags[:30]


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
    url = f"{API_URL}/thumbnails/set?videoId={video_id}&uploadType=media"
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


def publish_public(token, video_id):
    body = json.dumps({"id": video_id, "status": {"privacyStatus": "public"}}).encode()
    url = API_URL + "/videos?" + urlencode({"part": "status"})
    with request(url, body, {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json; charset=UTF-8",
    }, method="PUT") as response:
        result = json.loads(response.read())
    confirmed = (result.get("status") or {}).get("privacyStatus")
    if confirmed != "public":
        raise RuntimeError("YouTube ने Public स्थिति की पुष्टि नहीं की; वीडियो Private ही रखी गई")
    return result


def upload_video(token, video, title, description, tags, privacy):
    staged_privacy = initial_privacy(privacy)
    metadata = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "22",
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": staged_privacy,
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


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) != 1:
        raise SystemExit("उपयोग: youtube_upload.py OUTPUT_DIR")
    out = Path(argv[0])
    video = Path(os.environ.get("YOUTUBE_VIDEO_FILE", "short.mp4"))
    if not video.is_absolute():
        video = out / video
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
    # Prefer the main Rashifal thumbnail; alphabetical sorting can otherwise select
    # thumbnail-lucky.jpg (a separate short's artwork) before thumbnail.jpg.
    main_thumbnail = out / "thumbnail.jpg"
    thumbnails = [main_thumbnail] if main_thumbnail.is_file() else sorted(
        p for p in out.glob("thumbnail*.jpg") if p.name != "thumbnail-youtube.jpg"
    )
    if not thumbnails:
        raise FileNotFoundError("थंबनेल नहीं मिली; अपलोड रोक दिया गया")
    upload_thumbnail = youtube_thumbnail(thumbnails[0], out)
    title, description, tags = parse_metadata(metadata_file.read_text(encoding="utf-8"))
    if not title or not description:
        raise ValueError("शीर्षक या विवरण खाली है; अपलोड रोक दिया गया")
    privacy = os.environ.get("YOUTUBE_PRIVACY_STATUS", "private").strip().lower()
    staged_privacy = initial_privacy(privacy)
    token = access_token()
    result = upload_video(token, video, title, description, tags, privacy)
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
        "url": f"https://youtu.be/{video_id}",
    }
    result_file = out / "youtube-upload-result.json"
    result_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        record["thumbnail_uploaded"] = set_thumbnail(token, video_id, upload_thumbnail)
    except Exception as exc:
        record["thumbnail_error"] = f"{type(exc).__name__}: {exc}"[:500]
        result_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError("थंबनेल YouTube पर सेट नहीं हुई; वीडियो Private रखी गई") from exc
    if not record["thumbnail_uploaded"]:
        raise RuntimeError("थंबनेल सेट नहीं हुई; वीडियो Private रखी गई")
    if privacy == "public":
        publish_public(token, video_id)
        record["privacy_status"] = "public"
        record["published_public"] = True
    result_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
