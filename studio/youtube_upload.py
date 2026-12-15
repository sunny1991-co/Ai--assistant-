"""YouTube upload, always PRIVATE (master workflow step 5; owner: "Private upload, Publish main").

The owner checks each video in YouTube Studio and presses Publish there; this code never makes a video public.
Facts from Google's own YouTube Data API discovery document (youtube/v3, revision 20261214):
- videos.insert without status.privacyStatus defaults to PUBLIC, so "private" is always sent explicitly;
- uploads go to /upload/youtube/v3/videos (resumable), thumbnails to /upload/youtube/v3/thumbnails/set;
- default limit 100 uploads a day per project;
- status.containsSyntheticMedia discloses realistic AI-made scenes (our pictures and clips are AI-made).

Channel mapping: khoj-* releases → Khoji; sanatan-* (Rashifal, parv, katha, kahani, music) → Adhyatmik. Each
upload first checks that the saved refresh token really belongs to the saved channel id.

    python3 studio/youtube_upload.py --tag RELEASE_TAG          # one release (manual)
    python3 studio/youtube_upload.py --pending                  # hourly: new releases, if auto is on
Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_KHOJI / YT_REFRESH_ADHYATMIK, YT_CHANNEL_KHOJI / YT_CHANNEL_ADHYATMIK.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import limits

TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://youtube.googleapis.com/youtube/v3"
UPLOAD = "https://youtube.googleapis.com/upload/youtube/v3"
REPO = os.environ.get("GITHUB_REPOSITORY", "sunny1991-co/Ai--assistant-")
DONE = "youtube-uploaded.json"
STATUS = Path(__file__).resolve().parent / "status" / "youtube.json"
MAX_PER_RUN = 6
BRAND_LINES = {"सनातन रहस्य", "सच समझो", "खोजी", "Khoji"}


class ApiError(Exception):
    def __init__(self, code, text):
        super().__init__(f"HTTP {code}: {text[:300]}")
        self.code, self.text = code, text


def http(method, url, body=None, headers=None, data=None, timeout=120):
    headers = dict(headers or {})
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json; charset=UTF-8"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, dict(r.headers), (json.loads(raw) if raw.strip().startswith(b"{") else {})
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode("utf-8", "replace")) from None


# ---------- which channel ----------
def channel_for(tag):
    if tag.startswith("khoj-"):
        return "KHOJI"
    if tag.startswith("sanatan-"):
        return "ADHYATMIK"
    return None


def credentials(channel, env=None):
    env = os.environ if env is None else env
    need = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", f"YT_REFRESH_{channel}", f"YT_CHANNEL_{channel}")
    if not all((env.get(k) or "").strip() for k in need):
        return None
    return {k: env[k].strip() for k in need}


def access_token(cred, channel, post=http):
    try:
        _, _, d = post("POST", TOKEN_URL, data=urllib.parse.urlencode({
            "client_id": cred["YT_CLIENT_ID"], "client_secret": cred["YT_CLIENT_SECRET"],
            "refresh_token": cred[f"YT_REFRESH_{channel}"], "grant_type": "refresh_token"}).encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded"})
    except ApiError as e:
        if e.code in (400, 401) and "invalid_grant" in e.text:
            raise RuntimeError("YouTube जुड़ाव पुराना हो गया — ऐप में 'दोबारा जोड़ें' दबाएँ") from None
        raise
    return d["access_token"]


def check_channel(token, expected, get=http):
    """The token must belong to the channel the owner confirmed in the app: a video never goes to the wrong channel."""
    _, _, d = get("GET", f"{API}/channels?part=id,snippet&mine=true", headers={"Authorization": "Bearer " + token})
    ids = [c.get("id") for c in d.get("items", [])]
    if expected not in ids:
        raise RuntimeError("YouTube चैनल मेल नहीं खाता (ऐप में जोड़ा गया चैनल अलग है) — अपलोड रोका")
    return next(c["snippet"].get("title", "") for c in d["items"] if c["id"] == expected)


# ---------- title, description, tags from youtube.txt ----------
def sections(text):
    """{file name: text} for "===== long.mp4 (thumbnail.jpg) =====" sections; {"": text} without them."""
    parts = re.split(r"^=====\s*([\w.-]+\.mp4)[^\n]*=====\s*$", text, flags=re.M)
    if len(parts) == 1:
        return {"": text}
    return {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def meta_for(text, file):
    """Title, description and tags for one video file, from any of the studios' youtube.txt formats."""
    secs = sections(text)
    body = secs.get(file) or secs.get("") or next(iter(secs.values()))
    title = short = None
    tags, desc = [], []
    for line in body.strip().splitlines():
        s = line.strip()
        m = re.match(r"^(Short का शीर्षक|शीर्षक|टैग|Tags|विवरण)\s*:\s*(.*)$", s)
        if m:
            key, val = m.groups()
            if key == "Short का शीर्षक":
                short = val
            elif key == "शीर्षक":
                title = val
            elif key in ("टैग", "Tags"):
                tags = [t.strip() for t in val.split(",") if t.strip()]
            elif val:
                desc.append(val)
            continue
        if title is None and s and s not in BRAND_LINES:
            title = s
            continue
        if s in BRAND_LINES and not desc:
            continue
        desc.append(line.rstrip())
    vertical = bool(re.match(r"(short|lucky|teaser|part\d)", Path(file).stem))
    name = (short or (title + " #Shorts" if title else "")) if vertical else (title or short or "")
    out_tags, size = [], 0
    for t in tags:
        t = t.replace("<", "").replace(">", "")[:60]
        if size + len(t) + 2 > 480:
            break
        out_tags.append(t); size += len(t) + 2
    description = "\n".join(desc).strip().replace("<", "‹").replace(">", "›")
    return dict(title=_cut(name.replace("<", "").replace(">", ""), 100), description=description[:4900], tags=out_tags)


