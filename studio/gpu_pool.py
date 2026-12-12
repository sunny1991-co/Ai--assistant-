"""Owner: "free GPU dene walon se alag-alag lekar kaam baant do". Clip jobs are split between every free GPU
provider that is set up (Hugging Face ZeroGPU, Kaggle), run at the same time, each with the same deadline.
Jobs a provider could not make are moved to another provider while there is time. Never raises."""
import threading
import time

import gpu_clip
import hf_clip


def providers():
    """(name, run(jobs, out, deadline)) for each provider with credentials, fastest first."""
    found = []
    if hf_clip.available():
        found.append(("huggingface", hf_clip.run))
    if gpu_clip.credentials():
        found.append(("kaggle", lambda jobs, out, deadline: gpu_clip.run(
            jobs, f"sanatan-pool-{int(time.time())}", out, deadline, width=832, height=480)))
    return found


def run(jobs, out, deadline, found=None):
    found = providers() if found is None else found
    report = {"providers": [n for n, _ in found], "clips": {}, "by": {}}
    if not found or not jobs:
        report["state"] = "no-credentials" if not found else "no-jobs"
        return report
    shares = {n: jobs[k::len(found)] for k, (n, _) in enumerate(found)}
    results = {}

    def go(name, fn, share):
        try:
            results[name] = fn(share, out, deadline) or {}
        except Exception as exc:  # noqa: BLE001
            results[name] = {"ok": False, "error": type(exc).__name__}
    threads = [threading.Thread(target=go, args=(n, fn, shares[n]), daemon=True) for n, fn in found if shares[n]]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=max(0.0, deadline - time.monotonic()))
    made = set()
    for n, r in results.items():
        for name, c in (r.get("clips") or {}).items():
            if c.get("ok"):
                made.add(name)
                report["by"][name] = n
        report[n] = {k: v for k, v in r.items() if k != "clips"}
    # what one provider could not make goes to the others, while time is left
    left = [j for j in jobs if j[0] not in made]
    for n, fn in found:
        if not left or time.monotonic() > deadline - 90:
            break
        try:
            r = fn(left, out, deadline) or {}
        except Exception:  # noqa: BLE001
            continue
        for name, c in (r.get("clips") or {}).items():
            if c.get("ok"):
                made.add(name)
                report["by"][name] = n
        left = [j for j in left if j[0] not in made]
    report["clips"] = {j[0]: {"ok": j[0] in made} for j in jobs}
    report["ok"], report["state"] = bool(made), "done"
    return report
