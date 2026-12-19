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

import limits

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


MAX_SOURCE = 900_000    # bytes; Kaggle refused (400) a script carrying 2+ full-size pictures on 12 Dec


def small(data, width, height):
    """The picture at the clip's own size as a JPEG (the kernel resizes to it anyway), so the script stays small."""
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((max(width, height), max(width, height)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        return buf.getvalue() if len(buf.getvalue()) < len(data) else data
    except Exception:  # noqa: BLE001 — not a picture Pillow knows: send it as it is
        return data


def kernel_source(jobs, width=512, height=640, frames=49, steps=30):
    """The private Kaggle script: settings first, then the fixed program above. jobs: [(name, image bytes, prompt)].
    Pictures are shrunk to the clip size, and jobs that would make the script bigger than MAX_SOURCE are left out."""
    packed, size = [], len(KERNEL) + 2000
    for n, b, pr in jobs:
        item = (n, base64.b64encode(small(b, width, height)).decode(), pr)
        if packed and size + len(repr(item)) > MAX_SOURCE:
            break
        packed.append(item)
        size += len(repr(item))
    head = (f"MODEL = {MODEL!r}\nNEGATIVE = {NEGATIVE!r}\nJOBS = {packed!r}\n"
            f"WIDTH, HEIGHT, FRAMES, STEPS = {width}, {height}, {frames}, {steps}\n")
    return head + KERNEL


def hide(text, user):
    return re.sub(re.escape(user), "<user>", text, flags=re.I) if user else text


# Owner (15 Dec): family members who work on the project gave their own accounts, one per channel (Sanatan: wife,
# Sach Samjho: mother, Music Studio: brother). A channel's own account comes first (KAGGLE_USERNAME_CHANNEL / KAGGLE_API_TOKEN_CHANNEL,
# set by channel_keys.sh or the workflow), then the common one, like the other keys. No rotating through more.
def accounts():
    """[(user, env)] in the order to try: the channel's own Kaggle account, then the common one."""
    found = []
    clean = {k: v for k, v in os.environ.items() if not k.startswith("KAGGLE_")}
    user, token = os.environ.get("KAGGLE_USERNAME_CHANNEL", ""), os.environ.get("KAGGLE_API_TOKEN_CHANNEL", "")
    if token and re.fullmatch(r"[A-Za-z0-9_-]+", user):
        # kaggle.json's older key is 32 hex characters; the newer API token is anything else
        found.append((user, {**clean, "KAGGLE_USERNAME": user,
                             ("KAGGLE_KEY" if re.fullmatch(r"[0-9a-f]{32}", token) else "KAGGLE_API_TOKEN"): token}))
    # either Kaggle's API token or its older username + key pair (whichever the owner saved)
    user = os.environ.get("KAGGLE_USERNAME", "")
    token = os.environ.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_KEY")
    if token and re.fullmatch(r"[A-Za-z0-9_-]+", user) and user.lower() not in [u.lower() for u, _ in found]:
        found.append((user, {**clean, **{k: v for k, v in os.environ.items()
                                         if k in ("KAGGLE_USERNAME", "KAGGLE_API_TOKEN", "KAGGLE_KEY")}}))
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for u, _ in found:
            print("::add-mask::" + u, flush=True)
    return found


def env_for(user):
    """The Kaggle CLI's environment for this account (the first one when `user` is not one of them)."""
    found = accounts()
    for u, env in found:
        if u.lower() == (user or "").lower():
            return env
    return found[0][1] if found else None


def credentials():
    """The first account's username, or None."""
    found = accounts()
    return found[0][0] if found else None


def status(handle):
    r = subprocess.run(["kaggle", "kernels", "status", handle], capture_output=True, text=True, timeout=90,
                       env=env_for(handle.split("/")[0]))
    return (r.stdout or "").strip().lower() if r.returncode == 0 else ""


def submit(jobs, slug, user, timeout=3600, source=None, **size):
    """`source`: a whole kernel script of its own (the music studio); otherwise the clip kernel for `jobs`."""
    folder = Path(f"kaggle-{slug}")
    folder.mkdir(exist_ok=True)
    (folder / "clip.py").write_text(source or kernel_source(jobs, **size), encoding="utf-8")
    (folder / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{user}/{slug}", "title": slug.replace("-", " ").title(), "code_file": "clip.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []}))
    # Verbose, so a refusal carries Kaggle's own reason (the plain CLI says only "400 Bad Request"). Verbose mode
    # also prints each request with its token header: those blocks are never printed, only the responses.
    r = subprocess.run(["kaggle", "kernels", "push", "-p", str(folder), "--accelerator", "NvidiaTeslaT4",
                        "--timeout", str(int(timeout))], capture_output=True, text=True,
                       env={**(env_for(user) or os.environ), "VERBOSE": "1"})
    said = hide(readable((r.stdout or "") + (r.stderr or "")), user)
    print(said, flush=True)
    # (a successful reply also has an empty "error" field, so the word alone is not a failure)
    if r.returncode or re.search(r"^[45]\d\d\b|bad request|kernel push error", said, re.I | re.M):
        raise RuntimeError("Kaggle push failed: " + " ".join(said.split())[-300:])
    return f"{user}/{slug}"


