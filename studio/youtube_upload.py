#!/usr/bin/env python3
"""Upload the checked daily Rashifal Short to YouTube as an unlisted first-run test."""
from __future__ import annotations
import json, os, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
API_URL = "https://www.googleapis.com/youtube/v3"

def request(url, data=None, headers=None, method=None):
    req = Request(url, data=data, headers=headers or {}, method=method)
    return urlopen(req, timeout=90)

def access_token():
    fields = {
        "client_id": os.environ["YOUTUBE_CLIENT_ID"],
        "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }
    with request(TOKEN_URL, urlencode(fields).encode(), {"Content-Type":"application/x-www-form-urlencoded"}) as r:
        payload = json.loads(r.read())
    if not payload.get("access_token"):
        raise RuntimeError("Google OAuth ने access token नहीं दिया")
    return payload["access_token"]

def parse_metadata(text):
    lines = text.splitlines()
    title = ""
    description_lines = []
    tags = []
    for line in lines:
        if line.startswith("===== short.mp4"):
            continue
        if not title and line.strip():
            title = line.strip()
            continue
        if line.startswith("टैग:"):
            tags = [x.strip() for x in line.split(":",1)[1].split(",") if x.strip()]
            continue
        if line.startswith("अपलोड करते समय:") or line.startswith("अपलोड का सुझाव:") or line.startswith("अपलोड के बाद:"):
            continue
        description_lines.append(line)
    description = "\n".join(description_lines).strip()
    description = re.sub(r"\n{3,}", "\n\n", description)
    if not title:
        raise ValueError("youtube.txt में शीर्षक नहीं मिला")
    return title[:100], description[:5000], tags[:30]

def upload_video(token, video, title, description, tags):
    visibility = os.getenv("YOUTUBE_PRIVACY_STATUS", "unlisted")
    if visibility not in ("private", "unlisted", "public"):
        raise ValueError("YOUTUBE_PRIVACY_STATUS गलत है")
    metadata = {
        "snippet": {"title": title, "description": description, "tags": tags,
                    "categoryId": "22", "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
        "status": {"privacyStatus": visibility, "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True},
    }
    init = request(UPLOAD_URL + "?uploadType=resumable&part=snippet,status",
                   json.dumps(metadata, ensure_ascii=False).encode("utf-8"),
                   {"Authorization":"Bearer "+token, "Content-Type":"application/json; charset=UTF-8",
                    "X-Upload-Content-Type":"video/mp4", "X-Upload-Content-Length":str(video.stat().st_size)})
    with init:
        session_url = init.headers.get("Location")
    if not session_url:
        raise RuntimeError("YouTube ने resumable upload URL नहीं दिया")
    chunk_size = 8 * 1024 * 1024
    size = video.stat().st_size
    with video.open("rb") as f:
        start = 0
        while start < size:
            chunk = f.read(chunk_size)
            end = start + len(chunk) - 1
            req = Request(session_url, data=chunk, headers={
                "Authorization":"Bearer "+token, "Content-Type":"video/mp4",
                "Content-Length":str(len(chunk)), "Content-Range":f"bytes {start}-{end}/{size}"}, method="PUT")
            try:
                with urlopen(req, timeout=180) as response:
                    result = json.loads(response.read())
                    return result["id"], visibility
            except HTTPError as e:
                if e.code == 308:
                    start = end + 1
                    continue
                detail = e.read().decode("utf-8", "replace")[:1000]
                raise RuntimeError(f"YouTube upload HTTP {e.code}: {detail}") from e
    raise RuntimeError("YouTube upload अधूरा रहा")

def set_thumbnail(token, video_id, path):
    if not path.is_file():
        print("Thumbnail upload छोड़ा: फ़ाइल नहीं मिली")
        return
    boundary = "sahayak-rashifal-thumb-boundary"
    data = path.read_bytes()
    body = (f"--{boundary}\r\nContent-Type: image/jpeg\r\n\r\n".encode() + data +
            f"\r\n--{boundary}--\r\n".encode())
    url = f"{API_URL}/thumbnails/set?videoId={video_id}"
    with request(url, body, {"Authorization":"Bearer "+token,
                             "Content-Type":f"multipart/related; boundary={boundary}",
                             "Content-Length":str(len(body))}, method="POST") as r:
        r.read()

def main():
    out = Path(sys.argv[1])
    video, thumb, meta = out/"short.mp4", out/"thumbnail.jpg", out/"youtube.txt"
    if not all(p.is_file() for p in (video, thumb, meta)):
        raise FileNotFoundError("short.mp4, thumbnail.jpg या youtube.txt नहीं मिला")
    title, description, tags = parse_metadata(meta.read_text(encoding="utf-8"))
    token = access_token()
    video_id, visibility = upload_video(token, video, title, description, tags)
    try:
        set_thumbnail(token, video_id, thumb)
    except Exception as exc:
        print(f"Thumbnail upload में त्रुटि: {type(exc).__name__}: {exc}")
    print(json.dumps({"video_id":video_id, "visibility":visibility,
                      "url":f"https://youtu.be/{video_id}", "title":title}, ensure_ascii=False))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"YouTube upload रुका: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
