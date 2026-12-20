"""Owner (20 Dec): Exam Adda videos go to @examaddahindi only. Stops the upload when the token belongs to another
channel (the owner's other channels share the Google project)."""
import json, os, sys, urllib.error, urllib.request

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


def main():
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
