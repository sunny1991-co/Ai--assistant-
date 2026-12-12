"""Real-motion clips from Hugging Face's free ZeroGPU (owner: "free GPU provider ho to unhe bhi add karo").

The same guards as hf_zerogpu_benchmark.py: only a free personal account (never paid compute), only while the
verified free GPU quota covers a clip, only the known Wan 2.2 Space endpoint. Each clip is 4 seconds while the quota easily covers it, else 3. Never raises:
run() returns a report, so a video is never late or broken because of this."""
import os
import tempfile
import time
from pathlib import Path

import hf_zerogpu_benchmark as hf

SECONDS = 3.0
LONG, LONG_NEEDS = 4.0, 200   # a 4 s clip when at least 200 free GPU seconds are left today
NEGATIVE = "flicker, blur, distorted face, extra fingers, deformed hands, text, watermark, cartoon"


def available():
    return bool(os.environ.get("HF_TOKEN"))


def capacity():
    """How many clips today's free GPU seconds still cover (about 90 GPU seconds each); 0 when unknown."""
    try:
        from huggingface_hub import HfApi
        quota = HfApi(token=os.environ["HF_TOKEN"]).get_zero_gpu_quota()
        return 0 if quota.overquota_used else max(0, int(quota.remaining // 90))
    except Exception:  # noqa: BLE001
        return 0


def run(jobs, out, deadline):
    """jobs: [(name, image bytes, prompt)] -> <out>/<name>.mp4 for each clip made before `deadline`
    (time.monotonic()). Stops at the first guard that fails."""
    token = os.environ.get("HF_TOKEN")
    if not token:
        return {"ok": False, "state": "no-credentials", "clips": {}}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"provider": "huggingface-zerogpu", "space": hf.SPACE, "clips": {}}
    try:
        from gradio_client import Client, handle_file
        from huggingface_hub import HfApi
        api = HfApi(token=token)
        hf.ensure_free_user(api.whoami())
        client = Client(hf.SPACE, token=token, verbose=False)
        hf.ensure_schema(client.view_api(print_info=False, return_format="dict"))
    except Exception as exc:  # noqa: BLE001 — only our own guard messages are kept
        return dict(report, ok=False, state="not-ready", error=str(exc)[:120] if isinstance(exc, RuntimeError) else type(exc).__name__)
    for name, data, prompt in jobs:
        if time.monotonic() > deadline - 60:
            report["clips"][name] = {"ok": False, "error": "no time left"}
            continue
        try:
            quota = api.get_zero_gpu_quota()
            hf.ensure_quota(quota)
        except Exception:  # noqa: BLE001
            report["clips"][name] = {"ok": False, "error": "free GPU quota used up"}
            break
        # a longer clip (more real motion) only while the free quota easily covers it
        seconds = LONG if quota.remaining >= LONG_NEEDS else SECONDS
        t0 = time.monotonic()
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(data)
        try:
            def make(sec):
                job = client.submit(handle_file(f.name), prompt, 4, NEGATIVE, sec, 1.0, 1.0, 42, False,
                                    api_name=hf.ENDPOINT)
                return job.result(timeout=max(30, min(240, deadline - time.monotonic())))
            try:
                result = make(seconds)
            except Exception:  # noqa: BLE001 — the Space may not take 4 s: once more at the known 3 s
                if seconds == SECONDS or time.monotonic() > deadline - 60:
                    raise
                hf.ensure_quota(api.get_zero_gpu_quota())   # still free quota, or no second request
                seconds = SECONDS
                result = make(seconds)
            video = result[0].get("video") if isinstance(result[0], dict) else result[0]
            Path(video).replace(out / f"{name}.mp4") if Path(video).is_file() else None
            ok = (out / f"{name}.mp4").exists()
            report["clips"][name] = {"ok": ok, "seconds": round(time.monotonic() - t0), "clip_seconds": seconds}
        except Exception as exc:  # noqa: BLE001
            report["clips"][name] = {"ok": False, "error": type(exc).__name__}
        finally:
            os.unlink(f.name)
    report["ok"] = any(c.get("ok") for c in report["clips"].values())
    report["state"] = "done"
    return report
