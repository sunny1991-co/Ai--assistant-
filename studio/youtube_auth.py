#!/usr/bin/env python3
"""One-time OAuth helper: prints a refresh_token for YouTube Data API v3.

Run locally (not in CI). Requires a Google Cloud project with YouTube Data
API v3 enabled and an OAuth 2.0 Desktop client.

Usage:
    python youtube_auth.py CLIENT_ID CLIENT_SECRET

Opens a URL in the browser. Log in with the Google account that owns the
YouTube channel, paste the localhost URL (or just its code) back, and the script prints
the refresh_token to store as a GitHub secret.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"
# Google retired the OOB flow; on a phone the localhost page fails to load but its URL still holds the code.
REDIRECT_URI = "http://localhost:8085"


def main():
    if len(sys.argv) != 3:
        raise SystemExit("उपयोग: youtube_auth.py CLIENT_ID CLIENT_SECRET")
    client_id, client_secret = sys.argv[1], sys.argv[2]

    params = urlencode({
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
    })
    url = f"{AUTH_URL}?{params}"
    print(f"\nयह URL ब्राउज़र में खोलें:\n\n{url}\n")
    print("Google में लॉगिन करें (जिस YouTube channel का है),")
    print("अनुमति दें। फिर 'localhost refused' वाले पेज का पूरा URL यहाँ paste करें:\n")
    code = input("URL या code: ").strip()
    if "code=" in code:
        code = parse_qs(urlparse(code).query).get("code", [""])[0]
    if not code:
        raise SystemExit("Code खाली है")

    body = urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code",
    }).encode()
    req = Request(TOKEN_URL, data=body,
                  headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())

    refresh_token = result.get("refresh_token")
    if not refresh_token:
        print("Error:", json.dumps(result, indent=2))
        raise SystemExit("refresh_token नहीं मिला")

    print(f"\n=== Refresh Token (GitHub Secret में store करें) ===\n")
    print(refresh_token)
    print(f"\nइसे GitHub Secrets में YT_REFRESH_TOKEN (owner), YT_REFRESH_TOKEN_SANATAN (wife) या YT_REFRESH_TOKEN_KHOJ (mother) के नाम से रखें।")


if __name__ == "__main__":
    main()
