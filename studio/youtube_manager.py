#!/usr/bin/env python3
"""Read and safely manage the authenticated YouTube channel.

Requires YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET and YOUTUBE_REFRESH_TOKEN.
No network calls are made at import time. Public publishing is an explicit command.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TOKEN_URL = "https://oauth2.googleapis.com/token"
API_URL = "https://www.googleapis.com/youtube/v3"


def api_request(path: str, token: str, *, params=None, body=None, method="GET"):
    url = API_URL + path
    if params:
        url += "?" + urlencode(params)
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json; charset=UTF-8"
    req = Request(url, data=data, headers=headers, method=method)
    with urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def access_token():
    fields = {
        "client_id": os.environ["YOUTUBE_CLIENT_ID"],
        "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }
    req = Request(TOKEN_URL, data=urlencode(fields).encode(),
                  headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urlopen(req, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))
    token = result.get("access_token")
    if not token:
        raise RuntimeError("Google OAuth access token नहीं मिला")
    return token


def channel_summary(token):
    data = api_request("/channels", token, params={
        "part": "snippet,statistics,contentDetails",
        "mine": "true",
        "maxResults": 1,
    })
    items = data.get("items", [])
    if not items:
        raise RuntimeError("इस Google खाते में कोई YouTube channel नहीं मिला")
    item = items[0]
    stats = item.get("statistics", {})
    return {
        "channel_id": item["id"],
        "title": item.get("snippet", {}).get("title", ""),
        "custom_url": item.get("snippet", {}).get("customUrl", ""),
        "subscribers": stats.get("subscriberCount"),
        "views": stats.get("viewCount"),
        "videos": stats.get("videoCount"),
        "uploads_playlist": item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
    }


def list_videos(token, limit=20):
    channel = channel_summary(token)
    playlist = channel.get("uploads_playlist")
    if not playlist:
        return []
    data = api_request("/playlistItems", token, params={
        "part": "snippet,contentDetails",
        "playlistId": playlist,
        "maxResults": min(max(int(limit), 1), 50),
    })
    ids = [x.get("contentDetails", {}).get("videoId") for x in data.get("items", [])]
    ids = [x for x in ids if x]
    if not ids:
        return []
    videos = api_request("/videos", token, params={
        "part": "snippet,status,statistics",
        "id": ",".join(ids),
        "maxResults": len(ids),
    })
    return [{
        "video_id": v["id"],
        "title": v.get("snippet", {}).get("title", ""),
        "privacy": v.get("status", {}).get("privacyStatus", ""),
        "published_at": v.get("snippet", {}).get("publishedAt", ""),
        "views": v.get("statistics", {}).get("viewCount", "0"),
        "url": "https://youtu.be/" + v["id"],
    } for v in videos.get("items", [])]


def update_video(token, video_id, *, title=None, description=None, tags=None,
                 privacy=None, publish_at=None):
    if not video_id or len(video_id) > 128:
        raise ValueError("सही video ID दें")
    if privacy is not None and privacy not in {"private", "unlisted", "public"}:
        raise ValueError("privacy private, unlisted या public हो सकती है")
    if publish_at is not None and not publish_at.strip():
        raise ValueError("Schedule के लिए RFC3339 timestamp दें")
    if all(value is None for value in (title, description, tags, privacy, publish_at)):
        raise ValueError("कम-से-कम एक बदलाव दें")
    current = api_request("/videos", token, params={"part": "snippet,status", "id": video_id})
    items = current.get("items", [])
    if not items:
        raise RuntimeError("वीडियो नहीं मिली या इस चैनल को उसका अधिकार नहीं है")
    video = items[0]
    snippet = dict(video.get("snippet", {}))
    status = dict(video.get("status", {}))
    if title is not None:
        if not title.strip() or len(title) > 100:
            raise ValueError("Title 1 से 100 अक्षरों का होना चाहिए")
        snippet["title"] = title.strip()
    if description is not None:
        if len(description) > 5000:
            raise ValueError("Description 5000 अक्षरों से अधिक है")
        snippet["description"] = description
    if tags is not None:
        snippet["tags"] = tags[:500]
    if privacy is not None:
        status["privacyStatus"] = privacy
    if publish_at is not None:
        # YouTube accepts publishAt only for private videos scheduled for a future time.
        if status.get("privacyStatus") != "private":
            raise ValueError("Schedule करने से पहले वीडियो Private होनी चाहिए")
        status["publishAt"] = publish_at
    body = {"id": video_id, "snippet": snippet, "status": status}
    return api_request("/videos", token, params={"part": "snippet,status"},
                       body=body, method="PUT")


def main(argv=None):
    parser = argparse.ArgumentParser(description="YouTube channel manager")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("channel", help="अधिकृत channel की जानकारी")
    videos = sub.add_parser("videos", help="हाल के वीडियो")
    videos.add_argument("--limit", type=int, default=20)
    update = sub.add_parser("update", help="वीडियो का title/description/privacy बदलें")
    update.add_argument("--video-id", required=True)
    update.add_argument("--title")
    update.add_argument("--description-file")
    update.add_argument("--tags", help="comma-separated")
    update.add_argument("--privacy", choices=["private", "unlisted", "public"])
    update.add_argument("--publish-at", help="RFC3339 timestamp; video must be private")
    args = parser.parse_args(argv)
    token = access_token()
    if args.command == "channel":
        result = channel_summary(token)
    elif args.command == "videos":
        result = list_videos(token, args.limit)
    else:
        description = None
        if args.description_file:
            description = Path(args.description_file).read_text(encoding="utf-8")
        tags = [x.strip() for x in args.tags.split(",") if x.strip()] if args.tags is not None else None
        result = update_video(token, args.video_id, title=args.title,
                              description=description, tags=tags,
                              privacy=args.privacy, publish_at=args.publish_at)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
