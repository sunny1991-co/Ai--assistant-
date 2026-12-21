"""Watch the winning videos and ours with Gemini (owner, 19 Dec: "koi toh rasta hogi ki tum unki videos dekh sako
automatic" → "Haan banao").

The Gemini API watches a public YouTube URL itself (official docs: ai.google.dev, video understanding; public videos
only, free tier at most 8 hours of YouTube video a day). Nothing is downloaded from YouTube. Our own package mp4s go
up through the Gemini File API and are deleted right after. Same questions for both, so the answers compare.

Only the owner's own Gemini keys (GEMINI_API_KEY, GEMINI_API_KEY_2) are used; family keys are never pooled.

    python studio/video_watch.py REVIEW_DIR PACKAGES_DIR   → video_watch.json + a section in review.md
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import writer  # noqa: E402

KINDS = ("राशिफल", "कथा", "भजन", "सच")
PER_KIND = 1             # owner (19 Dec): "Etni videos mt dekho" — the one top video of each kind
MAX_THEIRS = 4           # YouTube videos a day (each ≤ MAX_SECONDS → far under the free 8 hours)
MAX_SECONDS = 180
MAX_OURS = 4
GAP = 45                 # seconds between videos: the free tier counts tokens per minute
MODELS = ("gemini-flash-latest", "gemini-2.5-flash")   # only if the model list cannot be read
UPLOAD = "https://generativelanguage.googleapis.com/upload/v1beta/files"
FILES = "https://generativelanguage.googleapis.com/v1beta/"

FIELDS = {
    "hook_words": "the exact spoken words of the first 3 seconds, in the original language (empty if no speech)",
    "hook_text_on_screen": "the exact on-screen text in the first 3 seconds",
    "hook_type": "question / shock / promise / story / greeting / music only / other",
    "voice": "male or female or none, human or AI-sounding, pace (slow/normal/fast, words per second if you can tell), emotion",
    "music": "background music style and loudness against the voice; sound effects",
    "on_screen_text": "size, colour, outline/box, position, how often it changes",
    "visual_style": "real footage / AI pictures / cartoon / still photos / mixed; colour palette",
    "background": "what is behind the speaker or main subject",
    "cut_every_seconds": "average seconds between picture changes (a number)",
    "structure": "the beats with their times, e.g. 0-3s hook, 3-20s …",
    "ending_cta": "the exact ending words/text asking to like, subscribe, comment or follow",
    "length_seconds": "length of the video in seconds (a number)",
    "why_it_works": "2-3 short reasons a viewer keeps watching",
    "weak_points": "2-3 things that are weak or could be better",
}
PROMPT = ("Watch this whole video carefully, with its sound. Describe it for a creator who wants to make a better video "
          "of the same kind. Answer only with one JSON object with exactly these keys:\n"
          + "\n".join(f'"{k}": {v}' for k, v in FIELDS.items())
          + "\nWrite the descriptions in simple Hindi (Devanagari); keep quoted words exactly as spoken or shown. "
            "Do not guess: if something cannot be heard or seen, write \"पता नहीं\".")

GAPS_PROMPT = """These are notes on today's most-watched {kind} videos on YouTube in India (theirs) and on our new
videos of the same kind (ours). Compare them. Answer only with JSON:
{{"better_in_theirs": ["what they do better, concrete"], "better_in_ours": ["what we already do better"],
  "fix": ["up to 5 concrete changes for our next video: exact first line style, voice pace, text size/colour, cut rhythm, ending"]}}
