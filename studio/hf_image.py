"""Pictures from a free Hugging Face Space, only when Cloudflare's free daily pictures are used up (owner, 24 Dec: "doosra free
raasta jod do"). That morning both Cloudflare accounts said 429 for hours after their reset, and this way still worked.

Only free personal accounts (hf_zerogpu_benchmark.ensure_free_user), the channel's own first, then the common one, as for the
clips (hf_clip.tokens). Hugging Face also counts runs a day, not only GPU seconds, and the clips need them too: so at most MOST
pictures a run, and an account that refuses is not asked again."""
import shutil

import hf_clip

SPACE = "black-forest-labs/FLUX.1-schnell"      # MIT licence of the Space; FLUX.1 schnell itself is Apache-2.0
MOST = 12


def _client(token):
    from gradio_client import Client
    from huggingface_hub import HfApi
    import hf_zerogpu_benchmark as hf
    hf.ensure_free_user(HfApi(token=token).whoami())
    return Client(SPACE, token=token, verbose=False)


def make(todo, log=print, connect=_client):
    """todo: [(prompt, file)]. Writes each picture (1024x1024, like Cloudflare's); returns how many were made, in order."""
    from PIL import Image
    made, todo = 0, list(todo)[:MOST]
    for n, token in enumerate(hf_clip.tokens(), 1):
        if made == len(todo):
            break
        try:
            client = connect(token)
            while made < len(todo):
                prompt, dst = todo[made]
                r = client.predict(prompt=prompt[:2000], seed=1000 + made, randomize_seed=False, width=1024, height=1024,
                                   num_inference_steps=4, api_name="/infer")
                r = r[0] if isinstance(r, (list, tuple)) else r
                part = f"{dst}.part"
                Image.open(r["path"] if isinstance(r, dict) else r).convert("RGB").save(part, "JPEG", quality=94)
                shutil.move(part, dst)
                made += 1
                log(f"picture {made}/{len(todo)} from the free Space ok")
        except Exception as exc:  # noqa: BLE001 — a limit, a sleeping Space: the next account, else the caller stops as before
            log(f"free Space, account {n}: {type(exc).__name__} {str(exc)[:70]}")
    return made