def readable(text):
    """The CLI's verbose output without the request blocks (they hold the token header and the whole script)
    and without the response headers: what remains is the status, Kaggle's reply and the CLI's own lines."""
    kept, block = [], None
    for line in text.splitlines():
        m = re.match(r"^-{5,}(Request|Response)-{5,}$", line.strip())
        if m:
            block = m.group(1)
            continue
        if re.match(r"^-{20,}$", line.strip()):
            block = None
            continue
        if block == "Request" or (block == "Response" and re.match(r"^[A-Za-z0-9-]+: ", line)):
            continue
        if line.strip():
            kept.append(line.strip()[:400])
    return "\n".join(kept)


def fetch(handle, out, user):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["kaggle", "kernels", "output", handle, "-p", str(out)], check=True, timeout=600, capture_output=True,
                   env=env_for(user))
    rep = out / "report.json"
    return json.loads(rep.read_text()) if rep.exists() else {"ok": False, "error": "no report"}


def run(jobs, slug, out, deadline, source=None, what="clips", **size):
    """Submit, wait until done or until `deadline` (time.monotonic()), fetch. Never raises: returns a report whose
    "state" says what happened (no-credentials, queued, done, failed...)."""
    users = [u for u, _ in accounts()]
    if not users:
        return {"ok": False, "state": "no-credentials"}
    started = time.monotonic()
    rep = {}
    for n, user in enumerate(users):
        last = n == len(users) - 1
        which = "channel account" if n == 0 and len(users) > 1 else "common account" if n else "account"
        rep = _run_on(user, which if len(users) > 1 else "", jobs, slug, out, deadline, started, source, what, size)
        if last:
            return rep
        # 17–19 Dec: the wife's account took the job but its notebook had no internet (Kaggle turns internet on only
        # for phone-verified accounts), so the songs never came. Such a run goes to the common account.
        if rep.get("state") == "push-failed" or (rep.get("state") == "done" and NO_INTERNET.search(str(rep.get("error", "")))):
            if rep.get("state") == "done":
                limits.note("kaggle", "failed", "channel account's notebook had no internet (verify the phone on Kaggle)")
            print("Kaggle: the channel's own account did not take the job; trying the common account", flush=True)
            continue
        return rep
    return rep


NO_INTERNET = re.compile(r"git', 'clone'|CalledProcessError\(128|name resolution|Could not resolve host|"
                         r"NewConnectionError|No matching distribution", re.I)


def _run_on(user, which, jobs, slug, out, deadline, started, source, what, size):
    # The notebook stops itself when we stop waiting (Kaggle's own run-time limit), so a late job never keeps one of
    # the account's 2 GPU sessions busy for the next video (15 Dec: every later push waited behind old jobs).
    limit = min(3600, max(600, int(deadline - time.monotonic()) + 120))
    try:
        handle = submit(jobs, slug, user, timeout=limit, source=source, **size)
    except Exception as exc:  # noqa: BLE001
        busy = re.search(r"session count|maximum batch", str(exc), re.I)
        limits.note("kaggle", "failed", ("both free GPU sessions are busy (old notebooks running)" if busy
                                         else "push refused") + (f" ({which})" if which else ""))
        return {"ok": False, "state": "push-failed", "error": str(exc)[:400]}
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
        waited = round((time.monotonic() - started) / 60, 1)
        limits.note("kaggle", "late" if state in ("queued", "running") else "failed",
                    f"{len(jobs)} {what}, {state} after {waited:.0f} min")
        return {"ok": False, "state": state, "wait_minutes": waited}
    try:
        rep = fetch(handle, out, user)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "state": "fetch-failed", "error": str(exc)[:200]}
    rep.pop("trace", None)
    rep.update(state=state, wait_minutes=round((time.monotonic() - started) / 60, 1))
    made = sum(1 for c in (rep.get("clips") or {}).values() if c.get("ok"))
    limits.note("kaggle", "ok", f"{made} of {len(jobs)} {what} in {rep['wait_minutes']:.0f} min")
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
