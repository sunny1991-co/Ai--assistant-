"""Owner: "jo bhi free mein GPU mil rahe hain, sabko unki limit aur time ke hisaab se kaam do".

Every free GPU provider that is set up gets a share of the clip jobs, sized by its free limit (how many clips it
may make) and its speed (time to start + time per clip), so all of them finish as early as possible. They run at
the same time with one deadline; a share that cannot finish before the deadline is not given at all. Jobs a
provider could not make are moved to another one while there is time. Never raises.

Providers (each only when its credentials exist):
  huggingface  ZeroGPU Space, 5 free GPU minutes a day per account, fast start, ~1 min a clip, ~7 clips
  kaggle       free weekly GPU hours, slow start (~8 min: queue + model load), ~7 min a light clip (see below)
Modal was removed 12 Dec: its free tier refuses GPUs until a card is added (owner: "abhi card nahi").
Cloudflare's free Workers AI makes the pictures and writes the script (see kahani.py); it has no video model."""
import threading
import time

import gpu_budget
import gpu_clip
import hf_clip
import limits
import modal_clip


def provider(name, run, start, per_clip, limit):
    """start / per_clip: estimated seconds; limit: most clips its free allowance covers in this run."""
    return {"name": name, "run": run, "start": start, "per_clip": per_clip, "limit": limit}


SKIPPED = {}     # provider -> why it is not used in this run (shown in the log and in quality.json)


def providers(size=(832, 480), only=None):
    """size: the Kaggle clip's width and height (the Space follows the picture's own shape).
    only: the providers this video may use (owner: Rashifal on Kaggle, Hugging Face kept for the stories)."""
    found = []
    SKIPPED.clear()
    if only and "huggingface" not in only:
        SKIPPED["huggingface"] = "not used for this video"
    elif not hf_clip.available():
        SKIPPED["huggingface"] = "no HF_TOKEN"
    else:
        cap = hf_clip.capacity()
        if cap:
            found.append(provider("huggingface", hf_clip.run, 30, 70, cap))
        else:
            SKIPPED["huggingface"] = "today's free GPU minutes are used up (quota resets 24 h after first use)"
            limits.note("huggingface", "used-up", "free GPU minutes used up")
    if only and "kaggle" not in only:
        SKIPPED["kaggle"] = "not used for this video"
    elif not gpu_clip.credentials():
        SKIPPED["kaggle"] = "no Kaggle credentials"
    else:
        w, h = kaggle_size(size)
        found.append(provider("kaggle", lambda jobs, out, deadline: gpu_clip.run(
            jobs, f"sanatan-pool-{int(time.time())}", out, deadline, width=w, height=h,
            frames=KAGGLE_FRAMES, steps=KAGGLE_STEPS), 8 * 60, kaggle_seconds(w, h), 8))
    if not only or "modal" not in only:        # paid: only where a video asks for it by name
        SKIPPED["modal"] = "not used for this video (paid GPU only for Shorts)"
    elif not modal_clip.available():
        SKIPPED["modal"] = "no Modal token"
    else:
        rupees, why = gpu_budget.allowance()
        if rupees <= 0:
            SKIPPED["modal"] = why
        else:
            w, h = kaggle_size(size)
            paid = provider("modal", lambda jobs, out, deadline: modal_clip.run(
                jobs, out, deadline, width=w, height=h, frames=KAGGLE_FRAMES, steps=KAGGLE_STEPS,
                allowance=(rupees, why)), modal_clip.START_SECONDS, modal_clip.CLIP_SECONDS, PAID_JOBS)
            paid["paid"] = True
            found.append(paid)
    return found


# Owner (15 Dec): free first; the paid GPU only for the clip that matters most (the Short's hook, the first job),
# and only when the free GPUs did not make it. The last PAID_WINDOW seconds of the wait are kept for that.
PAID_JOBS = 1
PAID_WINDOW = 12 * 60


# Kaggle measured 12 Dec on the free T4: model load 326 s, one clip of 320x576, 25 frames, 16 steps = 200 s.
# Until 15 Dec the videos asked for 832x480, 49 frames, 30 steps: ~8x the work, ~25 min a clip, so no clip was ever
# back in time. Now: the tested 16 steps, 41 frames, and at most 640 px on the long side (upscaled in the render).
KAGGLE_FRAMES, KAGGLE_STEPS, KAGGLE_LONG_SIDE = 41, 16, 640


