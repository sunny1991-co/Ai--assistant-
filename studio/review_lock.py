"""Nothing goes public without a written pass, and no video eats the day's limits (owner, 23 Dec: "har video ki ek-ek cheez
tum khud dekhoge upload karne se pehle … ek hi video baar-baar banane mein saari limit khatm na ho jaaye").

The reviewer, after watching the whole video, gives the workflow that publishes it a pass for each file:
    PASSES='{"short.mp4": {"sha256": "…", "video_id": "…", "compared_with": "…", "checks": {"watched_whole": true, …}}}'
    python studio/review_lock.py passes DIR                      → DIR/pass-<file>.json (refuses while any check is not yes)
The sha256 is of the file that was watched: a video changed after its review needs a new review.

    python studio/review_lock.py attempt KEY [MAX]               → stops when this video was already made MAX times today
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MAX_TRIES = 3            # the first make and two repairs in one day; after that the video waits for the next day
CHECKS = {
    "watched_whole": "the whole video was watched, first to last second",
    "sound_heard": "Gemini heard the sound: clear, no cut word, the right voice or music",
    "background_ok": "every picture fits its line; no broken hands, faces, animals or letters",
    "text_ok": "all writing is right, readable and inside the safe area",
    "facts_ok": "facts, dates, answers and scripture were checked against a real source",
    "better_than_winner": "side by side it is as good as or better than the winner named in compared_with",
    "title_ok": "title, description and thumbnail match the video",
}


class NotReviewed(RuntimeError):
    pass


def sha(video):
    return hashlib.sha256(Path(video).read_bytes()).hexdigest()


def missing(record):
    out = [k for k in CHECKS if (record.get("checks") or {}).get(k) is not True]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", str(record.get("compared_with") or "")):
        out.append("compared_with (the winner's YouTube id)")
    return out


def pass_file(video):
    return Path(video).with_name(f"pass-{Path(video).name}.json")


def write(video, record):
    lacks = missing(record)
    if lacks:
        raise NotReviewed("not passed: " + ", ".join(lacks))
    if record.get("sha256") != sha(video):
        raise NotReviewed(f"{Path(video).name}: this is not the file that was reviewed")
    dst = pass_file(video)
    dst.write_text(json.dumps(dict(record, file=Path(video).name), ensure_ascii=False, indent=1), encoding="utf-8")
    return dst


def require(video, video_id=None):
    """The pass of exactly this file, or NotReviewed. video_id: the private upload that is about to become public."""
    try:
        record = json.loads(pass_file(video).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise NotReviewed(f"{Path(video).name}: समीक्षा का पास नहीं मिला, इसलिए public नहीं होगी। "
                          "पूरी वीडियो देखकर workflow को passes= दें (studio/channel/REVIEW.md, studio/review_lock.py)") from None
    lacks = missing(record)
    if record.get("sha256") != sha(video):
        lacks.append("the file changed after its review")
    if video_id and record.get("video_id") != video_id:
        lacks.append("the pass is for another upload")
    if lacks:
        raise NotReviewed(f"{Path(video).name}: public नहीं होगी: " + ", ".join(lacks))
    return record


def attempt(key, most=MAX_TRIES, gh=None, day=None):
    """The number of this make today, or None when the video already had its tries."""
    if gh is None:
        import youtube_upload
        gh = youtube_upload._gh
    day = day or datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    prefix = f"tries/{day}/{re.sub(r'[^A-Za-z0-9._-]', '-', key)}/"
    n = len(gh(f"git/matching-refs/tags/{prefix}") or []) + 1
    if n > most:
        return None
    gh("git/refs", {"ref": f"refs/tags/{prefix}{n}", "sha": os.environ["GITHUB_SHA"]})
    return n


def main(argv):
    if len(argv) == 2 and argv[0] == "passes":
        for name, record in json.loads(os.environ.get("PASSES") or "{}").items():
            if not re.fullmatch(r"[A-Za-z0-9._-]+\.mp4", name):
                raise NotReviewed(f"bad file name: {name!r}")
            print(write(Path(argv[1]) / name, record).name)
    elif len(argv) in (2, 3) and argv[0] == "attempt":
        n = attempt(argv[1], int(argv[2]) if len(argv) == 3 else MAX_TRIES)
        if n is None:
            print(f"::error::{argv[1]} आज {argv[2] if len(argv) == 3 else MAX_TRIES} बार बन चुकी है; free limit बचाने के लिए अब कल बनेगी")
            return 1
        print(f"::notice::{argv[1]}: आज की कोशिश {n}")
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except NotReviewed as exc:
        print(f"::error::{exc}")
        sys.exit(1)
