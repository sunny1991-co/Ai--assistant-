"""Watch a whole video before it goes public (owner, 21 Dec: "phele puri video dekho ... unki jaisi videos se compare
karo uske bad review karne k baad use public karo").

1. Every second of the video as a picture, on contact sheets of 12 (sheet-01.jpg …), so the reviewer sees all of it.
   Black frames and frozen stretches (the same picture for more than FROZEN_SECONDS) are flagged automatically.
2. Gemini watches the whole video with its sound (owner's keys GEMINI_API_KEY / GEMINI_API_KEY_2 only, via
   video_watch) and answers REVIEW: does the picture match the words, empty parts, wrong pictures, hook, ending,
   a 1–10 score. The same questions for one similar top public video (Gemini watches its public URL; nothing is
   downloaded from YouTube), so the two compare side by side.
3. review.md with the flags, both answers and the verdict rule. Public only after a person/reviewer read it all.

    python studio/full_review.py VIDEO.mp4 OUT_DIR [--compare YOUTUBE_ID] [--kind कथा]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PER_SHEET = 12
COLS = 6
THUMB_W = 240
BLACK_MEAN = 14          # mean brightness (0–255) below this: a black/empty frame
FROZEN_DIFF = 0.8        # mean abs difference between two seconds below this: the same picture
FROZEN_SECONDS = 4       # this many seconds of the same picture in a row is flagged
PASS_SCORE = 8
MAX_HOLD = 8             # owner (21 Dec): one picture held 10–17 s made a video with "kuch bhi nahi"
GEMINI_TRIES = 3         # 21 Dec: Gemini answered 503 "high demand"; wait and try again before giving up
GEMINI_PAUSE = 60

REVIEW = {
    "summary": "what the video is about, in 2 lines",
    "hook_first_3s": "exact words and on-screen text of the first 3 seconds, and would a viewer stop scrolling (yes/no, why)",
    "picture_matches_words": "for each part with its seconds: does the picture show what the voice says at that moment? list every mismatch with seconds",
    "empty_or_boring": "seconds where nothing happens, the picture is empty, or a viewer would swipe away",
    "wrong_pictures": "any wrong or strange picture with seconds: wrong deity or symbol, human-animal mix, extra fingers, changing face of the same person, broken text",
    "voice": "is the voice clear, natural, right pace; any mispronounced or cut words",
    "captions": "do captions match the voice, are they readable (size, place), any spelling mistakes",
    "facts": "any statement that seems false or unsupported",
    "ending": "exact ending words, is there a clear call to comment/subscribe",
    "score": "overall score 1-10 as a number, for a Hindi devotional/information Short in India",
    "fix": "up to 5 concrete changes that would make it better",
}
REVIEW_PROMPT = ("Watch this whole video carefully from the first to the last second, with its sound. Review it "
                 "strictly, like an experienced YouTube Shorts editor for Indian Hindi viewers. Answer only with one "
                 "JSON object with exactly these keys:\n"
                 + "\n".join(f'"{k}": {v}' for k, v in REVIEW.items())
                 + "\nWrite in simple Hindi (Devanagari); quote spoken words exactly. Do not guess: if something "
                   "cannot be heard or seen, write \"पता नहीं\".")


def duration(video):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                   "csv=p=0", str(video)], text=True)
    return float(out.strip())


def frames(video, folder):
    """One frame per second, THUMB_W wide. Returns the files in order."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps=1,scale={THUMB_W}:-2", str(folder / "f%04d.png")], check=True)
    return sorted(folder.glob("f*.png"))


def flags(files):
    """Black frames and frozen stretches, with their seconds."""
    from PIL import Image, ImageChops, ImageStat
    found, prev, run_start = [], None, None
    for sec, f in enumerate(files):
        im = Image.open(f).convert("L")
        if ImageStat.Stat(im).mean[0] < BLACK_MEAN:
            found.append(f"{sec}s: काला/खाली फ़्रेम")
        if prev is not None and ImageStat.Stat(ImageChops.difference(im, prev)).mean[0] < FROZEN_DIFF:
            run_start = sec - 1 if run_start is None else run_start
        else:
            if run_start is not None and sec - run_start > FROZEN_SECONDS:
                found.append(f"{run_start}–{sec - 1}s: तस्वीर {sec - run_start} सेकंड तक बिल्कुल रुकी हुई")
            run_start = None
        prev = im
    if run_start is not None and len(files) - run_start > FROZEN_SECONDS:
        found.append(f"{run_start}–{len(files) - 1}s: तस्वीर {len(files) - run_start} सेकंड तक बिल्कुल रुकी हुई")
    return found


