"""Owner: "thoda GPU wali se" — one of our story pictures turned into a few seconds of real motion on Kaggle's free
GPU, with Wan2.2 TI2V-5B (Apache-2.0, commercial use allowed). This first version is a test clip: it measures how
long one clip takes, so a 10-minute episode can be planned honestly.

Runs from GitHub Actions: builds a private Kaggle script kernel (the picture travels inside it), waits, downloads
clip.mp4 and report.json. The Kaggle username is never printed."""
import base64
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
KERNEL = r'''
import base64, json, pathlib, subprocess, sys, time, traceback
out = pathlib.Path("/kaggle/working"); report = {"model": MODEL}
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
    vae = AutoencoderKLWan.from_pretrained(MODEL, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(MODEL, vae=vae, torch_dtype=dtype)
    # 16 GB T4: keep the 5B transformer's weights in 8-bit on the GPU (computed in half precision), decode in tiles
    pipe.transformer.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=dtype)
    pipe.vae.enable_tiling()
    pipe.enable_model_cpu_offload()
    report["load_seconds"] = round(time.time() - t0)
    image = Image.open(io.BytesIO(base64.b64decode(IMAGE))).convert("RGB")
    t1 = time.time()
    frames = pipe(image=image, prompt=PROMPT, negative_prompt=NEGATIVE, height=HEIGHT, width=WIDTH,
                  num_frames=FRAMES, num_inference_steps=STEPS, guidance_scale=5.0).frames[0]
    report["generate_seconds"] = round(time.time() - t1)
    export_to_video(frames, str(out / "clip.mp4"), fps=24)
    report["ok"] = True
except Exception as exc:
    report["ok"] = False
    report["error"] = (type(exc).__name__ + ": " + str(exc))[:800]
    report["trace"] = traceback.format_exc()[-3000:]
report["total_seconds"] = round(time.time() - t0)
(out / "report.json").write_text(json.dumps(report, indent=1))
print(json.dumps({k: v for k, v in report.items() if k != "trace"}))
'''


def kernel_source(image_bytes, prompt, negative, width=512, height=640, frames=49, steps=30):
    """The private Kaggle script: settings first, then the fixed program above."""
    head = (f"MODEL = {MODEL!r}\nIMAGE = {base64.b64encode(image_bytes).decode()!r}\nPROMPT = {prompt!r}\n"
            f"NEGATIVE = {negative!r}\nWIDTH, HEIGHT, FRAMES, STEPS = {width}, {height}, {frames}, {steps}\n")
    return head + KERNEL


def _hide(text, user):
    return re.sub(re.escape(user), "<user>", text, flags=re.I) if user else text


def _status(handle):
    r = subprocess.run(["kaggle", "kernels", "status", handle], capture_output=True, text=True, timeout=90)
    return (r.stdout or "").strip().lower() if r.returncode == 0 else ""


def main(image, prompt, out):
    user, token, job = os.environ.get("KAGGLE_USERNAME", ""), os.environ.get("KAGGLE_API_TOKEN"), os.environ.get("GITHUB_RUN_ID", "0")
    if not token or not re.fullmatch(r"[A-Za-z0-9_-]+", user):
        raise SystemExit("Kaggle authorization missing (MUSIC_KAGGLE_USERNAME / MUSIC_KAGGLE_TOKEN); no job submitted.")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + user)
    negative = ("blurry, distorted face, extra fingers, deformed hands, text, watermark, flicker, static frame, "
                "cartoon, low quality")
    folder = Path("kaggle_clip_job")
    folder.mkdir(exist_ok=True)
    (folder / "clip.py").write_text(kernel_source(Path(image).read_bytes(), prompt, negative), encoding="utf-8")
    slug = f"sanatan-clip-{job}"
    (folder / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{user}/{slug}", "title": f"Sanatan Clip {job}", "code_file": "clip.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []}))
    started = time.monotonic()
    r = subprocess.run(["kaggle", "kernels", "push", "-p", str(folder), "--accelerator", "NvidiaTeslaT4",
                        "--timeout", "3600"], capture_output=True, text=True)
    print(_hide((r.stdout or "") + (r.stderr or ""), user).strip())
    if r.returncode:
        raise SystemExit("Kaggle push failed")
    handle = f"{user}/{slug}"
    while time.monotonic() - started < 3900:
        time.sleep(60)
        st = _status(handle)
        print(f"{(time.monotonic() - started) / 60:.0f} min — Kaggle: {_hide(st, user)}", flush=True)
        if re.search(r"\b(complete|error|failed|cancel)", st):
            break
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["kaggle", "kernels", "output", handle, "-p", str(out)], check=True, timeout=600, capture_output=True)
    rep = json.loads((out / "report.json").read_text()) if (out / "report.json").exists() else {"ok": False, "error": "no report"}
    rep["wall_minutes"] = round((time.monotonic() - started) / 60, 1)
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "trace"}, indent=1))
    if not rep.get("ok") or not (out / "clip.mp4").exists():
        print(_hide(rep.get("trace", ""), user))
        raise SystemExit("No clip")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
