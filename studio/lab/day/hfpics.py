"""Pictures by the free FLUX.2 klein Space of Hugging Face, when the day's Cloudflare pictures are used up (never YouTube).  python studio/lab/day/hfpics.py OUT
hf.json: {"seeds": [..], "pics": {name: ["a.jpg+b.jpg" or "", text]}}"""
import json, os, sys, time
from pathlib import Path
from gradio_client import Client, handle_file
from PIL import Image
here = Path(__file__).resolve().parent; out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); J = json.loads((here / "hf.json").read_text())
T = [t for t in (os.environ.get("HF_A"), os.environ.get("HF_B")) if t]; C = {}
def client(t):
    if t not in C: C[t] = Client("black-forest-labs/FLUX.2-klein-4B", token=t, verbose=False)
    return C[t]
for seed in J["seeds"]:
    for name, (ref, text) in J["pics"].items():
        for t in list(T):
            t0 = time.time()
            try:
                im = [{"image": handle_file(str(here / "ref" / r)), "caption": None} for r in ref.split("+")] if ref else None
                r = client(t).predict(prompt=text, input_images=im, mode_choice="Distilled (4 steps)", seed=seed, randomize_seed=False, width=J.get("size", [576, 1024])[0], height=J.get("size", [576, 1024])[1], num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False, api_name="/infer")
                p = r[0]; Image.open(p["path"] if isinstance(p, dict) else p).convert("RGB").save(out / f"{name}-{seed}.jpg", quality=95); print("PIC", name, seed, "ok", round(time.time() - t0), "s", flush=True); break
            except Exception as e:  # noqa: BLE001
                m = str(e)[:230].replace("\n", " "); print("PIC", name, seed, type(e).__name__, m, flush=True)
                if "quota" in m.lower(): T.remove(t)