def kaggle_size(size):
    """The clip size Kaggle makes: the video's shape, at most KAGGLE_LONG_SIDE, both sides a multiple of 32."""
    w, h = size
    scale = min(1.0, KAGGLE_LONG_SIDE / max(w, h))
    return max(32, int(w * scale) // 32 * 32), max(32, int(h * scale) // 32 * 32)


def kaggle_seconds(w, h, frames=KAGGLE_FRAMES, steps=KAGGLE_STEPS):
    """Estimated seconds for one clip, scaled from the measured 200 s (work grows with pixels x frames x steps)."""
    return round(200 * (w * h * frames * steps) / (320 * 576 * 25 * 16))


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
    report = {"providers": [p["name"] for p in found], "clips": {}, "by": {}, "skipped": dict(SKIPPED)}
    for name, why in SKIPPED.items():
        print(f"GPU {name}: not used — {why}", flush=True)
    if not found or not jobs:
        report["state"] = "no-credentials" if not found else "no-jobs"
        return report
    paid = [p for p in found if p.get("paid")]
    free = [p for p in found if not p.get("paid")]
    free_deadline = deadline - PAID_WINDOW if paid else deadline
    made = set()

    def take(name, r):
        for clip, c in (r.get("clips") or {}).items():
            if c.get("ok"):
                made.add(clip)
                report["by"][clip] = name

    if free:
        given = share(jobs, free, free_deadline - time.monotonic())
        report["shares"] = {n: [j[0] for j in js] for n, js in given.items()}
        results = {}

        def go(p, part):
            try:
                results[p["name"]] = p["run"](part, out, free_deadline) or {}
            except Exception as exc:  # noqa: BLE001
                results[p["name"]] = {"ok": False, "error": type(exc).__name__}
        threads = [threading.Thread(target=go, args=(p, given[p["name"]]), daemon=True) for p in free if given[p["name"]]]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=max(0.0, free_deadline - time.monotonic()))
        broken = set()
        for name, r in list(results.items()):
            take(name, r)
            report[name] = {k: v for k, v in r.items() if k != "clips"}
            if r.get("state") in ("push-failed", "no-credentials") or (r.get("error") and not r.get("clips")):
                broken.add(name)          # refused outright: asking again in the same run only fails again
            print(f"GPU {name}: {sum(1 for c in (r.get('clips') or {}).values() if c.get('ok'))} clips"
                  + (f" — {r.get('state')}: {r.get('error')}" if not r.get("ok") else ""), flush=True)
        # what one provider could not make goes to the fastest others, while time is left
        left = [j for j in jobs if j[0] not in made]
        for p in sorted(free, key=lambda p: p["start"] + p["per_clip"]):
            remaining = free_deadline - time.monotonic()
            if not left or p["name"] in broken or remaining < p["start"] + p["per_clip"]:
                continue
            part = left[:max(0, p["limit"] - len(given[p["name"]]))]
            if not part:
                continue
            try:
                take(p["name"], p["run"](part, out, free_deadline) or {})
            except Exception:  # noqa: BLE001
                continue
            left = [j for j in left if j[0] not in made]
    for p in paid:                        # the free GPUs could not make the most important clip: pay for it
        want = [j for j in jobs[:PAID_JOBS] if j[0] not in made]
        if not want:
            print(f"GPU {p['name']}: not needed — the free GPUs made the main clip", flush=True)
            break
        try:
            r = p["run"](want, out, deadline) or {}
        except Exception as exc:  # noqa: BLE001
            r = {"ok": False, "error": type(exc).__name__}
        take(p["name"], r)
        report[p["name"]] = {k: v for k, v in r.items() if k != "clips"}
        print(f"GPU {p['name']} (paid): {sum(1 for c in (r.get('clips') or {}).values() if c.get('ok'))} clips"
              + (f", ₹{r['rupees']}" if "rupees" in r else "") + (f" — {r.get('state')}: {r.get('error')}" if not r.get("ok") else ""),
              flush=True)
    report["clips"] = {j[0]: {"ok": j[0] in made} for j in jobs}
    report["ok"], report["state"] = bool(made), "done"
    return report
