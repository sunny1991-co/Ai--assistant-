"""Real-motion clips on Modal's free monthly credits (owner: "jo bhi free mein GPU mil rahe hain, sabko kaam do").

The same Wan2.2 TI2V-5B program as the Kaggle kernel (gpu_clip.KERNEL, Apache-2.0 model), run as one Modal
function on an L4 GPU. The model is kept in a Modal Volume so later runs do not download it again.

Money guard: used only when MODAL_TOKEN_ID and MODAL_TOKEN_SECRET are set, at most MAX_CLIPS clips per run, and one
GPU at a time. The owner keeps the Modal workspace on the free Starter plan without a card. Never raises: run()
returns a report, so a video is never late or broken because of this."""
import os
import sys
import time
from pathlib import Path

import gpu_clip

MAX_CLIPS = 4          # per run, to stay well inside the free monthly credits
GPU = os.environ.get("MODAL_GPU", "T4")   # L4 needs a card on file (Modal, 12 Dec); T4 is tried without one
TIMEOUT = 30 * 60      # the Modal function itself never runs longer than this


def available():
    # a token copied on a phone often carries a space or a new line: Modal then calls it "malformed"
    # and on a phone the whole "modal token set --token-id ak-… --token-secret as-…" line gets copied: keep the
    # one word that starts with the right prefix
    for k, want in (("MODAL_TOKEN_ID", "ak-"), ("MODAL_TOKEN_SECRET", "as-")):
        v = os.environ.get(k, "")
        if v:
            words = v.split()
            os.environ[k] = next((w for w in words if w.startswith(want)), v.strip())
    return bool(os.environ.get("MODAL_TOKEN_ID") and os.environ.get("MODAL_TOKEN_SECRET"))


def token_shape():
    """What is wrong with the saved token, without ever showing it: prefix, length, spaces inside."""
    out = {}
    for k, want in (("MODAL_TOKEN_ID", "ak-"), ("MODAL_TOKEN_SECRET", "as-")):
        v = os.environ.get(k, "").strip()
        out[k] = {"starts_ok": v.startswith(want), "length": len(v), "space_inside": any(c.isspace() for c in v),
                  "looks_like_command": "modal" in v or "--" in v}
    return out


def program(jobs, width, height):
    """The Kaggle kernel source, writing to /tmp/out and caching the model in the volume."""
    src = gpu_clip.kernel_source(jobs, width=width, height=height, frames=49, steps=30)
    return src.replace('pathlib.Path("/kaggle/working")', 'pathlib.Path("/tmp/out")')


def _make_app():
    import modal
    image = (modal.Image.debian_slim(python_version=f"{sys.version_info[0]}.{sys.version_info[1]}")
             .apt_install("ffmpeg")
             .pip_install("torch", "diffusers>=0.35", "transformers>=4.51", "accelerate", "ftfy", "imageio",
                          "imageio-ffmpeg", "sentencepiece", "pillow")
             .env({"HF_HOME": "/cache/hf"}))
    cache = modal.Volume.from_name("sanatan-wan-cache", create_if_missing=True)
    app = modal.App("sanatan-clips")

    @app.function(image=image, gpu=GPU, timeout=TIMEOUT, volumes={"/cache": cache}, max_containers=1,
                  serialized=True)
    def make(src):
        import pathlib
        out = pathlib.Path("/tmp/out")
        out.mkdir(parents=True, exist_ok=True)
        exec(compile(src, "clip_kernel", "exec"), {"__name__": "__main__"})   # noqa: S102 — our own fixed program
        cache.commit()
        return {p.name: p.read_bytes() for p in out.iterdir() if p.suffix in (".mp4", ".json")}

    return app, make


def run(jobs, out, deadline, width=832, height=480):
    """jobs: [(name, image bytes, prompt)] -> <out>/<name>.mp4. Clips past MAX_CLIPS are left for others."""
    if not available():
        return {"ok": False, "state": "no-credentials", "clips": {}}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = list(jobs)[:MAX_CLIPS]
    report = {"provider": "modal", "gpu": GPU, "clips": {}}
    if time.monotonic() > deadline - 120:
        return dict(report, ok=False, state="no time left")
    t0 = time.monotonic()
    try:
        app, make = _make_app()
        with app.run():
            call = make.spawn(program(jobs, width, height))
            files = call.get(timeout=max(60, deadline - time.monotonic()))
    except Exception as exc:  # noqa: BLE001 — the token is never in the message we keep
        msg = str(exc)
        for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):          # never echo a token back
            if os.environ.get(k):
                msg = msg.replace(os.environ[k], "<token>")
        return dict(report, ok=False, state="failed", error=f"{type(exc).__name__}: {msg[:300]}")
    for fname, data in (files or {}).items():
        (out / fname).write_bytes(data)
    for name, _, _ in jobs:
        report["clips"][name] = {"ok": (out / f"{name}.mp4").is_file()}
    report["seconds"] = round(time.monotonic() - t0)
    report["ok"] = any(c["ok"] for c in report["clips"].values())
    report["state"] = "done"
    return report


def main(image, prompt, out):
    """One test clip on Modal (GitHub Actions: kahani-gpu-clip.yml with provider=modal)."""
    import json
    available()
    print("token check (no values):", json.dumps(token_shape()))
    rep = run([("clip", Path(image).read_bytes(), prompt)], out, time.monotonic() + TIMEOUT, width=832, height=480)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "modal-report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    if not (Path(out) / "clip.mp4").exists():
        raise SystemExit(f"No clip ({rep.get('state')}: {rep.get('error', '')})")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
