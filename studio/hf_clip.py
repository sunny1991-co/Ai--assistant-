"""Real-motion clips from Hugging Face's free ZeroGPU (owner: "free GPU provider ho to unhe bhi add karo").

The same guards as hf_zerogpu_benchmark.py: only a free personal account (never paid compute), only while the
verified free GPU quota covers a clip, only the known Wan 2.2 Space endpoint. Never raises: run() returns a report, so
a video is never late or broken because of this.

23 Dec (owner: "unki free limit khatm na ho"), measured on the real accounts: a 3 s clip of 480x832 at 6 steps is
reserved as 39 GPU seconds and really used 27-35, not the 90 assumed before. So an account's 300 free seconds a day make
about 7 clips instead of 3. A run uses its channel's own account first and then at most COMMON_SHARE of the common one,
so the three channels can never empty it for each other."""
import os
import shutil
import tempfile
import time
from pathlib import Path

import hf_zerogpu_benchmark as hf

SECONDS, STEPS = 3.0, 6
CLIP_NEEDS = 40               # GPU seconds the Space reserves for one such clip: need(SECONDS, STEPS)
KEEP = 5                      # never plan an account down to its last second
COMMON_SHARE = 100            # most GPU seconds one run takes from the common account when the channel has its own
NEGATIVE = "flicker, blur, distorted face, extra fingers, deformed hands, extra limbs, morphing, text, watermark"


def tokens():
    """The channel's own free account first (HF_TOKEN_CHANNEL, from the family member who works on that channel),
    then the common one (HF_TOKEN). Owner, 15 Dec: one account per channel, never a rotation through more."""
    found = []
    for name in ("HF_TOKEN_CHANNEL", "HF_TOKEN"):
        t = os.environ.get(name, "")
        if t and t not in found:
            found.append(t)
    return found


def available():
    return bool(tokens())


def need(seconds=SECONDS, steps=STEPS, w=480, h=832):
    """GPU seconds the Space reserves for a clip (its own published formula)."""
    return 10 + steps * 15 * ((1 + round(seconds * 16)) * w * h / (81 * 832 * 624)) ** 1.5


def left(token):
    """How many clips this account's free GPU seconds still cover today; 0 when unknown."""
    try:
        from huggingface_hub import HfApi
        quota = HfApi(token=token).get_zero_gpu_quota()
        return 0 if quota.overquota_used else max(0, int((quota.remaining - KEEP) // CLIP_NEEDS))
    except Exception:  # noqa: BLE001
        return 0


def plan():
    """[(account, clips it may make in this run)]: the channel's own account, then its share of the common one."""
    found = tokens()
    return [(t, min(left(t), COMMON_SHARE // CLIP_NEEDS) if n else left(t)) for n, t in enumerate(found)]


def capacity():
    """How many clips this run may make on the free GPU seconds left today; 0 when unknown."""
    return sum(n for _, n in plan())


def run(jobs, out, deadline):
    """jobs: [(name, image bytes, prompt)] -> <out>/<name>.mp4 for each clip made before `deadline`
    (time.monotonic()). What one account cannot make goes to the next in plan()."""
    accounts = plan()
    if not accounts:
        return {"ok": False, "state": "no-credentials", "clips": {}}
    report = {"provider": "huggingface-zerogpu", "space": hf.SPACE, "clips": {}}
    for account, most in accounts:
        todo = [j for j in jobs if not report["clips"].get(j[0], {}).get("ok")]
        if not todo:
            break
        if most:
            got = _run(account, todo[:most], out, deadline)
            report["clips"].update(got["clips"])
            report.update({k: got[k] for k in ("error",) if k in got})
    for name, _, _ in jobs:
        report["clips"].setdefault(name, {"ok": False, "error": "free GPU quota used up"})
    report["ok"] = any(c.get("ok") for c in report["clips"].values())
    report["state"] = "done" if report["ok"] or "error" not in report else "not-ready"
    return report


def _run(key, jobs, out, deadline):
    """The clips of one free account. Stops at the first guard that fails."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"provider": "huggingface-zerogpu", "space": hf.SPACE, "clips": {}}
    try:
        from gradio_client import Client, handle_file
        from huggingface_hub import HfApi
        api = HfApi(token=key)
        hf.ensure_free_user(api.whoami())
        client = Client(hf.SPACE, token=key, verbose=False)
        hf.ensure_schema(client.view_api(print_info=False, return_format="dict"))
    except Exception as exc:  # noqa: BLE001 — only our own guard messages are kept
        return dict(report, ok=False, state="not-ready", error=str(exc)[:120] if isinstance(exc, RuntimeError) else type(exc).__name__)
    failed = 0
    for name, data, prompt in jobs:
        if time.monotonic() > deadline - 60:
            report["clips"][name] = {"ok": False, "error": "no time left"}
            continue
        try:
            quota = api.get_zero_gpu_quota()
            if quota.base <= 0 or quota.overquota_used or quota.remaining < CLIP_NEEDS + KEEP:
                raise RuntimeError("Insufficient verified free GPU quota; no GPU request")
        except Exception:  # noqa: BLE001
            report["clips"][name] = {"ok": False, "error": "free GPU quota used up"}
            break
        t0 = time.monotonic()
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(data)
        try:
            result = client.submit(handle_file(f.name), prompt, STEPS, NEGATIVE, SECONDS, 1.0, 1.0, 42, False,
                                   api_name=hf.ENDPOINT).result(timeout=max(30, min(240, deadline - time.monotonic())))
            video = result[0].get("video") if isinstance(result[0], dict) else result[0]
            shutil.copyfile(video, out / f"{name}.mp4")
            report["clips"][name] = {"ok": True, "seconds": round(time.monotonic() - t0), "clip_seconds": SECONDS}
        except Exception as exc:  # noqa: BLE001
            why = str(exc).replace(key, "***").replace("\n", " ")[:260]
            report["clips"][name] = {"ok": False, "error": type(exc).__name__, "why": why, "seconds": round(time.monotonic() - t0)}
            failed += 1
        else:
            failed = 0
        finally:
            os.unlink(f.name)
        if failed >= 2:            # the Space itself is not well: do not burn the day's free seconds on it
            break
    return report
