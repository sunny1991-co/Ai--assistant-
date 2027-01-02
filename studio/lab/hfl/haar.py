"""Test only: garland and necklace on little Hanuman's chest, by the free FLUX.2 klein Space (picture edit).  python studio/lab/hfl/haar.py OUT"""
import ast, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import hf_clip
from gradio_client import Client, handle_file
from huggingface_hub import HfApi
from PIL import Image
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); P = Path(__file__).resolve().parents[1] / "pics"; ns = {}
src = (P / "pics.py").read_text(); exec(src[src.index("HAAR = "):src.index("KERNEL = r")], ns)  # our own prompts
def left(t):
    try: x = HfApi(token=t).get_zero_gpu_quota(); return x.remaining
    except Exception as e: return type(e).__name__  # noqa: BLE001,E701
acc = hf_clip.tokens(); print("HEARD quota", [left(t) for t in acc], flush=True); k = 0; tok = acc[0]; client = Client("black-forest-labs/FLUX.2-klein-4B", token=tok, verbose=False)
for name, refs, prompt in ns["JOBS"]:
    f = out / f"{refs[0]}.jpg"; Image.open(P / f"l-{refs[0][1:]}.webp").convert("RGB").resize((576, 1024), Image.LANCZOS).save(f, quality=95)
    for turn in range(2):
        t0 = time.time()
        try:
            r = client.predict(prompt=prompt, input_images=[{"image": handle_file(str(f)), "caption": None}], mode_choice="Distilled (4 steps)", seed=77 + len(name), randomize_seed=False, width=576, height=1024, num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False, api_name="/infer")
            p = r[0]; Image.open(p["path"] if isinstance(p, dict) else p).convert("RGB").save(out / f"{name}.jpg", quality=95); print("HEARD", name, "ok", round(time.time() - t0), "s left", left(tok), flush=True); break
        except Exception as e:  # noqa: BLE001
            print("HEARD", name, type(e).__name__, str(e)[:160].replace("\n", " "), left(tok), flush=True)
            if k + 1 < len(acc): k += 1; tok = acc[k]; client = Client("black-forest-labs/FLUX.2-klein-4B", token=tok, verbose=False)
