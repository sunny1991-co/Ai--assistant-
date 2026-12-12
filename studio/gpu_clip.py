"""Owner: "thoda GPU wali se" — story pictures turned into a few seconds of real motion on Kaggle's free GPU,
with Wan2.2 TI2V-5B (Apache-2.0, commercial use allowed). Kaggle's free GPU is not always free to start (a test
waited 65 minutes in the queue), so the episode uses these clips only as a bonus with a deadline.

From GitHub Actions: a private Kaggle script kernel carries the pictures, makes one clip per picture, and
returns <name>.mp4 files and report.json. The Kaggle username is never printed."""
import base64
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
NEGATIVE = ("blurry, distorted face, extra fingers, deformed hands, text, watermark, flicker, static frame, "
            "cartoon, low quality")
KERNEL = r'''
import base64, gc, json, os, pathlib, subprocess, sys, time, traceback
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")   # less fragmentation on a 16 GB T4
out = pathlib.Path("/kaggle/working"); report = {"model": MODEL, "clips": {}}
t0 = time.time()
try:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers>=0.35", "transformers>=4.51",
                    "accelerate", "ftfy", "imageio", "imageio-ffmpeg", "sentencepiece"], check=True)
    import torch, io
    from PIL import Image
    from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
    from diffusers.utils import export_to_video
    report["gpu"] = torch.cuda.get_device_name(0)
    # a T4 (compute 7.5) only emulates bfloat16: half precision is its native speed
    dtype = torch.bfloat16 if torch.cuda.get_device_capability(0)[0] >= 8 else torch.float16
    report["dtype"] = str(dtype)
    report["settings"] = {"width": WIDTH, "height": HEIGHT, "frames": FRAMES, "steps": STEPS}
    vae = AutoencoderKLWan.from_pretrained(MODEL, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(MODEL, vae=vae, torch_dtype=dtype)
    # A full model component on T4 exhausted VRAM. Move individual submodules instead.
    # Keep existing FP16/BF16 precision and avoid combining layerwise casting hooks with CPU offload.
    pipe.vae.enable_tiling()
    if torch.cuda.get_device_properties(0).total_memory < 20 * 1024**3:
        pipe.enable_sequential_cpu_offload()
        report["offload"] = "sequential_cpu"
    else:
        pipe.enable_model_cpu_offload()
        report["offload"] = "model_cpu"
    report["load_seconds"] = round(time.time() - t0)
    for name, b64, prompt in JOBS:
        t1 = time.time()
        image = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
        tries = []
        # out of memory: once more with fewer frames and a smaller picture (the clip only needs ~1.5 s)
        for w, h, n in ((WIDTH, HEIGHT, FRAMES), (WIDTH * 3 // 4 // 32 * 32, HEIGHT * 3 // 4 // 32 * 32, 33)):
            gc.collect(); torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
            try:
                frames = pipe(image=image.resize((w, h)), prompt=prompt, negative_prompt=NEGATIVE, height=h, width=w,
                              num_frames=n, num_inference_steps=STEPS, guidance_scale=5.0).frames[0]
                export_to_video(frames, str(out / (name + ".mp4")), fps=24)
                report["clips"][name] = {"ok": True, "seconds": round(time.time() - t1), "size": [w, h, n],
                                         "peak_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1), "tries": tries}
                break
            except Exception as exc:
                tb = traceback.format_exc()
                tries.append({"size": [w, h, n], "error": (type(exc).__name__ + ": " + str(exc))[:300],
                              "where": " | ".join(l.strip() for l in tb.splitlines() if l.strip().startswith("File"))[-700:]})
                report["clips"][name] = {"ok": False, "tries": tries}
                if "out of memory" not in str(exc).lower():
                    break
        (out / "report.json").write_text(json.dumps(report, indent=1))
    report["ok"] = any(c.get("ok") for c in report["clips"].values())
except Exception as exc:
    report["ok"] = False
    report["error"] = (type(exc).__name__ + ": " + str(exc))[:800]
    report["trace"] = traceback.format_exc()[-3000:]
report["total_seconds"] = round(time.time() - t0)
(out / "report.json").write_text(json.dumps(report, indent=1))
print(json.dumps({k: v for k, v in report.items() if k != "trace"}))
'''


