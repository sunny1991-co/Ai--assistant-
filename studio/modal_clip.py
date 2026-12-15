"""Paid real-motion clips on Modal (owner, 15 Dec: Modal chosen for the paid GPU, ₹1,000 a month in all).

The same Wan2.2 TI2V-5B program as the Kaggle kernel (gpu_clip.KERNEL, Apache-2.0 model) and the same light settings
(gpu_pool.KAGGLE_FRAMES / KAGGLE_STEPS, at most 640 px), run as one Modal function on an L4 GPU. The model stays in a
Modal Volume, so only the first run downloads it.

Money guard (studio/gpu_budget.py): used only with MODAL_TOKEN_ID / MODAL_TOKEN_SECRET, the owner's approval for this
month in the app, and a price set in GitHub Variables; it gets only as many clips as today's share pays for, the
function cannot run longer than that money (Modal's own timeout), one GPU at a time, and every run notes its cost.
Never raises: run() returns a report, so a video is never late or broken because of this.
SDK calls checked against the modal 1.7.0 package (App.function gpu/timeout/volumes/max_containers/serialized,
Volume.from_name, Image.debian_slim/apt_install/pip_install/env, spawn/get)."""
import os
import sys
import time
from pathlib import Path

import gpu_budget
import gpu_clip

GPU = os.environ.get("MODAL_GPU", "L4")
START_SECONDS = 150            # container start + model load from the Volume (the very first run also downloads it)
CLIP_SECONDS = 120             # one light clip on an L4, estimated until measured (report["seconds"])


def available():
    # a token copied on a phone often carries spaces, or the whole "modal token set --token-id ak-… …" line
    for k, want in (("MODAL_TOKEN_ID", "ak-"), ("MODAL_TOKEN_SECRET", "as-")):
        v = os.environ.get(k, "")
        if v:
            os.environ[k] = next((w for w in v.split() if w.startswith(want)), v.strip())
    return bool(os.environ.get("MODAL_TOKEN_ID") and os.environ.get("MODAL_TOKEN_SECRET"))


def program(jobs, width, height, frames, steps):
    """The Kaggle kernel source, writing to /tmp/out and keeping the model in the volume."""
    src = gpu_clip.kernel_source(jobs, width=width, height=height, frames=frames, steps=steps)
    return src.replace('pathlib.Path("/kaggle/working")', 'pathlib.Path("/tmp/out")')


def _make_app(timeout):
    import modal
    image = (modal.Image.debian_slim(python_version=f"{sys.version_info[0]}.{sys.version_info[1]}")
             .apt_install("ffmpeg")
             .pip_install("torch", "diffusers>=0.35", "transformers>=4.51", "accelerate", "ftfy", "imageio",
                          "imageio-ffmpeg", "sentencepiece", "pillow")
             .env({"HF_HOME": "/cache/hf"}))
    cache = modal.Volume.from_name("sanatan-wan-cache", create_if_missing=True)
    app = modal.App("sanatan-clips")

    @app.function(image=image, gpu=GPU, timeout=int(timeout), volumes={"/cache": cache}, max_containers=1,
                  serialized=True)
    def make(src):
        import pathlib
        out = pathlib.Path("/tmp/out")
        out.mkdir(parents=True, exist_ok=True)
        exec(compile(src, "clip_kernel", "exec"), {"__name__": "__main__"})   # noqa: S102 — our own fixed program
        cache.commit()
        return {p.name: p.read_bytes() for p in out.iterdir() if p.suffix in (".mp4", ".json")}

    model = gpu_clip.MODEL                 # a plain string, carried into the serialized function

    @app.function(image=image, timeout=3600, volumes={"/cache": cache}, max_containers=1, serialized=True)
    def warm():
        # no GPU (CPU price): the first, long model download, so a video's paid GPU minutes never pay for it
        from huggingface_hub import snapshot_download
        snapshot_download(model)
        cache.commit()
        return "ok"

    return app, make, warm


def warm_up():
    """Puts the image and the model in place once, without a GPU (modal-gpu-test.yml runs it first)."""
    if not available():
        raise SystemExit("MODAL_TOKEN_ID / MODAL_TOKEN_SECRET missing")
    t0 = time.monotonic()
    app, _, warm = _make_app(600)
    with app.run():
        warm.remote()
    print(f"Modal warm-up done in {time.monotonic() - t0:.0f} s (image built, model in the volume)", flush=True)


def _hide(text):
    for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        if os.environ.get(k):
            text = text.replace(os.environ[k], "<token>")
    return text


def run(jobs, out, deadline, width=640, height=352, frames=41, steps=16, allowance=None, make_app=None):
    """jobs: [(name, image bytes, prompt)] -> <out>/<name>.mp4, only as many as today's paid share covers."""
    report = {"provider": "modal", "gpu": GPU, "clips": {}}
    if not available():
        return dict(report, ok=False, state="no-credentials")
    rupees, why = allowance if allowance is not None else gpu_budget.allowance()
    report["budget"] = why
    n = gpu_budget.clips_for(rupees, START_SECONDS, CLIP_SECONDS)
    jobs = list(jobs)[:n]
    if not jobs:
        return dict(report, ok=False, state="no-budget", error=why)
    rate = gpu_budget.rupees_per_second()
    # the function may not run longer than the money allows, nor past the video's own wait
    limit = min(rupees / rate, deadline - time.monotonic() - 30)
    if limit < START_SECONDS + CLIP_SECONDS:
        return dict(report, ok=False, state="no time left")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    try:
        app, make, _ = (make_app or _make_app)(limit)
        with app.run():
            files = make.spawn(program(jobs, width, height, frames, steps)).get(timeout=limit + 60)
    except Exception as exc:  # noqa: BLE001 — the token is never in the message we keep
        files, report["error"] = None, _hide(f"{type(exc).__name__}: {exc}")[:300]
    seconds = time.monotonic() - t0
    report["seconds"], report["rupees"] = round(seconds), gpu_budget.charge(seconds)   # paid even when it failed
    for fname, data in (files or {}).items():
        (out / fname).write_bytes(data)
    for name, _, _ in jobs:
        report["clips"][name] = {"ok": (out / f"{name}.mp4").is_file()}
    report["ok"] = any(c["ok"] for c in report["clips"].values())
    report["state"] = "done" if files is not None else "failed"
    return report


def main(image, prompt, out):
    """One test clip (modal-gpu-test.yml): checks the token, the price and the time; counts against the budget."""
    import json
    rep = run([("clip", Path(image).read_bytes(), prompt)], out, time.monotonic() + 40 * 60)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "modal-report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    if not (Path(out) / "clip.mp4").exists():
        raise SystemExit(f"No clip ({rep.get('state')}: {rep.get('error', '')})")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--warm"]:
        warm_up()
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
