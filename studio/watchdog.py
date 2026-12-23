"""Hourly watchdog (.github/workflows/watchdog.yml). Owner: "subha se na rashifal ki video bani na sach samjho ki".

GitHub often starts scheduled runs hours late or drops them. Every hour this:
  1. starts a run GitHub skipped:
     - tomorrow's Rashifal, from 17:15 IST, when no run for it started (a deferred "Pandit later" run is left to the
       next cron until 20:45 IST; after that, and until 09:00 IST of the day itself, a missing one is started again);
     - today's Sach Samjho topic, from 19:00 IST, when khoj-daily did not run today;
     - the festival check, from 08:30 IST, when festival-videos did not run today;
  2. collects today's free-limit notes (studio/limits.py) from the video runs into studio/status/limits.json,
     which the app shows as "आज की free limit".
Never starts the same thing twice while one is running, and gives up on the Rashifal after MAX_RASHIFAL_RUNS."""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import gpu_budget
import limits

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UTC = dt.timezone.utc
STATUS = Path(__file__).resolve().parent / "status" / "limits.json"
WATCHED = ("independent-studios.yml", "khoj-video.yml", "festival-videos.yml", "kahani-episode.yml", "modal-gpu-test.yml",
           "kahani-series.yml", "daily-katha.yml")
ACTIVE = ("queued", "in_progress", "waiting", "requested", "pending")
MAX_RASHIFAL_RUNS = 4
DAILY_RASHIFAL = False        # owner, 24 Dec: one sign for a whole week took its place
RASHIFAL_FROM, RASHIFAL_LAST, MORNING_UNTIL = dt.time(17, 15), dt.time(20, 45), dt.time(9, 0)
KHOJ_FROM, FESTIVAL_FROM = dt.time(19, 0), dt.time(8, 30)


def api(method, path, body=None):
    """GitHub REST with the workflow's token. Returns the JSON reply ({} for an empty one)."""
    repo = os.environ["GITHUB_REPOSITORY"]
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read()
    return json.loads(text) if text else {}


