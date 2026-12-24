"""Test only: the two Kumbh pictures from a free Hugging Face Space, when Cloudflare is used up.  python studio/lab/kumbh2.py DIR"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import hf_clip

D = Path(sys.argv[1]); (D / "clips").mkdir(exist_ok=True)
LOOK = (" Photorealistic cinematic film still, rich deep blue and warm gold colours, volumetric light, natural skin, correct hands with five fingers, vertical composition, all faces in the upper third of the frame, "
        "the lower half simple and dark. No text, no letters, no numbers, no logos.")
MAN = "a handsome Indian man of thirty with short black hair and a light beard, in a simple indigo kurta"
PICS = {"m": "Close-up at night: " + MAN + " looks down at one mobile phone that he holds in front of his chest, the soft light of the screen on his face, longing sad eyes, his thumb stops just above the screen and does not touch it, "
             "dark quiet room, small warm lamp blurred behind.",
        "n": "Medium shot at night: " + MAN + " sits at a wooden table and turns his face away to the dark window, sad and silent, one mobile phone lies on the table in front of him with a softly glowing blank screen, cold blue moonlight, small warm lamp."}


def quota(t):
    try:
        from huggingface_hub import HfApi
        q = HfApi(token=t).get_zero_gpu_quota(); return getattr(q, "remaining", None)
    except Exception as exc:  # noqa: BLE001
        return type(exc).__name__


accounts = hf_clip.tokens()
print("quota", [quota(t) for t in accounts], "clip plan", [n for _, n in hf_clip.plan()], flush=True)
from gradio_client import Client
SPACES = [("black-forest-labs/FLUX.1-schnell", dict(width=768, height=1344, num_inference_steps=4)), ("black-forest-labs/FLUX.1-dev", dict(width=768, height=1344, guidance_scale=3.5, num_inference_steps=24))]
done = set()
for t in accounts:
    for space, extra in SPACES:
        todo = [(k, s) for k in PICS for s in (1, 2) if (k, s) not in done]
        if not todo:
            break
        try:
            try:
                c = Client(space, token=t, verbose=False)
            except TypeError:
                c = Client(space, hf_token=t, verbose=False)
            for k, s in todo:
                r = c.predict(prompt=PICS[k] + LOOK, seed=7700 + ord(k) + s, randomize_seed=False, api_name="/infer", **extra)
                p = r[0] if isinstance(r, (list, tuple)) else r
                Image.open(p["path"] if isinstance(p, dict) else p).convert("RGB").save(D / "clips" / f"k-{k}{s}.jpg", quality=95)
                done.add((k, s)); print("picture", k, s, space, "ok", flush=True)
        except Exception as exc:  # noqa: BLE001
            print("picture", space, type(exc).__name__, str(exc)[:180], flush=True)
print("quota", [quota(t) for t in accounts], flush=True)
sys.exit(0 if done else 1)
