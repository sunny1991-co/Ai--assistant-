"""Owner: "pehle bhejo, baad mein jodo". Kaggle accepts the clip job but its free GPU queue can take an hour, so
the pictures of a later video are made and sent to Kaggle one day early; the next day the video only collects the
clips (by then long finished). Nothing waits on this: when the early job is missing, or its pictures are not the
ones the video uses, the video falls back to sending the job itself, as before.

Layout under GPU_PREP_ROOT (kept between runs by the workflows' actions/cache):
  <kind>-<day>/            e.g. parv-2026-12-17, rashifal-2026-12-16
    img/ or art/img/       the pictures, so the video reuses them (media.make_images skips existing files)
    prep.json              Kaggle kernel slug + the sha1 of every picture sent (a clip counts only for that picture)

CLI (daily workflows): python studio/gpu_prep.py rashifal 2026-12-16 --root DIR
                       python studio/gpu_prep.py parv --today 2026-12-13 --root DIR   (events 3 days ahead)"""
import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path

import gpu_clip
import gpu_pool
import limits

KINDS = ("rashifal", "parv")


def folder(kind, day, root=None):
    root = root or os.environ.get("GPU_PREP_ROOT")
    return Path(root) / f"{kind}-{day}" if root else None


EARLY_SECONDS = 3600       # an early job's notebook stops itself after this (Kaggle's run-time limit)


def slug(kind, day):
    return f"sanatan-{kind}-{day}"          # one Kaggle kernel per video and date; re-sending makes a new version


def sha(data):
    return hashlib.sha1(data).hexdigest()