def kernel_source(jobs, width=512, height=640, frames=49, steps=30):
    """The private Kaggle script: settings first, then the fixed program above. jobs: [(name, image bytes, prompt)]."""
    packed = [(n, base64.b64encode(b).decode(), pr) for n, b, pr in jobs]
    head = (f"MODEL = {MODEL!r}\nNEGATIVE = {NEGATIVE!r}\nJOBS = {packed!r}\n"
            f"WIDTH, HEIGHT, FRAMES, STEPS = {width}, {height}, {frames}, {steps}\n")
    return head + KERNEL


def hide(text, user):
    return re.sub(re.escape(user), "<user>", text, flags=re.I) if user else text


def credentials():
    # either Kaggle's API token or its older username + key pair (whichever the owner saved)
    user = os.environ.get("KAGGLE_USERNAME", "")
    token = os.environ.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_KEY")
    if not token or not re.fullmatch(r"[A-Za-z0-9_-]+", user):
        return None
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + user, flush=True)
    return user


def status(handle):
    r = subprocess.run(["kaggle", "kernels", "status", handle], capture_output=True, text=True, timeout=90)
    return (r.stdout or "").strip().lower() if r.returncode == 0 else ""


def submit(jobs, slug, user, **size):
    folder = Path(f"kaggle-{slug}")
    folder.mkdir(exist_ok=True)
    (folder / "clip.py").write_text(kernel_source(jobs, **size), encoding="utf-8")
    (folder / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{user}/{slug}", "title": slug.replace("-", " ").title(), "code_file": "clip.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []}))
    r = subprocess.run(["kaggle", "kernels", "push", "-p", str(folder), "--accelerator", "NvidiaTeslaT4",
                        "--timeout", "3600"], capture_output=True, text=True)
    print(hide((r.stdout or "") + (r.stderr or ""), user).strip(), flush=True)
    if r.returncode:
        raise RuntimeError("Kaggle push failed")
    return f"{user}/{slug}"


def fetch(handle, out, user):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["kaggle", "kernels", "output", handle, "-p", str(out)], check=True, timeout=600, capture_output=True)
    rep = out / "report.json"
    return json.loads(rep.read_text()) if rep.exists() else {"ok": False, "error": "no report"}


def run(jobs, slug, out, deadline, **size):
    """Submit, wait until done or until `deadline` (time.monotonic()), fetch. Never raises: returns a report whose
    "state" says what happened (no-credentials, queued, done, failed...)."""
    user = credentials()
    if not user:
        return {"ok": False, "state": "no-credentials"}
    started = time.monotonic()
    try:
        handle = submit(jobs, slug, user, **size)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "state": "push-failed", "error": str(exc)[:200]}
    seen, st = "", ""
    while time.monotonic() < deadline:
        time.sleep(45)
        st = status(handle)
        if st != seen:
            print(f"{(time.monotonic() - started) / 60:.0f} min — Kaggle: {hide(st, user)}", flush=True)
            seen = st
        if re.search(r"\b(complete|error|failed|cancel)", st):
            break
    state = ("done" if "complete" in st else "failed" if re.search(r"error|failed|cancel", st)
             else "queued" if "queued" in st else "running")
    if state != "done":
        return {"ok": False, "state": state, "wait_minutes": round((time.monotonic() - started) / 60, 1)}
    try:
        rep = fetch(handle, out, user)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "state": "fetch-failed", "error": str(exc)[:200]}
    rep.pop("trace", None)
    rep.update(state=state, wait_minutes=round((time.monotonic() - started) / 60, 1))
    return rep


def main(image, prompt, out):
    rep = run([("clip", Path(image).read_bytes(), prompt)], f"sanatan-clip-{os.environ.get('GITHUB_RUN_ID', '0')}",
              out, time.monotonic() + 3900, width=320, height=576, frames=25, steps=16)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    if not (Path(out) / "clip.mp4").exists():
        raise SystemExit(f"No clip ({rep.get('state')})")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fetch"]:          # an earlier job's output, without a new job
        u = credentials()
        if not u or not re.fullmatch(r"[a-z0-9-]+", sys.argv[2]):
            raise SystemExit("Kaggle authorization or slug missing")
        print(json.dumps({k: v for k, v in fetch(f"{u}/{sys.argv[2]}", sys.argv[3], u).items() if k != "trace"}, indent=1))
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