def holds(script, seconds, max_hold=MAX_HOLD):
    """From the package's script.json: how long each picture stays on screen (scene time by its words). A picture
    longer than max_hold seconds is flagged. Depth-camera moves make pixels change, so this is read from the script."""
    lines = (script or {}).get("short") or []
    words = [max(len(l.get("text", "").split()), 1) for l in lines]
    total = sum(words)
    found, start, run, image = [], 0.0, 0.0, None
    t = 0.0
    for l, w in zip(lines, words):
        sec = seconds * w / total
        cuts = [0.0] + [x for x in (l.get("switches") or []) if 0 < x < 1] + [1.0] if l.get("image2") else [0.0, 1.0]
        # a line that changes picture part-way alternates its two pictures
        parts = [((l.get("image"), l.get("image2"))[k % 2] if l.get("image2") else l.get("image"), sec * (b - a))
                 for k, (a, b) in enumerate(zip(cuts, cuts[1:]))]
        for img, part in parts:
            if img == image:
                run += part
            else:
                if image is not None and run > max_hold:
                    found.append(f"{start:.0f}–{start + run:.0f}s: एक ही तस्वीर {run:.0f} सेकंड")
                image, start, run = img, t, part
            t += part
    if image is not None and run > max_hold:
        found.append(f"{start:.0f}–{start + run:.0f}s: एक ही तस्वीर {run:.0f} सेकंड")
    return found