def send(kind, day, jobs, size, where, user=None, push=None):
    """Push one Kaggle job for these clips and do not wait. jobs: [(name, picture bytes, prompt)].
    Never raises; writes where/prep.json and returns it."""
    where = Path(where)
    where.mkdir(parents=True, exist_ok=True)
    note = {"kind": kind, "day": day, "slug": slug(kind, day), "size": list(size),
            "pictures": {n: sha(b) for n, b, _ in jobs}, "sent_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    users = [user] if user else [u for u, _ in gpu_clip.accounts()]
    user = users[0] if users else None
    if not jobs:
        note["state"] = "no-pictures"
    elif not user:
        note["state"] = "no-credentials"
    else:
        # the same light settings as the videos' own Kaggle jobs, and only as many clips as finish within the hour,
        # so the notebook ends by itself instead of holding one of the 2 free GPU sessions
        w, h = gpu_pool.kaggle_size(size)
        fit = max(1, (EARLY_SECONDS - 330) // gpu_pool.kaggle_seconds(w, h))
        jobs = jobs[:fit]
        note["clips_sent"] = len(jobs)
        # the channel's own Kaggle account first, then the common one (gpu_clip.accounts); the note keeps which
        # one by its place in that list, never the username
        for n, who in enumerate(users):
            try:
                (push or gpu_clip.submit)(jobs, note["slug"], who, timeout=EARLY_SECONDS, width=w, height=h,
                                          frames=gpu_pool.KAGGLE_FRAMES, steps=gpu_pool.KAGGLE_STEPS)
                note["state"], note["account"] = "sent", n
                note.pop("error", None)
                break
            except Exception as exc:  # noqa: BLE001 — the video sends it itself tomorrow
                note["state"], note["error"] = "push-failed", str(exc)[:300]
    (where / "prep.json").write_text(json.dumps(note, indent=1))
    print(f"Early GPU job {kind} {day}: {note['state']} ({len(jobs)} pictures)", flush=True)
    return note


def reuse(kind, day, sub, dest, root=None):
    """Copy the early pictures (where/<sub>/*) into the video's own picture folder. Returns how many."""
    src = folder(kind, day, root)
    if not src or not (src / sub).is_dir():
        return 0
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in (src / sub).iterdir():
        if f.is_file() and not (dest / f.name).exists():
            shutil.copy2(f, dest / f.name)
            n += 1
    print(f"Early pictures for {kind} {day}: {n} reused", flush=True)
    return n


def collect(kind, day, jobs, out, deadline, root=None, user=None, status=None, fetch=None, sleep=time.sleep):
    """The clips of the early job, for the jobs whose picture is the one that was sent.
    None: there is no early job for these pictures (the caller sends its own). Otherwise a report shaped like
    gpu_pool.run's: {"state", "clips": {name: {"ok"}}, "by", "early": True}."""
    where = folder(kind, day, root)
    note_file = where / "prep.json" if where else None
    if not note_file or not note_file.exists():
        return None
    note = json.loads(note_file.read_text())
    if note.get("state") != "sent":
        return None
    same = {n for n, b, _ in jobs if note.get("pictures", {}).get(n) == sha(b)}
    if not same:
        print(f"Early GPU job {kind} {day}: its pictures are not today's; not used", flush=True)
        return None
    if not user:
        users = [u for u, _ in gpu_clip.accounts()]
        user = users[min(int(note.get("account", 0)), len(users) - 1)] if users else None
    if not user:
        return None
    status = status or gpu_clip.status
    fetch = fetch or gpu_clip.fetch
    handle = f"{user}/{note['slug']}"
    report = {"providers": ["kaggle"], "early": True, "sent_at": note.get("sent_at"), "by": {},
              "clips": {n: {"ok": False} for n, _, _ in jobs}}
    st = status(handle)
    if not st:                                    # Kaggle does not know it (deleted, never accepted)
        return None
    while not re.search(r"\b(complete|error|failed|cancel)", st) and time.monotonic() < deadline:
        sleep(45)
        st = status(handle) or st
    report["kaggle"] = {"status": gpu_clip.hide(st, user)}
    if "complete" not in st:
        report["state"] = "failed" if re.search(r"error|failed|cancel", st) else "not in time"
        print(f"Early GPU job {kind} {day}: {report['state']}", flush=True)
        return report
    try:
        got = fetch(handle, out, user) or {}
    except Exception as exc:  # noqa: BLE001
        report["state"], report["error"] = "fetch-failed", str(exc)[:200]
        return report
    out = Path(out)
    for n, _, _ in jobs:
        clip = out / f"{n}.mp4"
        if clip.exists() and n not in same:
            clip.unlink()                         # made from a different picture: it would jump at the hand-off
        elif clip.exists() and clip.stat().st_size > 2_000:
            report["clips"][n] = {"ok": True}
            report["by"][n] = "kaggle"
    report["state"], report["ok"] = "done", bool(report["by"])
    report["kaggle"].update({k: v for k, v in got.items() if k in ("gpu", "load_seconds", "total_seconds")})
    print(f"Early GPU job {kind} {day}: {len(report['by'])} of {len(jobs)} clips", flush=True)
    limits.note("kaggle", "ok", f"{len(report['by'])} of {len(jobs)} clips (sent early)")
    return report


def prepare_rashifal(day, root):
    import rashifal_art
    from independent import rashifal_order
    where = folder("rashifal", day, root)
    art, new = rashifal_art.daily(where, day)               # where/art/img
    jobs = rashifal_art.clip_jobs(art, rashifal_order(day))
    print(f"Rashifal {day}: {new} of 12 new pictures made early", flush=True)
    return send("rashifal", day, jobs, (576, 576), where)


def prepare_parv(today, root, days_ahead=3):
    """The festival video made tomorrow (2 days ahead then) is 3 days ahead today."""
    from datetime import date, timedelta
    import festival_video
    import festivals
    evs = festivals.due(date.fromisoformat(today), days_ahead)
    day = (date.fromisoformat(today) + timedelta(days=days_ahead)).isoformat()
    if not evs:
        print(f"No festival video on {day}: nothing to send early", flush=True)
        return None, day
    evs.sort(key=lambda e: festivals.KIND_ORDER[e["kind"]])
    return festival_video.prepare(evs, folder("parv", day, root), day), day


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=KINDS)
    ap.add_argument("day", nargs="?", help="rashifal: the Rashifal's date")
    ap.add_argument("--today", help="parv: today's date in India")
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    if a.kind == "rashifal":
        print(json.dumps(prepare_rashifal(a.day, a.root), indent=1))
    else:
        note, d = prepare_parv(a.today, a.root)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                fh.write(f"day={d}\nsent={'true' if note and note.get('state') == 'sent' else 'false'}\n")
        print(json.dumps(note, indent=1))
