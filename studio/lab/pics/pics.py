"""Test only: pictures by FLUX.2 klein 4B (Apache-2.0) on the free Kaggle GPU, a way that has no daily picture count.
python studio/lab/pics/pics.py STUDIO_OF_MAIN OUT"""
import ast, base64, json, os, re, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import gpu_clip
here, out = Path(__file__).resolve().parent, Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
src = (here.parent / "kumbh.py").read_text(encoding="utf-8"); got = {}
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and node.targets[0].id in ("LOOK", "PICS"):
        got[node.targets[0].id] = ast.literal_eval(node.value)
FILM = " High-end 3D animated feature film still, soft cinematic light with depth, rich detail, vertical composition, faces in the upper half, calm lower third. No text, no letters, no logos."
HUT = " The place is a cosy mud-walled kitchen in ancient India with brass pots, a clay stove and morning sun through a small window."
H = "the baby monkey god on the left of image 1 (same face, fur, golden crown, red dhoti)"
A = "the mother on the right of image 1 (same face, same red and gold saree)"
L = "Indian boondi laddoo sweet, a golden-orange ball the size of a small fist, pressed together from hundreds of tiny shiny gram-flour pearls, bumpy, with pistachio slivers"
PH = " Photorealistic cinematic film still, vertical composition, Indian setting, dramatic warm light, rich colour, face and main subject in the upper half, calm dark lower third, no text, no letters, no watermark."
M = "an Indian man about thirty five with a moustache and a mustard yellow kurta"
W = "his wife about thirty in a teal green saree with a red bindi"
JOBS = [("vrish-a", [], "A radiant glowing white planet Venus floats like a royal traveller between two huge golden palace gates standing among the stars, one gate closing behind it, the other opening with warm light, deep violet night sky." + PH),
        ("vrish-b", [], "A magnificent white bull with golden horns and a marigold garland stands on a hill at night, a very bright white star shines exactly above its head, village lamps far below." + PH),
        ("vrish-c", [], "Close-up of " + M + " looking up from his doorway at night, eyes wide with curiosity, soft white starlight on his face, a clay lamp beside him." + PH),
        ("vrish-d", [], M[0].upper() + M[1:] + " sits on the floor at his old mother's feet in the courtyard of a village house, both laugh over two steel cups of tea, warm morning light, she wears a white and gold saree." + PH),
        ("vrish-e", [], M[0].upper() + M[1:] + " stands on a small wooden ladder and paints the front door of his own house bright blue, happy, his old mother in a white and gold saree watches from the step, morning sun." + PH),
        ("vrish-f", [], "Three heavenly bodies, small red Mars, the giant striped planet Jupiter and a bright moon, glow close together above a cosy small Indian house with a lit window at night." + PH),
        ("vrish-g", [], M[0].upper() + M[1:] + " at a shop counter holds a few banknotes in his hand and thinks for a moment before giving them, evening lamp light, calm face." + PH),
        ("vrish-h", [], "At night on a house terrace with strings of small lights: " + M + " gives a small string of jasmine flowers to " + W + ", she smiles shyly in surprise, a very bright white star shines above them." + PH),
        ("vrish-i", [], "Goddess Lakshmi, fair, serene and smiling, golden crown, red and gold saree, seated on a pink lotus on calm water at night, soft golden glow, two hands in blessing and lotuses in the other two, one bright white star above." + PH)]
KERNEL = r'''
import base64, gc, io, json, pathlib, subprocess, sys, time, traceback
out = pathlib.Path("/kaggle/working"); report = {"clips": {}}; t0 = time.time()
try:
    import urllib.request       # an account without a verified phone has no internet and no GPU: say so at once, then the common one is tried
    try: urllib.request.urlopen("https://huggingface.co/api/models?limit=1", timeout=20).read()
    except Exception as exc: raise RuntimeError("Could not resolve host: no internet in this notebook: " + repr(exc)[:150])
    for pkgs in (["diffusers>=0.37", "transformers>=4.56", "accelerate", "safetensors"],):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", *pkgs], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("pip: " + r.stderr[-600:])
    import torch
    from PIL import Image
    from diffusers import Flux2KleinPipeline
    report["gpu"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16)
    pipe.vae.enable_tiling(); pipe.vae.enable_slicing(); pipe.enable_model_cpu_offload(); report["load_seconds"] = round(time.time() - t0)
    have = {k: Image.open(io.BytesIO(base64.b64decode(v))).convert("RGB") for k, v in REFS.items()}
    for n, (name, refs, prompt) in enumerate(JOBS):
        t1 = time.time()
        try:
            kw = {"image": [have[r] for r in refs]} if refs else {}
            im = pipe(prompt=prompt, height=1344, width=768, num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(SEED + n), **kw).images[0]
            im.save(out / (name + ".jpg"), quality=94); report["clips"][name] = {"ok": True, "seconds": round(time.time() - t1)}
        except Exception as exc:
            pipe.maybe_free_model_hooks(); report["clips"][name] = {"ok": False, "error": (type(exc).__name__ + ": " + str(exc))[:300]}; gc.collect(); torch.cuda.empty_cache()
        (out / "report.json").write_text(json.dumps(report))
    report["ok"] = True
except Exception as exc:
    report.update(ok=False, error=(type(exc).__name__ + ": " + str(exc))[:800], trace=traceback.format_exc()[-2500:])
report["total_seconds"] = round(time.time() - t0); (out / "report.json").write_text(json.dumps(report, indent=1)); print(json.dumps(report)[:3000])
'''
refs = {k: base64.b64encode(p.read_bytes()).decode() for k, p in (("ref", here.parents[1] / "assets/bal-hanuman-ref.png"), ("anjana", here / "anjana.jpg"), ("both", here / "both.jpg"))}
rep = gpu_clip.run([(n, b"", p) for n, _, p in JOBS], f"sanatan-pics-{os.environ['GITHUB_RUN_ID']}", out / "k", time.monotonic() + 3300,
                   source=f"JOBS = {JOBS!r}\nREFS = {refs!r}\nSEED = 610\n" + KERNEL, what="pictures")
print("HEARD", json.dumps(rep)[:3500], flush=True)
if not list((out / "k").glob("*.jpg")):
    sys.exit(1)
