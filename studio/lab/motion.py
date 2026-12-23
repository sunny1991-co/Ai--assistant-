"""Make the pictures and moving clips listed in run.json (test Shorts where every shot really moves).

    python studio/lab/motion.py run.json OUT OLD      OLD: pictures made by earlier runs, usable as references

Pictures: Cloudflare FLUX.2 with reference pictures, so the character keeps one face. Clips: the known Wan 2.2
ZeroGPU Space with free personal accounts only; a clip starts only when the free quota covers it."""
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hf_clip
import hf_zerogpu_benchmark as hf
import makeover_stages


def picture(job, out, old):
    form = {"prompt": job["prompt"], "width": str(job.get("w", 768)), "height": str(job.get("h", 1344))}
    form.update({k: str(job[k]) for k in ("seed", "steps") if k in job})
    for i, ref in enumerate(job.get("refs", [])):
        path = next(p for p in (out / f"{ref}.png", old / f"{ref}.png") if p.exists())
        form[f"input_image_{i}"] = small(path)
    data = makeover_stages._cf(job.get("model", "black-forest-labs/flux-2-klein-9b"), form=form)
    from PIL import Image
    import io
    Image.open(io.BytesIO(data)).convert("RGB").save(out / f"{job['name']}.png")


def small(path):
    """Reference pictures go in at most 512 px a side (the model's limit)."""
    from PIL import Image
    import io
    im = Image.open(path).convert("RGB")
    im.thumbnail((511, 511))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def need(seconds, steps, w=480, h=832):
    """GPU seconds the Space reserves for a clip (its own get_duration formula)."""
    return 10 + steps * 15 * ((1 + round(seconds * 16)) * w * h / (81 * 832 * 624)) ** 1.5


def clips(jobs, out, old, log):
    from gradio_client import Client, handle_file
    from huggingface_hub import HfApi
    todo = list(jobs)
    for n, token in enumerate(hf_clip.tokens(), 1):
        if not todo:
            break
        try:
            api = HfApi(token=token)
            hf.ensure_free_user(api.whoami())
            client = Client(hf.SPACE, token=token, verbose=False)
            hf.ensure_schema(client.view_api(print_info=False, return_format="dict"))
        except Exception as exc:  # noqa: BLE001 — never the message: it could name the account
            log(f"account {n}: not ready ({type(exc).__name__})")
            continue
        while todo:
            job = todo[0]
            quota = api.get_zero_gpu_quota()
            want = need(job["seconds"], job["steps"])
            log(f"account {n}: {quota.remaining:.0f} of {quota.base:.0f} free GPU seconds left, clip needs {want:.0f}")
            if quota.overquota_used or quota.remaining < want + 5:
                break
            image = next(p for p in (out / f"{job['image']}.png", old / f"{job['image']}.png") if p.exists())
            t0 = time.monotonic()
            try:
                result = client.submit(handle_file(str(image)), job["prompt"], job["steps"], job.get("negative", hf_clip.NEGATIVE),
                                       job["seconds"], 1.0, 1.0, job.get("seed", 42), False,
                                       api_name=hf.ENDPOINT).result(timeout=300)
                video = result[0].get("video") if isinstance(result[0], dict) else result[0]
                shutil.copyfile(video, out / f"{job['name']}.mp4")
                log(f"clip {job['name']}: ok in {time.monotonic() - t0:.0f} s")
                todo.pop(0)
            except Exception as exc:  # noqa: BLE001
                log(f"clip {job['name']}: {type(exc).__name__} {hf_clip_error(exc)}")
                break
    for job in todo:
        log(f"clip {job['name']}: not made")


def hf_clip_error(exc):
    text = str(exc)
    return next((w for w in ("quota", "exceeded", "timeout", "queue", "GPU task aborted") if w.lower() in text.lower()), "")


def check_key(token, others, log):
    """Is the key saved, valid, free, and a different account from the others? Never prints a name or a key."""
    from huggingface_hub import HfApi
    if not token:
        log("key: not saved")
        return
    if token != token.strip():
        log("key: has a space or line break around it")
    try:
        me = HfApi(token=token.strip()).whoami()
    except Exception as exc:  # noqa: BLE001
        log(f"key: refused by Hugging Face ({type(exc).__name__})")
        return
    log(f"key: valid; free account without card: {me.get('isPro') is False and me.get('canPay') is False}; "
        f"email verified: {me.get('emailVerified')}")
    names = set()
    for t in filter(None, others):
        try:
            names.add(HfApi(token=t).whoami().get("name"))
        except Exception:  # noqa: BLE001
            log("another channel's key could not be compared")
    log(f"its own account, not one of the other channels': {me.get('name') not in names}")


def main(run, out, old):
    run, out, old = json.loads(Path(run).read_text(encoding="utf-8")), Path(out), Path(old)
    lines = []
    others = [os.environ.get(n, "") for n in ("HF_TOKEN_CHANNEL", "KHOJ_HF_TOKEN_CHANNEL", "HF_TOKEN")]
    if run.get("channel") in ("khoj", "quiz"):        # each channel works with its own person's accounts
        for name in ("CF_ACCOUNT_ID", "CF_API_TOKEN", "HF_TOKEN_CHANNEL"):
            os.environ[name] = os.environ.get(f"{run['channel'].upper()}_{name}", "")

    def log(text):
        print(text, flush=True)
        lines.append(text)
    if run.get("only_own"):                           # a key test: this channel's key alone, no common account
        os.environ["HF_TOKEN"] = ""
        check_key(os.environ.get("HF_TOKEN_CHANNEL", ""), others, log)
    for f in Path(__file__).parent.glob("*.png"):      # a start picture kept in the repository (a clip's last frame)
        shutil.copyfile(f, old / f.name)
    for job in run.get("pictures", []):
        try:
            picture(job, out, old)
            log(f"picture {job['name']}: ok")
        except Exception as exc:  # noqa: BLE001
            log(f"picture {job['name']}: {str(exc)[:220]}")
    if run.get("quota"):
        from huggingface_hub import HfApi
        for n, token in enumerate(hf_clip.tokens(), 1):
            try:
                q = HfApi(token=token).get_zero_gpu_quota()
                log(f"account {n}: {q.remaining:.0f} of {q.base:.0f} free GPU seconds left")
            except Exception as exc:  # noqa: BLE001
                log(f"account {n}: quota not readable ({type(exc).__name__})")
    if run.get("clips"):
        clips(run["clips"], out, old, log)
    (out / f"log-{os.environ.get('GITHUB_RUN_ID', 'local')}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
