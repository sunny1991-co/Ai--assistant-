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
HAAR = " Edit image 1: put on the little monkey god (the one with the golden crown) a thick fresh garland of orange marigold flowers that hangs from his neck over his bare chest down to his belly, and a wide golden necklace with a red ruby above it. "
KEEP = " Everything else stays exactly as in image 1: same face, same eyes, same crown, same pose and hands, same other persons and animals, same laddoos, same background, same light. Only he wears the garland. High-end 3D animated feature film still, no text."
JOBS = [("haar-2", ["l2"], HAAR + "His cheeks stay full and the yellow laddoo crumbs stay around his mouth." + KEEP), ("haar-3", ["l3"], HAAR + "He is the small one on the left; the mother does not change." + KEEP),
        ("haar-4", ["l4"], HAAR + KEEP), ("haar-6", ["l6"], HAAR + "He is the big one on the left; the small monkeys wear nothing." + KEEP),
        ("haar-7", ["l7"], HAAR + "His hands with the round orange laddoo are in front of the garland." + KEEP), ("haar-8", ["l8"], HAAR + "The mother hugs him, so only a part of the garland is seen at his neck and shoulder." + KEEP),
        ("haar-7b", ["l7"], HAAR + "His hands with the round orange laddoo are in front of the garland." + KEEP), ("haar-2b", ["l2"], HAAR + "His cheeks stay full and the yellow laddoo crumbs stay around his mouth." + KEEP)]
ns = {}; q = (here.parent / "papa/pics.py").read_text(); exec(q[q.index('END = "'):q.index("def left(t)")], ns)      # the grown lion daughter and her old father
JOBS = [(n, [r], x) for n, r, x in ns["JOBS"] if n in ("ref2", "p7", "p8", "p9")]; JOBS.insert(1, ("ref2b", JOBS[0][1], JOBS[0][2]))
BOX = "an old Indian wooden treasure box (pitara), bright hand-painted in red, turquoise and marigold yellow with folk flowers and brass corners, its lid just swinging open, strong golden light and tiny glowing sparks bursting out of it"
JOBS += [("logo-a", [], f"Channel icon, square: {BOX}. One single big box in the exact centre, seen from the front, fills most of the frame, simple deep purple-blue background, very clear bold shape that is readable when tiny. High-end 3D animated film look, glossy, rich colour. No text, no letters."),
         ("logo-b", [], f"Channel icon, square, close view from slightly above: {BOX}, a curious friendly pair of big cartoon eyes peeks out of the dark gap under the lid. One single box in the centre, plain warm orange to red background, bold clear shape. High-end 3D animated film look. No text, no letters."),
         ("wide-a", [], f"Very wide banner: {BOX} stands in the exact centre, small in the frame, on a village courtyard at blue dusk; the golden light rises from it and turns into a soft glowing ribbon of tiny shapes, stars, leaves, birds, a small house, a kite, to the left and to the right. Large calm dark blue sky above and calm empty space on both sides. High-end 3D animated film look. No text, no letters, no people.")]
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
    import torch.nn.functional as F
    sdpa = F.scaled_dot_product_attention       # a T4 has no saving attention for bfloat16: float16 has (24 Dec: every edit of a picture was lost to this)
    def light(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, **kw):
        q, k, v = query, key, value
        if q.dtype != torch.bfloat16 or q.shape[-2] < 1500: return sdpa(q, k, v, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal, **kw)
        m = attn_mask.half() if attn_mask is not None and attn_mask.dtype == torch.bfloat16 else attn_mask
        return sdpa(q.contiguous().half(), k.contiguous().half(), v.contiguous().half(), attn_mask=m, dropout_p=dropout_p, is_causal=is_causal, **kw).to(torch.bfloat16)
    F.scaled_dot_product_attention = light
    report["gpu"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16)
    pipe.vae.enable_tiling(); pipe.vae.enable_slicing(); pipe.enable_model_cpu_offload(); report["load_seconds"] = round(time.time() - t0)
    have = {k: Image.open(io.BytesIO(base64.b64decode(v))).convert("RGB") for k, v in REFS.items()}
    for n, (name, refs, prompt) in enumerate(JOBS):
        t1 = time.time()
        try:
            kw = {"image": [have[r] for r in refs]} if refs else {}
            try: big = pipe(prompt=prompt, height=(768 if name[:4] == 'wide' else 1024 if name[:4] == 'logo' else 1344), width=(1344 if name[:4] == 'wide' else 1024 if name[:4] == 'logo' else 768), num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator('cpu').manual_seed(SEED + n), **kw).images[0]
            except torch.cuda.OutOfMemoryError: pipe.maybe_free_model_hooks(); gc.collect(); torch.cuda.empty_cache(); big = None
            im = big or pipe(prompt=prompt, height=(576 if name[:4] == 'wide' else 768 if name[:4] == 'logo' else 1024), width=(1024 if name[:4] == 'wide' else 768 if name[:4] == 'logo' else 576), num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(SEED + n), **kw).images[0]
            have[name] = im; im.save(out / (name + ".jpg"), quality=94); report["clips"][name] = {"ok": True, "seconds": round(time.time() - t1)}
        except Exception as exc:
            pipe.maybe_free_model_hooks(); report["clips"][name] = {"ok": False, "error": (type(exc).__name__ + ": " + str(exc))[:300]}; gc.collect(); torch.cuda.empty_cache()
        (out / "report.json").write_text(json.dumps(report))
    report["ok"] = True
except Exception as exc:
    report.update(ok=False, error=(type(exc).__name__ + ": " + str(exc))[:800], trace=traceback.format_exc()[-2500:])
report["total_seconds"] = round(time.time() - t0); (out / "report.json").write_text(json.dumps(report, indent=1)); print(json.dumps(report)[:3000])
'''
refs = {k: base64.b64encode(p.read_bytes()).decode() for k, p in (("ref", here.parent / "papa/ref.jpg"), ("anjana", here / "anjana.jpg"), ("both", here / "both.jpg"), *((f"l{k}", here / f"l-{k}.webp") for k in (2, 3, 4, 6, 7, 8)))}
refs = {k: v for k, v in refs.items() if any(k in r for _, r, _ in JOBS)}   # Kaggle takes at most 1 MB of source
assert len(repr(refs)) < 950000, len(repr(refs))
rep = gpu_clip.run([(n, b"", p) for n, _, p in JOBS], f"sanatan-pics-{os.environ['GITHUB_RUN_ID']}", out / "k", time.monotonic() + 3300,
                   source=f"JOBS = {JOBS!r}\nREFS = {refs!r}\nSEED = 801\n" + KERNEL, what="pictures")
print("HEARD", json.dumps(rep)[:3500], flush=True)
if not list((out / "k").glob("*.jpg")):
    sys.exit(1)
