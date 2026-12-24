"""Test only: real free seconds left, and two pictures with a reference face from the FLUX.2 klein Space.  python studio/lab/kumbh2.py DIR"""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from huggingface_hub import HfApi
from gradio_client import Client, handle_file
from PIL import Image
import bal_hanuman as bh, hf_clip
D = Path(sys.argv[1]); (D / "clips").mkdir(exist_ok=True); (D / "clips" / "x").write_text("x")
acc = hf_clip.tokens()
def q(t):
    try:
        x = HfApi(token=t).get_zero_gpu_quota(); return (x.base, x.remaining, x.overquota_used, str(getattr(x, "reset_at", getattr(x, "resets_at", ""))))
    except Exception as e:  # noqa: BLE001
        return type(e).__name__, str(e)[:80]
print("quota", [q(t) for t in acc], "clips", hf_clip.plan(), flush=True) if False else print("quota", [q(t) for t in acc], "clips", [n for _, n in hf_clip.plan()], flush=True)
text, needs = bh.picture_prompt(bh.scene("2026-12-25")[2][1], bh.PLACES[3], bh.ANGLES[1])
for n, t in enumerate(acc[::-1]):
    for k, refs in (("ref", [{"image": handle_file(str(bh.REFERENCE)), "caption": None}]), ("plain", [])):
        a, t0 = q(t), time.time()
        try:
            r = Client("black-forest-labs/FLUX.2-klein-4B", token=t, verbose=False).predict(prompt=text, input_images=refs, mode_choice="Distilled (4 steps)", seed=77, randomize_seed=False, width=768, height=1344,
                                                                                         num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False, api_name="/infer")
            p = r[0]; Image.open(p["path"] if isinstance(p, dict) else p).convert("RGB").save(D / "clips" / f"k-{n}-{k}.jpg", quality=94); print("picture", n, k, "ok", round(time.time() - t0), "s", a, "->", q(t), flush=True)
        except Exception as e:  # noqa: BLE001
            print("picture", n, k, type(e).__name__, str(e)[:200].replace("\n", " "), a, "->", q(t), flush=True)