def sheets(files, out):
    """Contact sheets of PER_SHEET frames, each with its second written on it."""
    from PIL import Image, ImageDraw
    out = Path(out)
    made = []
    for n in range(0, len(files), PER_SHEET):
        part = [Image.open(f).convert("RGB") for f in files[n:n + PER_SHEET]]
        w, h = part[0].size
        rows = (len(part) + COLS - 1) // COLS
        sheet = Image.new("RGB", (w * COLS, h * rows), (0, 0, 0))
        for i, im in enumerate(part):
            x, y = (i % COLS) * w, (i // COLS) * h
            sheet.paste(im, (x, y))
            d = ImageDraw.Draw(sheet)
            d.rectangle((x, y, x + 46, y + 22), fill=(0, 0, 0))
            d.text((x + 4, y + 4), f"{n + i}s", fill=(255, 255, 0))
        path = out / f"sheet-{n // PER_SHEET + 1:02d}.jpg"
        sheet.save(path, quality=85)
        made.append(path)
    return made


def pick_similar(query, now=None, get=None, videos=None, days=60, max_seconds=180):
    """The most-watched (views per day) public Short of the last `days` days for `query`, Hindi, India.
    Public YouTube Data API (YOUTUBE_API_KEY): one search (100 units) + one videos read. Returns (id, title) or None."""
    import datetime
    import channel_review as cr
    get, videos = get or cr.get, videos or cr.videos
    now = now or datetime.datetime.now(datetime.timezone.utc)
    after = (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = get("search", {"part": "snippet", "q": query, "type": "video", "videoDuration": "short", "regionCode": "IN",
                           "relevanceLanguage": "hi", "publishedAfter": after, "order": "viewCount", "maxResults": 15})
    ids = [i["id"]["videoId"] for i in found.get("items", []) if i.get("id", {}).get("videoId")]
    best = None
    for v in videos(ids) if ids else []:
        if not 0 < v["seconds"] <= max_seconds:
            continue
        age = max((now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).days, 1)
        rate = v["views"] / age
        if best is None or rate > best[0]:
            best = (rate, v["id"], v["title"])
    return (best[1], best[2]) if best else None


def query_from(youtube_txt):
    """Our title without hashtags, emoji and the channel tail: what a viewer would search."""
    import re
    title = ""
    for line in Path(youtube_txt).read_text(encoding="utf-8").splitlines():
        if "शीर्षक" in line and ":" in line:
            title = line.split(":", 1)[1]
            if line.startswith("Short"):
                break
    title = re.sub(r"#\S+", " ", title)
    title = title.split("|")[0]
    title = re.sub(r"[^\w\s\u0900-\u097F]", " ", title)
    return " ".join(title.split())[:80]


def patient(fn, tries=GEMINI_TRIES, pause=GEMINI_PAUSE, sleep=None):
    """Try again after a pause when Gemini is busy (503/500, "high demand"); other errors at once."""
    import time
    sleep = sleep or time.sleep
    for n in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            busy = any(x in str(e) for x in ("503", "500", "high demand", "UNAVAILABLE", "overloaded"))
            if not busy or n == tries - 1:
                raise
            print(f"Gemini busy, try {n + 2} of {tries} in {pause} s", flush=True)
            sleep(pause)


def our_prompt():
    """The review, held against what was really seen in the winners of this channel's kind (winners.py, 23 Dec)."""
    import winners
    seen = winners.standard(os.environ.get("KEYS_OF") or "")
    return REVIEW_PROMPT + ("\n\nHold it against these winning videos of similar channels (voice, background, motion, "
                            "writing); say in \"fix\" where it is weaker:\n" + seen if seen else "")


def watch_ours(video, key_list):
    import video_watch as vw
    last = None
    for key in key_list:          # a file uploaded with one key can only be read with that key
        f = vw.upload(video, key)
        try:
            return patient(lambda: vw.ask({"file_data": {"mime_type": "video/mp4", "file_uri": f["uri"]}}, [key],
                                          prompt=our_prompt()))
        except Exception as e:  # noqa: BLE001 — the next key
            last = e
        finally:
            vw.forget(f, key)
    raise last


def watch_theirs(video_id, key_list):
    import video_watch as vw
    return patient(lambda: vw.ask(vw.youtube_part(video_id), key_list, prompt=REVIEW_PROMPT))


def score(answer):
    try:
        return float(str((answer or {}).get("score", "")).split("/")[0].strip())
    except ValueError:
        return None


def _t(x):
    import video_watch as vw
    return vw._t(x)


def markdown(seconds, found, made, ours, theirs=None, compare=None, kind=""):
    s = score(ours)
    ok = not found and s is not None and s >= PASS_SCORE
    lines = [f"# पूरी वीडियो की जाँच {kind}".rstrip(), "",
             f"लंबाई {seconds:.1f} s · हर सेकंड की तस्वीर: {len(made)} शीट ({', '.join(p.name for p in made)})", "",
             "## अपने-आप मिली कमियाँ", ""] + ([f"- {x}" for x in found] or ["- कोई नहीं"]) + ["", "## तुलना", "",
             "| सवाल | हमारी | " + (f"उनकी ([{compare}](https://youtu.be/{compare}))" if compare else "उनकी") + " |",
             "|---|---|---|"]
    for k in REVIEW:
        a = _t((ours or {}).get(k, "") or (ours or {}).get("error", "")).replace("|", "/").replace("\n", " ")
        b = _t((theirs or {}).get(k, "") or theirs.get("error", "")).replace("|", "/").replace("\n", " ") if theirs else ""
        lines.append(f"| {k} | {a} | {b} |")
    lines += ["", f"स्कोर: हमारी {s if s is not None else '?'} / 10" +
              (f" · उनकी {score(theirs)} / 10" if theirs else ""), "",
              f"नियम: public तभी, जब कोई अपने-आप वाली कमी न हो, स्कोर ≥ {PASS_SCORE}, और सारी शीट देखकर reviewer "
              "हाँ कहे। मशीन का अनुमान: " + ("पास के लायक" if ok else "अभी public नहीं")]
    return "\n".join(lines) + "\n", ok


def run(video, out, compare=None, kind="", key_list=None, ours_fn=watch_ours, theirs_fn=watch_theirs, script=None,
        channel=None):
    import video_watch as vw
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    secs = duration(video)
    files = frames(video, out / "frames")
    found = flags(files) + holds(script, secs)
    made = sheets(files, out)
    key_list = vw.keys(channel) if key_list is None else key_list
    ours = theirs = None
    if key_list:
        try:
            ours = ours_fn(video, key_list)
        except Exception as e:  # noqa: BLE001 — the sheets still come out; the reviewer sees the error
            ours = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        if compare:
            try:
                theirs = theirs_fn(compare, key_list)
            except Exception as e:  # noqa: BLE001
                theirs = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    else:
        ours = {"error": "Gemini key नहीं"}
    text, ok = markdown(secs, found, made, ours, theirs, compare, kind)
    (out / "review.md").write_text(text, encoding="utf-8")
    (out / "review.json").write_text(json.dumps(dict(seconds=secs, flags=found, ours=ours, theirs=theirs,
                                                     compare=compare, machine_pass=ok), ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--compare", default="")
    ap.add_argument("--kind", default="")
    ap.add_argument("--channel", default="", help="sanatan (Katha etc.: the wife's keys first) / khoj (the mother's) / empty")
    ap.add_argument("--script", default="", help="the package's script.json (pictures per scene)")
    ap.add_argument("--query", default="", help="search for a similar top video when --compare is empty")
    a = ap.parse_args(argv)
    compare = a.compare
    if not compare and a.query:
        try:
            picked = pick_similar(a.query)
        except Exception as e:  # noqa: BLE001 — the review still runs without a comparison
            print("similar video search failed:", type(e).__name__)
            picked = None
        if picked:
            compare = picked[0]
            print(f"compare with: {picked[0]} — {picked[1]}")
    script = json.loads(Path(a.script).read_text(encoding="utf-8")) if a.script and Path(a.script).is_file() else None
    ok = run(a.video, a.out, compare or None, a.kind, script=script, channel=a.channel or None)
    print(Path(a.out, "review.md").read_text(encoding="utf-8"))
    print("machine pass" if ok else "NOT ready for public")
    return 0


if __name__ == "__main__":
    sys.exit(main())
