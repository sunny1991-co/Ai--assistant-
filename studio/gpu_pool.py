"""Owner: "jo bhi free mein GPU mil rahe hain, sabko unki limit aur time ke hisaab se kaam do".

Every free GPU provider that is set up gets a share of the clip jobs, sized by its free limit (how many clips it
may make) and its speed (time to start + time per clip), so all of them finish as early as possible. They run at
the same time with one deadline; a share that cannot finish before the deadline is not given at all. Jobs a
provider could not make are moved to another one while there is time. Never raises.

Providers (each only when its credentials exist):
  huggingface  ZeroGPU Space, 5 free GPU minutes a day, fast start, ~1 min a clip
  modal        free monthly credits, L4 GPU, a few minutes to start, at most modal_clip.MAX_CLIPS a run
  kaggle       free weekly GPU hours, slow start (~8 min: queue + model load), ~3.5 min a clip
Cloudflare's free Workers AI makes the pictures and writes the script (see kahani.py); it has no video model."""
import threading
import time

import gpu_clip
import hf_clip
import modal_clip


def provider(name, run, start, per_clip, limit):
    """start / per_clip: estimated seconds; limit: most clips its free allowance covers in this run."""
    return {"name": name, "run": run, "start": start, "per_clip": per_clip, "limit": limit}


def providers():
    found = []
    if hf_clip.available():
        cap = hf_clip.capacity()
        if cap:
            found.append(provider("huggingface", hf_clip.run, 30, 70, cap))
    if modal_clip.available():
        found.append(provider("modal", modal_clip.run, 6 * 60, 100, modal_clip.MAX_CLIPS))
    if gpu_clip.credentials():
        found.append(provider("kaggle", lambda jobs, out, deadline: gpu_clip.run(
            jobs, f"sanatan-pool-{int(time.time())}", out, deadline, width=832, height=480), 8 * 60, 210, 8))
    # Kaggle measured 12 Dec: T4, model load 326 s, one clip 200 s, ~10 min in all
    return found


def share(jobs, found, seconds):
    """Give each job, in order, to the provider that would finish it earliest, within its limit and the time."""
    given = {p["name"]: [] for p in found}
    for job in jobs:
        best = None
        for p in found:
            n = len(given[p["name"]])
            finish = p["start"] + (n + 1) * p["per_clip"]
            if n < p["limit"] and finish <= seconds and (best is None or finish < best[0]):
                best = (finish, p["name"])
        if best:
            given[best[1]].append(job)
    return given


def run(jobs, out, deadline, found=None):
    found = providers() if found is None else found
    report = {"providers": [p["name"] for p in found], "clips": {}, "by": {}}
    if not found or not jobs:
        report["state"] = "no-credentials" if not found else "no-jobs"
        return report
    given = share(jobs, found, deadline - time.monotonic())
    report["shares"] = {n: [j[0] for j in js] for n, js in given.items()}
    results = {}

    def go(p, part):
        try:
            results[p["name"]] = p["run"](part, out, deadline) or {}
        except Exception as exc:  # noqa: BLE001
            results[p["name"]] = {"ok": False, "error": type(exc).__name__}
    threads = [threading.Thread(target=go, args=(p, given[p["name"]]), daemon=True) for p in found if given[p["name"]]]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=max(0.0, deadline - time.monotonic()))
    made = set()

    def take(name, r):
        for clip, c in (r.get("clips") or {}).items():
            if c.get("ok"):
                made.add(clip)
                report["by"][clip] = name
    for name, r in list(results.items()):
        take(name, r)
        report[name] = {k: v for k, v in r.items() if k != "clips"}
    # what one provider could not make goes to the fastest others, while time is left
    left = [j for j in jobs if j[0] not in made]
    for p in sorted(found, key=lambda p: p["start"] + p["per_clip"]):
        remaining = deadline - time.monotonic()
        if not left or remaining < p["start"] + p["per_clip"]:
            continue
        part = left[:max(0, p["limit"] - len(given[p["name"]]))]
        if not part:
            continue
        try:
            take(p["name"], p["run"](part, out, deadline) or {})
        except Exception:  # noqa: BLE001
            continue
        left = [j for j in left if j[0] not in made]
    report["clips"] = {j[0]: {"ok": j[0] in made} for j in jobs}
    report["ok"], report["state"] = bool(made), "done"
    return report