def when(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def runs(get, workflow, since):
    q = urllib.parse.quote(">=" + since.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return get("GET", f"/actions/workflows/{workflow}/runs?per_page=50&created={q}").get("workflow_runs", [])


def rashifal_day(now):
    """The date whose Rashifal should exist by now, or None outside the watch hours."""
    t = now.astimezone(IST)
    if t.time() >= RASHIFAL_FROM:
        return t.date() + dt.timedelta(days=1)
    if t.time() < MORNING_UNTIL:
        return t.date()
    return None


def rashifal_action(now, day, made, rashifal_runs):
    """made: the release (or the app's delete marker) exists. rashifal_runs: this date's runs since the evening
    before. Returns the reason to start one now, or None."""
    if day is None or made:
        return None
    if any(r.get("status") in ACTIVE for r in rashifal_runs):
        return None
    if not rashifal_runs:
        return "GitHub ने राशिफल का रन शुरू नहीं किया"
    if len(rashifal_runs) >= MAX_RASHIFAL_RUNS:
        return None
    t = now.astimezone(IST)
    late = t.time() >= RASHIFAL_LAST or t.date() == day
    last = max(when(r["updated_at"]) for r in rashifal_runs)
    if late and now - last >= dt.timedelta(minutes=30):
        return "पिछला रन वीडियो नहीं बना पाया"
    return None


def daily_action(now, start_from, today_runs, what):
    """A workflow that should have run once today by `start_from` IST."""
    if now.astimezone(IST).time() < start_from or today_runs:
        return None
    return f"GitHub ने आज का {what} रन शुरू नहीं किया"


def is_rashifal(run, day):
    title = run.get("display_title") or run.get("name") or ""
    return "राशिफल" in title and (day.isoformat() in title or run.get("event") == "schedule")


def made(get, day):
    name = f"sanatan: दैनिक राशिफल {day.isoformat()}"
    if any(r.get("name") == name and not r.get("draft") for r in get("GET", "/releases?per_page=50")):
        return True
    try:
        get("GET", f"/git/refs/tags/deleted-rashifal-{day.isoformat()}")
        return True
    except urllib.error.HTTPError:
        return False


def start_missing(get, now):
    """Starts what GitHub skipped. Returns [{"at", "did", "why"}]."""
    done = []
    midnight = dt.datetime.combine(now.astimezone(IST).date(), dt.time(0), IST)

    def start(workflow, inputs, did, why):
        get("POST", f"/actions/workflows/{workflow}/dispatches", {"ref": "main", "inputs": inputs})
        done.append({"at": now.astimezone(IST).isoformat(timespec="minutes"), "did": did, "why": why})
        print(f"watchdog: started {did} — {why}", flush=True)

    day = rashifal_day(now) if DAILY_RASHIFAL else None
    if day is not None:
        since = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(10, 0), UTC)
        mine = [r for r in runs(get, "independent-studios.yml", since) if is_rashifal(r, day)]
        why = rashifal_action(now, day, made(get, day), mine)
        if why:
            start("independent-studios.yml", {"channel": "sanatan", "topic": f"दैनिक राशिफल {day.isoformat()}",
                                               "which": "short"}, f"राशिफल {day.isoformat()}", why)
    why = daily_action(now, KHOJ_FROM, runs(get, "khoj-daily.yml", midnight), "सच समझो")
    if why:
        start("khoj-daily.yml", {"make": "true"}, "सच समझो (आज का विषय)", why)
    why = daily_action(now, FESTIVAL_FROM, runs(get, "festival-videos.yml", midnight), "पर्व")
    if why:
        later = (now.astimezone(IST).date() + dt.timedelta(days=2)).isoformat()
        start("festival-videos.yml", {"date": later}, f"पर्व {later}", why)
    return done


def collect(get, now, hours=30, most=15, spends=None):
    """The newest free-limit note of each service from the video runs of the last `hours`. Paid GPU costs
    ("modal=spent ₹12.30 410s") are added to `spends` as (run id, rupees, "time#n")."""
    since = now - dt.timedelta(hours=hours)
    found = []
    for wf in WATCHED:
        try:
            found += runs(get, wf, since)
        except urllib.error.HTTPError:
            continue                       # a workflow file that does not exist on main
    found.sort(key=lambda r: r["created_at"], reverse=True)
    latest = {}
    for run in found[:most]:
        for job in get("GET", f"/actions/runs/{run['id']}/jobs?per_page=20").get("jobs", []):
            at = job.get("completed_at") or job.get("started_at") or run["updated_at"]
            for k, a in enumerate(get("GET", f"/check-runs/{job['id']}/annotations?per_page=50")):
                note = limits.parse(a.get("message")) if a.get("title") == limits.TITLE else None
                if note and note[1] == "spent" and spends is not None:
                    try:
                        spends.append((run["id"], float(note[2].split()[0].lstrip("₹")), f"{at}#{job['id']}-{k}"))
                    except (ValueError, IndexError):
                        pass
                if note and (note[0] not in latest or at > latest[note[0]]["at"]):
                    latest[note[0]] = {"state": note[1], "detail": note[2], "at": at, "run": run["id"],
                                       "video": run.get("display_title") or run.get("name") or ""}
    return latest


def write(now, services, started, path=STATUS):
    """Writes the status file; returns True when something besides the time changed."""
    old = {}
    try:
        old = json.loads(path.read_text())
    except (OSError, ValueError):
        pass
    today = now.astimezone(IST).date().isoformat()
    log = [x for x in old.get("watchdog", []) if str(x.get("at", "")).startswith(today)] + started
    new = {"services": services or old.get("services", {}), "watchdog": log}
    if {k: old.get(k) for k in new} == new:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"updated": now.astimezone(IST).isoformat(timespec="minutes"), **new},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True


def main(get=api, now=None):
    now = now or dt.datetime.now(UTC)
    try:
        started = start_missing(get, now)
    except urllib.error.HTTPError as exc:
        print(f"watchdog: could not start runs ({exc.code})", flush=True)
        started = []
    spends = []
    services = collect(get, now, spends=spends)
    changed = write(now, services, started)
    ledger = gpu_budget.add_spends(gpu_budget._read(gpu_budget.LEDGER), spends, now)
    if ledger != gpu_budget._read(gpu_budget.LEDGER):
        gpu_budget.LEDGER.parent.mkdir(parents=True, exist_ok=True)
        gpu_budget.LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"watchdog: paid GPU this month ₹{ledger['spent_inr']:.2f}", flush=True)
    states = ", ".join(f"{k}={v['state']}" for k, v in services.items()) or "none yet"
    print(f"watchdog: {len(started)} started, limits {states}, file {'changed' if changed else 'same'}", flush=True)


if __name__ == "__main__":
    main()
    sys.exit(0)