Write in simple Hindi. Theirs: {theirs}
Ours: {ours}"""


OWNER_KEYS = ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_PARV", "GEMINI_API_KEY_2_PARV",
              "GEMINI_API_KEY_KAHANI", "GEMINI_API_KEY_2_KAHANI", "GEMINI_API_KEY_QUIZ")


CHANNEL_KEYS = {"sanatan": ("GEMINI_API_KEY_SANATAN", "GEMINI_API_KEY_2_SANATAN"),
                "khoj": ("GEMINI_API_KEY_KHOJ", "GEMINI_API_KEY_2_KHOJ")}


def keys(channel=None):
    """All the owner's own keys (owner, 21 Dec: "3 key hai", "sabhi key add ki hai"), in order; never the wife's
    (_SANATAN), the mother's (_KHOJ) or _MAKEOVER. Exam Adda's key last. Never printed."""
    out = []
    # 16 Dec rule: a channel's own person's keys first (Katha: the wife's, Sach: the mother's), then the common ones
    for name in CHANNEL_KEYS.get(channel or "", ()) + OWNER_KEYS:
        v = (os.environ.get(name) or "").strip()
        if v and v not in out:
            out.append(v)
    return out


def models_for(key):
    """The newest flash models the key can use (same choice as writer.py); 2.5-flash gave 404 on 19 Dec."""
    try:
        found = writer.gemini_models(key)[:3]
    except Exception:  # noqa: BLE001
        found = []
    return found or list(MODELS)


def ask(part, key_list, models=None, post=None, pause=20, prompt=None):
    """One video part + PROMPT → dict. Switches key only on quota/rate limits; a missing model tries the next;
    a busy model (503/500) or a timeout is tried once more after a pause, then the next model."""
    post = post or writer._post
    body = {"contents": [{"role": "user", "parts": [part, {"text": prompt or PROMPT}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4000, "responseMimeType": "application/json"}}
    last = None
    for key_no, key in enumerate(key_list, 1):
        quota = False
        for model in (models or models_for(key)):
            for attempt in range(2):
                try:
                    d = post(f"{writer.GEM}/{model}:generateContent?key={key}", body, {}, timeout=300)
                except writer.ApiError as e:
                    last = e
                    why = re.sub(r"key=[^&\s\"]+", "key=…", str(e))[60:220].replace("\n", " ")
                    print(f"Gemini key {key_no}, {model}: {e.code} {why}", flush=True)
                    if writer._quota_error(e) and attempt == 0 and "per day" not in str(e).lower():
                        time.sleep(pause * 3)    # free tier: tokens per minute; one video is many tokens
                        continue
                    if writer._quota_error(e):
                        quota = True
                        break
                    if e.code in (500, 503) and attempt == 0:
                        time.sleep(pause)
                        continue
                    if e.code in (404, 500, 503):
                        break        # next model
                    raise
                except (TimeoutError, OSError) as e:
                    last = e
                    print(f"Gemini key {key_no}, {model}: {type(e).__name__}", flush=True)
                    if attempt == 0:
                        continue
                    break
                c = (d.get("candidates") or [{}])[0]
                text = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
                found = parse(text)
                if not isinstance(found, dict):
                    raise RuntimeError(f"{model}: no JSON ({c.get('finishReason', '?')})")
                found["model"] = model
                return found
            if quota:
                break        # next key
    if last is not None and getattr(last, "code", None) != 429:
        raise last
    raise RuntimeError(f"Gemini quota/key: {getattr(last, 'code', last)}")


def parse(text):
    """The first JSON object in the answer (fences and extra words allowed)."""
    text = re.sub(r"```(?:json)?", "", text or "")
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text, m.start())
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


def youtube_part(video_id):
    return {"file_data": {"file_uri": f"https://www.youtube.com/watch?v={video_id}"}}


def _request(url, data=None, headers=None, method=None, timeout=300):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.headers, (r.read() or b"{}")


def upload(path, key, request=_request, wait=5, tries=60):
    """Gemini File API, resumable upload; waits until the file is ACTIVE. Returns the file record."""
    data = Path(path).read_bytes()
    h, _ = request(f"{UPLOAD}?key={key}", json.dumps({"file": {"display_name": Path(path).name}}).encode(), {
        "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(len(data)), "X-Goog-Upload-Header-Content-Type": "video/mp4",
        "Content-Type": "application/json"}, "POST")
    url = h.get("x-goog-upload-url") or h.get("X-Goog-Upload-URL")
    _, raw = request(url, data, {"Content-Length": str(len(data)), "X-Goog-Upload-Offset": "0",
                                 "X-Goog-Upload-Command": "upload, finalize"}, "POST")
    f = json.loads(raw)["file"]
    for _ in range(tries):
        if f.get("state") == "ACTIVE":
            return f
        if f.get("state") == "FAILED":
            raise RuntimeError("Gemini could not read the video")
        time.sleep(wait)
        _, raw = request(f"{FILES}{f['name']}?key={key}")
        f = json.loads(raw)
    raise RuntimeError("Gemini file not ready in time")


def forget(f, key, request=_request):
    try:
        request(f"{FILES}{f['name']}?key={key}", method="DELETE")
    except Exception as exc:  # noqa: BLE001 — files expire on their own after 48 hours anyway
        print("delete failed:", type(exc).__name__)


def pick_theirs(market, per_kind=PER_KIND, cap=MAX_THEIRS, max_seconds=MAX_SECONDS):
    """Top videos per kind (≤ 3 min, already sorted by views per day), taken in turns so every kind gets some."""
    kinds = [k for k in KINDS if k in market] + [k for k in market if k not in KINDS]   # niche scan: its own kinds
    lists = {k: [v for v in (market.get(k) or {}).get("top", []) if 0 < (v.get("seconds") or 0) <= max_seconds][:per_kind]
             for k in kinds}
    out = []
    for rank in range(per_kind):
        for k in kinds:
            if rank < len(lists[k]) and len(out) < cap:
                out.append((k, lists[k][rank]))
    return out


def pick_ours(packages_dir, length_of, cap=MAX_OURS, max_seconds=MAX_SECONDS + 20):
    import channel_review as cr
    import youtube_upload
    out = []
    for d in sorted(p for p in Path(packages_dir).iterdir() if p.is_dir() and p.name != "theirs"):
        meta = (d / "youtube.txt").read_text(encoding="utf-8") if (d / "youtube.txt").is_file() else ""
        for video in sorted(p for p in d.glob("*.mp4") if not p.stem.endswith("-en")):
            if len(out) >= cap or not 0 < length_of(video) <= max_seconds:
                continue
            try:
                title = youtube_upload.parse_metadata(meta, video.name)["title"]
            except ValueError:
                title = ""
            out.append((cr.kind_of(d.name, title), video, title))
    return out


def gaps(kind, theirs, ours, key_list, plain=None):
    plain = plain or writer.gemini_plain
    slim = lambda xs: json.dumps([{k: x.get(k) for k in FIELDS} for x in xs], ensure_ascii=False)
    answer, _ = plain(GAPS_PROMPT.format(kind=kind, theirs=slim(theirs), ours=slim(ours)), key_list[0])
    found = parse(answer)
    return found if isinstance(found, dict) else {}


def run(review_dir, packages_dir, key_list=None, watch=None, upload_ours=None, length_of=None):
    import channel_review as cr
    key_list = key_list if key_list is not None else keys()
    review_dir = Path(review_dir)
    if not key_list:
        print("No Gemini key: videos not watched today")
        return {}
    watch = watch or (lambda part: ask(part, key_list))
    length_of = length_of or cr.duration
    r = json.loads((review_dir / "review.json").read_text(encoding="utf-8"))
    result = {k: dict(theirs=[], ours=[]) for k in KINDS}
    result.update({k: dict(theirs=[], ours=[]) for k in r.get("market", {}) if k not in result})
    for n, (kind, v) in enumerate(pick_theirs(r.get("market", {}))):
        if n:
            time.sleep(GAP)
        note = dict(id=v["id"], title=v["title"], channel=v.get("channel"), views_per_day=v.get("views_per_day"),
                    seconds=v.get("seconds"))
        try:
            note.update(watch(youtube_part(v["id"])))
        except Exception as exc:  # noqa: BLE001 — one video failing must not stop the rest
            note["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
        result[kind]["theirs"].append(note)
    if packages_dir and Path(packages_dir).is_dir():
        for kind, video, title in pick_ours(packages_dir, length_of):
            time.sleep(GAP)
            note = dict(package=video.parent.name, video=video.name, title=title, seconds=round(length_of(video)))
            try:
                note.update(upload_ours(video) if upload_ours else _watch_file(video, key_list))
            except Exception as exc:  # noqa: BLE001
                note["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
            result.setdefault(kind, dict(theirs=[], ours=[]))["ours"].append(note)
    for kind, x in result.items():
        good_theirs = [n for n in x["theirs"] if "error" not in n]
        good_ours = [n for n in x["ours"] if "error" not in n]
        if good_theirs and good_ours:
            try:
                x["gaps"] = gaps(kind, good_theirs, good_ours, key_list)
            except Exception as exc:  # noqa: BLE001
                x["gaps"] = dict(error=type(exc).__name__)
    (review_dir / "video_watch.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    text = markdown(result)
    with open(review_dir / "review.md", "a", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    return result


def _watch_file(video, key_list):
    f = upload(video, key_list[0])
    try:
        return ask({"file_data": {"mime_type": "video/mp4", "file_uri": f["uri"]}}, key_list[:1])
    finally:
        forget(f, key_list[0])


def _t(x):
    if x is None:
        return ""
    if isinstance(x, list):
        return "; ".join(_t(i) for i in x)
    if isinstance(x, dict):
        return ", ".join(f"{k}: {_t(v)}" for k, v in x.items())
    return str(x)


def _line(n):
    if "error" in n:
        return [f"  - देख नहीं पाए ({n['error']})"]
    g = lambda k: _t(n.get(k))
    return [f"  - पहले 3 सेकंड: \"{g('hook_words')}\" · स्क्रीन पर: \"{g('hook_text_on_screen')}\" ({g('hook_type')})",
            f"  - आवाज़: {g('voice')} · संगीत: {g('music')}",
            f"  - लिखावट: {g('on_screen_text')} · तस्वीरें: {g('visual_style')} · पीछे: {g('background')}",
            f"  - हर {g('cut_every_seconds') or '?'} सेकंड में तस्वीर बदलती · लंबाई {n.get('seconds') or g('length_seconds')}s · अंत: \"{g('ending_cta')}\"",
            f"  - ढाँचा: {g('structure')}",
            f"  - क्यों चलती है: {g('why_it_works')} · कमज़ोर: {g('weak_points')}"]


def markdown(result):
    lines = ["", "## उनकी वीडियो अंदर से (Gemini ने पूरी वीडियो देखी)", ""]
    for kind, x in result.items():
        if not x["theirs"] and not x["ours"]:
            continue
        lines += [f"### {kind}", ""]
        for n in x["theirs"]:
            lines.append(f"- उनकी: {n['title']} · {_t(n.get('channel'))} · {_t(n.get('views_per_day'))}/दिन · youtu.be/{n['id']}")
            lines += _line(n)
        for n in x["ours"]:
            lines.append(f"- हमारी: {n['package']}/{n['video']} · {n.get('title', '')}")
            lines += _line(n)
        g = x.get("gaps") or {}
        if g.get("fix"):
            lines += ["", "हमें क्या बदलना है:"] + [f"  {i}. {_t(t)}" for i, t in enumerate(g["fix"] if isinstance(g["fix"], list) else [g["fix"]], 1)]
        if g.get("better_in_ours"):
            lines.append(f"हम पहले से बेहतर: {_t(g['better_in_ours'])}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
