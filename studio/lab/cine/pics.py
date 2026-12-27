"""Pictures without the daily limit: FLUX.2 klein 4B (Apache-2.0, the same model as Cloudflare's) on Kaggle's free T4s (never YouTube).  python studio/lab/cine/pics.py STUDIO_OF_MAIN khoj|quiz OUT
Same {channel}.json as day.py: "pics", "seeds", "tail", "todo"."""
import base64, io, json, os, sys, time
from pathlib import Path
day = Path(__file__).resolve().parents[1] / "day"; sys.path.insert(0, sys.argv[1])
import gpu_clip
from PIL import Image
ch, out = sys.argv[2], Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True); J = json.loads((day / f"{ch}.json").read_text()); todo = J["todo"]
JOBS = [(k, *J["pics"][k], s) for s in J["seeds"] for k in todo if k in J["pics"]]; REFS = {}
for r in [x for j in JOBS for x in j[1].split("+")]:      # "a.jpg+b.jpg": several references
    if r and r not in REFS:
        im = Image.open(day / "ref" / r).convert("RGB"); im.thumbnail((768, 1344)); b = io.BytesIO(); im.save(b, "JPEG", quality=84); REFS[r] = base64.b64encode(b.getvalue()).decode()
KERNEL = r'''
import base64, gc, io, json, os, pathlib, subprocess, sys, time, traceback
os.environ["HF_HOME"] = "/tmp/hf"; os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
out = pathlib.Path("/kaggle/working"); report = {"clips": {}}; t0 = time.time()
def save(): (out / "report.json").write_text(json.dumps(report, indent=1))
try:
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.37", "transformers>=4.56", "accelerate", "safetensors", "sentencepiece"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("pip: " + r.stderr[-600:])
    import torch
    from PIL import Image
    import torch.nn.functional as F                       # a T4 has no memory-saving attention for bfloat16, only for float32
    plain = F.scaled_dot_product_attention
    def lean(query, key, value, attn_mask=None, *a, **kw):
        if attn_mask is not None and attn_mask.is_floating_point(): attn_mask = attn_mask.float()
        return plain(query.float(), key.float(), value.float(), attn_mask, *a, **kw).to(query.dtype)
    F.scaled_dot_product_attention = torch.nn.functional.scaled_dot_product_attention = lean
    from diffusers import Flux2KleinPipeline
    pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16); report["loaded"] = round(time.time() - t0)
    pipe.text_encoder.to("cuda:0"); words = {}
    with torch.no_grad():
        for name, _, text, _ in JOBS:
            if name not in words: words[name] = pipe.encode_prompt(prompt=text + TAIL, device="cuda:0")[0].cpu()
    pipe.text_encoder = None; gc.collect(); torch.cuda.empty_cache(); pipe.transformer.to("cuda:0"); pipe.vae.to("cuda:0"); pipe.set_progress_bar_config(disable=True); report["encoded"] = round(time.time() - t0); save()
    for name, ref, _, seed in JOBS:
        t1 = time.time(); key = f"{name}-{seed}"
        if t1 - t0 > LIMIT: report["clips"][key] = {"ok": False, "error": "no time left"}; continue
        try:
            kw = {"image": [Image.open(io.BytesIO(base64.b64decode(REFS[x]))).convert("RGB") for x in ref.split("+")]} if ref else {}
            with torch.no_grad(): im = pipe(prompt_embeds=words[name].to("cuda:0"), height=H, width=W, guidance_scale=1.0, num_inference_steps=4, generator=torch.Generator("cpu").manual_seed(seed), **kw).images[0]
            im.save(out / f"{key}.jpg", quality=94); report["clips"][key] = {"ok": True, "seconds": round(time.time() - t1)}
        except Exception as exc: report["clips"][key] = {"ok": False, "error": (type(exc).__name__ + ": " + str(exc))[:300]}; gc.collect(); torch.cuda.empty_cache()
        save()
        if len(report["clips"]) == 2 and not any(c["ok"] for c in report["clips"].values()): break
    report["ok"] = any(c["ok"] for c in report["clips"].values())
except Exception as exc:
    report.update(ok=False, error=(type(exc).__name__ + ": " + str(exc))[:800], trace=traceback.format_exc()[-2500:])
report["total_seconds"] = round(time.time() - t0); save(); print(json.dumps(report)[:3000])
'''
if os.environ.get("GET"):                                   # a run that finished after we stopped waiting: only fetch it
    u = gpu_clip.credentials(); h = f"{u}/{ch}-pics-{os.environ['GET']}"
    for _ in range(150):
        st = gpu_clip.status(h); print(gpu_clip.hide(st, u), flush=True)
        if "running" not in st and "queued" not in st: break
        time.sleep(45)
    print("HEARD", json.dumps(gpu_clip.fetch(h, out, u))[:5000], flush=True); sys.exit(0 if list(out.glob("*.jpg")) else 1)
for turn in range(40):         # both free sessions busy: wait for one
    rep = gpu_clip.run([(n, b"", t) for n, _, t, _ in JOBS], f"{ch}-pics-{os.environ['GITHUB_RUN_ID']}", out, time.monotonic() + 3600, source=f"JOBS = {JOBS!r}\nREFS = {REFS!r}\nTAIL = {J['tail']!r}\nLIMIT = 2900\nW, H = {(1344, 768) if J.get('wide') else (768, 1344)}\n" + KERNEL, what="clips")
    if rep.get("state") != "push-failed" or "Maximum batch" not in json.dumps(rep): break
    print("both sessions busy", turn, flush=True); time.sleep(90)
print("HEARD", json.dumps(rep)[:5000], flush=True)
if not list(out.glob("*.jpg")): sys.exit(1)