def _cut(s, n):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def body_for(meta):
    """The videos.insert body. privacyStatus is ALWAYS private: the owner publishes in YouTube Studio."""
    return {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
                       "embeddable": True}}


def upload(path, meta, token, call=http):
    body = body_for(meta)
    assert body["status"]["privacyStatus"] == "private"
    size = Path(path).stat().st_size
    _, headers, _ = call("POST", f"{UPLOAD}/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false",
                         body=body, headers={"Authorization": "Bearer " + token, "X-Upload-Content-Type": "video/mp4",
                                             "X-Upload-Content-Length": str(size)})
    where = headers.get("Location") or headers.get("location")
    if not where:
        raise RuntimeError("YouTube ने upload का पता (Location) नहीं दिया")
    with open(path, "rb") as f:
        _, _, video = call("PUT", where, data=f, headers={"Authorization": "Bearer " + token, "Content-Type": "video/mp4",
                                                          "Content-Length": str(size)}, timeout=3600)
    if video.get("status", {}).get("privacyStatus") not in (None, "private"):
        raise RuntimeError("YouTube ने वीडियो private नहीं रखा — तुरंत Studio में देखें")
    return video["id"]


def thumbnail(video_id, jpg, token, call=http):
    call("POST", f"{UPLOAD}/thumbnails/set?videoId={video_id}", data=Path(jpg).read_bytes(),
         headers={"Authorization": "Bearer " + token, "Content-Type": "image/jpeg"})


# ---------- releases ----------
def gh(*args, binary=False):
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=not binary).stdout


def release(tag):
    return json.loads(gh(f"repos/{REPO}/releases/tags/{tag}"))


def download(rel, name, dst):
    a = next((a for a in rel["assets"] if a["name"] == name), None)
    if not a:
        return None
    Path(dst).write_bytes(gh("-H", "Accept: application/octet-stream", f"repos/{REPO}/releases/assets/{a['id']}", binary=True))
    return Path(dst)


