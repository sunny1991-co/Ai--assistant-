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
    try:
        marker = next(i for i, line in enumerate(lines) if line.startswith("===== short.mp4"))
        lines = lines[marker + 1:]
    except StopIteration:
        pass
    nonempty = [i for i, line in enumerate(lines) if line.strip()]
    if len(nonempty) < 2:
        raise ValueError("youtube.txt में शीर्षक/विवरण नहीं मिला")
    # youtube_text writes the channel/series name first and the actual video title second.
    title_index = nonempty[1]
    title = lines[title_index].strip()
    description_lines = []
    tags = []
    for line in lines[title_index + 1:]:
        if line.startswith("टैग:"):
            tags = [x.strip() for x in line.split(":",1)[1].split(",") if x.strip()]
            continue
        if line.startswith(("अपलोड करते समय:", "अपलोड का सुझाव:", "अपलोड के बाद:")):
            continue
        description_lines.append(line)
    description = "\\n".join(description_lines).strip()
    description = re.sub(r"\\n{3,}", "\\n\\n", description)
    if not title:
        raise ValueError("youtube.txt में शीर्षक नहीं मिला")
    return title[:100], description[:5000], tags[:30]
def set_thumbnail(token, video_id, path):
    if not path.is_file():
        print("Thumbnail upload छोड़ा: फ़ाइल नहीं मिली")
        return
    body = path.read_bytes()
    url = f"{API_URL}/thumbnails/set?videoId={video_id}&uploadType=media"
    with request(url, body, {"Authorization":"Bearer "+token,
                             "Content-Type":"image/jpeg",
                             "Content-Length":str(len(body))}, method="POST") as r:
        r.read()

