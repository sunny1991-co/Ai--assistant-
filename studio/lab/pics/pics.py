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
JOBS = [("mesh-g", [], "Night sky above a dark silhouetted Indian hill temple, three heavenly bodies close together in a row: on the left a small glowing red planet Mars, in the middle the giant planet Jupiter with clear cream and orange bands and its great red spot, on the right a bright full moon. Deep blue and crimson sky, golden light rays." + got["LOOK"]),
        ("mesh-k", [], "Hanuman ji of Hindu tradition with his vanara face: noble monkey face with a rounded muzzle, kind eyes and short golden-brown fur, long tail curving up behind him, golden crown, a big golden mace on his shoulder, one hand raised in blessing, saffron dhoti, flower garland, golden halo, glowing saffron sky at dawn." + got["LOOK"])]
FILM = (" High-end 3D animated feature film still, soft cinematic light with depth, rich detail, vertical composition, faces in the upper half, calm lower third. No text, no letters, no logos.")
HUT = " The place is a cosy mud-walled kitchen in ancient India with brass pots, a clay stove and morning sun through a small window."
H = "the baby monkey god from image 1 (same face, fur, golden crown, red dhoti)"
A = "the mother from image 2 (same face, same red and gold saree)"
JOBS += [("ladoo-1", ["anjana"], "The mother from image 1 (same face, same red and gold saree) holds a big empty brass plate with only crumbs on it and stares at it with a shocked open mouth and wide eyes, funny expression." + HUT + FILM),
         ("ladoo-2", ["ref"], "The baby monkey god from image 1 (same face, fur, golden crown, red dhoti) sits on the floor with both cheeks stuffed full and yellow laddoo crumbs all around his mouth, hands hidden behind his back, big innocent eyes, very funny guilty face, close shot." + HUT + FILM),
         ("ladoo-3", ["ref", "anjana"], f"{A} stands with a hand on her hip, bends down and points at the mouth of {H}, who is small, looks up at her, crumbs around his mouth. She holds back a smile." + HUT + FILM),
         ("ladoo-4", ["ref"], "The baby monkey god from image 1 (same face, fur, golden crown, red dhoti) points up to the open window with one little finger, cheeky grin, crumbs around his mouth, wind blowing leaves and the curtain in." + HUT + FILM),
         ("ladoo-5", ["ref"], "A trail of round yellow laddoos on the ground leads from the open door of a mud hut into a sunny green forest, seen from low above the ground, the nearest laddoo big in front, nobody in the picture." .replace("image 1", "") + FILM),
         ("ladoo-6", ["ref"], "In a sunny forest the baby monkey god from image 1 (same face, fur, golden crown, red dhoti) kneels and gives a yellow laddoo to a thin little hungry monkey, more baby monkeys, a squirrel and small birds around them happily eat laddoos." + FILM),
         ("ladoo-7", ["ref"], "Close shot of the baby monkey god from image 1 (same face, fur, golden crown, red dhoti) in a sunny forest, looking up shyly with shining moist eyes, holding out the last yellow laddoo in both little hands to the viewer." + FILM),
         ("ladoo-8", ["ref", "anjana"], f"{A} kneels in a sunny forest and tenderly hugs {H}, her eyes are wet with happy tears, he smiles with closed eyes, little monkeys behind them, golden light." + FILM)]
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
refs = {k: base64.b64encode(p.read_bytes()).decode() for k, p in (("ref", here.parents[1] / "assets/bal-hanuman-ref.png"), ("anjana", here / "anjana.jpg"))}
rep = gpu_clip.run([(n, b"", p) for n, _, p in JOBS], f"sanatan-pics-{os.environ['GITHUB_RUN_ID']}", out / "k", time.monotonic() + 3300,
                   source=f"JOBS = {JOBS!r}\nREFS = {refs!r}\nSEED = 500\n" + KERNEL, what="pictures")
print("HEARD", json.dumps(rep)[:3500], flush=True)
if not list((out / "k").glob("*.jpg")):
    sys.exit(1)