def do_release(tag, env=None, call=http, fetch=None, check=None, attach=None, get_file=None):
    """Upload every MP4 of one release as PRIVATE to its channel. Returns a list of {file, id, studio} (or raises)."""
    env = os.environ if env is None else env
    channel = channel_for(tag)
    if not channel:
        return {"skipped": "not a channel release"}
    cred = credentials(channel, env)
    if not cred:
        return {"skipped": f"{channel} चैनल ऐप में अभी जोड़ा नहीं गया"}
    rel = (fetch or release)(tag)
    names = [a["name"] for a in rel.get("assets", [])]
    if DONE in names:
        return {"skipped": "पहले ही अपलोड हो चुका"}
    if rel.get("draft") or tag.startswith("test-"):
        return {"skipped": "draft / test"}
    work = Path(tempfile.mkdtemp())
    videos = sorted(n for n in names if n.endswith(".mp4"))
    if not videos:
        return {"skipped": "कोई वीडियो नहीं"}
    for n in videos + [n for n in names if n.startswith("thumbnail") and n.endswith(".jpg")] + ["youtube.txt"]:
        (get_file or download)(rel, n, work / n)
    text = (work / "youtube.txt").read_text(encoding="utf-8") if (work / "youtube.txt").exists() else ""
    import final_check
    ok = (check or (lambda folder: final_check.main([str(folder)]) == 0))(work)
    if not ok:
        raise RuntimeError("अंतिम जाँच में वीडियो रुकी — YouTube पर नहीं भेजी")
    token = access_token(cred, channel, call)
    name = check_channel(token, cred[f"YT_CHANNEL_{channel}"], call)
    done = []
    for v in videos:
        meta = meta_for(text, v) if text else dict(title=_cut(rel.get("name", tag), 100), description="", tags=[])
        if not meta["title"]:
            meta["title"] = _cut(rel.get("name", tag), 100)
        vid = upload(work / v, meta, token, call)
        thumb = work / "thumbnail.jpg"
        if v.startswith("long") and thumb.exists():
            try:
                thumbnail(vid, thumb, token, call)
            except ApiError as e:      # e.g. the channel is not verified for custom thumbnails: the video stays
                print(f"::warning title=youtube::{v}: thumbnail नहीं लगा ({e.code})")
        done.append({"file": v, "id": vid, "title": meta["title"], "channel": name,
                     "studio": f"https://studio.youtube.com/video/{vid}/edit", "privacy": "private"})
        print(f"📺 {v} → {name}: private, Studio में देखें: https://studio.youtube.com/video/{vid}/edit", flush=True)
    report = work / DONE
    report.write_text(json.dumps({"uploaded": done, "at": dt.datetime.now(dt.timezone.utc).isoformat()},
                                 ensure_ascii=False, indent=1))
    (attach or (lambda path: subprocess.run(["gh", "release", "upload", tag, str(path), "-R", REPO], check=True)))(report)
    return done


def auto_on(path=STATUS):
    try:
        return bool(json.loads(Path(path).read_text()).get("auto"))
    except (OSError, ValueError):
        return False


def pending(hours=48, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    rels = json.loads(gh(f"repos/{REPO}/releases?per_page=40"))
    out = []
    for r in rels:
        made = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        if (now - made).total_seconds() > hours * 3600 or r.get("draft") or r["tag_name"].startswith("test-"):
            continue
        if not channel_for(r["tag_name"]) or any(a["name"] == DONE for a in r["assets"]):
            continue
        if not any(a["name"].endswith(".mp4") for a in r["assets"]):
            continue
        out.append(r["tag_name"])
    return out[:MAX_PER_RUN]


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--tag")
    a.add_argument("--pending", action="store_true")
    args = a.parse_args(argv)
    if args.pending and not auto_on():
        print("Auto upload ऐप में बंद है — कुछ नहीं भेजा।")
        return 0
    tags = [args.tag] if args.tag else pending() if args.pending else []
    failed = 0
    for tag in tags:
        try:
            r = do_release(tag)
            if isinstance(r, dict):
                print(f"{tag}: छोड़ा — {r['skipped']}")
            else:
                limits.note("youtube", "ok", f"{len(r)} private")
        except ApiError as e:
            failed += 1
            quota = e.code == 403 and re.search(r"quota|uploadLimitExceeded", e.text)
            limits.note("youtube", "used-up" if quota else "failed", "daily upload limit" if quota else f"HTTP {e.code}")
            print(f"::error title=youtube::{tag}: {e}")
            if quota:
                break
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"::error title=youtube::{tag}: {e}")
    return 1 if failed and args.tag else 0


if __name__ == "__main__":
    sys.exit(main())
