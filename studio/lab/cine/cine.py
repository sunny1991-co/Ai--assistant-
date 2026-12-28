"""Test only: Wan 2.2 A14B (Apache-2.0) with the four-step light weights on Kaggle's two free T4s: one half of the model on each card.  python studio/lab/cine/cine.py STUDIO_OF_MAIN OUT"""
import json, os, sys, time
from pathlib import Path
sys.path[:0] = [sys.argv[1], str(Path(__file__).resolve().parent)]
import gpu_clip
from shots import JOBS
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
KERNEL = r'''
import base64, gc, io, json, os, pathlib, shutil, subprocess, sys, time, traceback
os.environ["HF_HOME"] = "/tmp/hf"; os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
out = pathlib.Path("/kaggle/working"); report = {"clips": {}}; t0 = time.time()
def say(k, v=None): report[k] = v if v is not None else round(time.time() - t0); (out / "report.json").write_text(json.dumps(report)); print(k, report[k], flush=True)
try:
    import urllib.request
    try: urllib.request.urlopen("https://huggingface.co/api/models?limit=1", timeout=20).read()
    except Exception as exc: raise RuntimeError("Could not resolve host: no internet in this notebook: " + repr(exc)[:150])
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.37", "transformers>=4.56", "accelerate", "peft", "gguf", "safetensors", "sentencepiece", "ftfy", "imageio", "imageio-ffmpeg"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("pip: " + r.stderr[-600:])
    import torch, torch.nn.functional as F
    from PIL import Image
    from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanTransformer3DModel, GGUFQuantizationConfig, FlowMatchEulerDiscreteScheduler
    from diffusers.utils import export_to_video
    from transformers import AutoTokenizer, UMT5EncoderModel
    from accelerate.hooks import AlignDevicesHook, add_hook_to_module
    from huggingface_hub import hf_hub_download
    say("gpus", torch.cuda.device_count()); REPO = "Wan-AI/Wan2.2-I2V-A14B-Diffusers"
    enc = UMT5EncoderModel.from_pretrained(REPO, subfolder="text_encoder", torch_dtype=torch.bfloat16).to("cuda:0").eval(); tok = AutoTokenizer.from_pretrained(REPO, subfolder="tokenizer"); words = {}
    with torch.no_grad():
        for name, _, prompt in JOBS:
            t = tok([prompt], padding="max_length", max_length=512, truncation=True, return_attention_mask=True, return_tensors="pt").to("cuda:0"); n = int(t.attention_mask.sum()); e = enc(t.input_ids, t.attention_mask).last_hidden_state; e[:, n:] = 0; words[name] = e.float().cpu()
    del enc; gc.collect(); torch.cuda.empty_cache(); say("encoded")
    def half(side, sub, dev):
        f = hf_hub_download("QuantStack/Wan2.2-I2V-A14B-GGUF", f"{side}Noise/Wan2.2-I2V-A14B-{side}Noise-Q4_K_S.gguf")
        m = WanTransformer3DModel.from_single_file(f, quantization_config=GGUFQuantizationConfig(compute_dtype=torch.float16), config=REPO, subfolder=sub, torch_dtype=torch.float16); say("read_" + side); return m
    vae = AutoencoderKLWan.from_pretrained(REPO, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline(tokenizer=None, text_encoder=None, vae=vae, transformer=half("High", "transformer", 0), transformer_2=half("Low", "transformer_2", 1), scheduler=FlowMatchEulerDiscreteScheduler(shift=5.0), image_encoder=None, image_processor=None, boundary_ratio=.9)
    L = "Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1/"
    pipe.load_lora_weights("lightx2v/Wan2.2-Lightning", weight_name=L + "high_noise_model.safetensors", adapter_name="h"); pipe.load_lora_weights("lightx2v/Wan2.2-Lightning", weight_name=L + "low_noise_model.safetensors", adapter_name="l", load_into_transformer_2=True); say("lora")
    pipe.transformer.to("cuda:0"); pipe.transformer_2.to("cuda:1"); vae.to("cuda:0"); vae.enable_tiling()
    add_hook_to_module(pipe.transformer_2, AlignDevicesHook(execution_device="cuda:1", io_same_device=True)); pipe.set_progress_bar_config(disable=True); say("ready")
    for name, b64, _ in JOBS:
        t1 = time.time()
        if t1 - t0 > LIMIT: report["clips"][name] = {"ok": False, "error": "no time left"}; continue
        try:
            im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
            with torch.no_grad():
                z = pipe(image=im, prompt_embeds=words[name].to("cuda:0", torch.float16), height=480 if im.width > im.height else 832, width=832 if im.width > im.height else 480, num_frames=FRAMES, num_inference_steps=4, guidance_scale=1.0, guidance_scale_2=1.0, output_type="latent", generator=torch.Generator("cpu").manual_seed(SEED)).frames
                t2 = time.time(); bad = bool(torch.isnan(z).any()); torch.save(z.cpu(), "/tmp/z.pt")
                def dec():
                    y = z.to("cuda:0", torch.float32); mean = torch.tensor(vae.config.latents_mean).view(1, -1, 1, 1, 1).to(y); std = torch.tensor(vae.config.latents_std).view(1, -1, 1, 1, 1).to(y); return vae.decode(y * std + mean, return_dict=False)[0].cpu()
                try: v = dec()
                except torch.OutOfMemoryError: gc.collect(); torch.cuda.empty_cache(); pipe.transformer.to("cpu"); torch.cuda.empty_cache(); v = dec(); torch.cuda.empty_cache(); pipe.transformer.to("cuda:0")
            fr = ((v[0].permute(1, 2, 3, 0).float() / 2 + .5).clamp(0, 1) * 255).round().byte().numpy(); export_to_video([Image.fromarray(x) for x in fr], str(out / f"{name}.mp4"), fps=16, quality=9)
            report["clips"][name] = {"ok": not bad, "nan": bad, "seconds": round(time.time() - t1), "steps": round(t2 - t1), "peak": [round(torch.cuda.max_memory_allocated(i) / 2**30, 1) for i in (0, 1)]}
        except Exception as exc:
            report["clips"][name] = {"ok": False, "error": (type(exc).__name__ + ": " + str(exc))[:300], "trace": traceback.format_exc()[-1500:]}; gc.collect(); torch.cuda.empty_cache()
        say("last", name)
        if len(report["clips"]) == 2 and not any(c["ok"] for c in report["clips"].values()): break
    report["ok"] = True
except Exception as exc:
    report.update(ok=False, error=(type(exc).__name__ + ": " + str(exc))[:800], trace=traceback.format_exc()[-2500:])
report["total_seconds"] = round(time.time() - t0); (out / "report.json").write_text(json.dumps(report, indent=1)); print(json.dumps(report)[:3000])
'''
DAY = os.environ.get("CINE_DAY"); GET = json.loads((Path(__file__).resolve().parents[1] / "day" / f"{DAY}-cine.json").read_text()).get("get", {}).get(os.environ.get("CINE_BATCH", "")) if DAY else None
if GET:                                                     # "get": {"l": "RUNID"}: a run that finished after we stopped waiting, only fetch it
    u = gpu_clip.credentials(); h = f"{u}/{DAY}-cine{os.environ['CINE_BATCH']}-{GET}"
    for _ in range(110):
        st = gpu_clip.status(h); print(gpu_clip.hide(st, u), flush=True)
        if "running" not in st and "queued" not in st: break
        time.sleep(60)
    print("HEARD", json.dumps(gpu_clip.fetch(h, out / "k", u))[:6000], flush=True); sys.exit(0 if list((out / "k").glob("*.mp4")) else 1)
if not JOBS: print('nothing left for Kaggle'); sys.exit(0)
for turn in range(int(os.environ.get('CINE_TURNS', 45))):         # both free sessions busy: wait for one instead of giving up (26 Dec)
    rep = gpu_clip.run([(n, b"", p) for n, _, p in JOBS], f"{os.environ.get('CINE_DAY') or 'sanatan'}-cine{os.environ.get('CINE_BATCH', '')}-{os.environ['GITHUB_RUN_ID']}", out / "k", time.monotonic() + int(os.environ.get('CINE_WAIT', 6000)), source=f"JOBS = {JOBS!r}\nSEED = 11\nFRAMES = {int(os.environ.get('CINE_FRAMES') or 49)}\nLIMIT = {os.environ.get('CINE_LIMIT', 2900)}\n" + KERNEL, what="clips")
    if rep.get("state") != "push-failed" or "Maximum batch" not in json.dumps(rep): break
    print("both sessions busy", turn, flush=True); time.sleep(120)
print("HEARD", json.dumps(rep)[:6000], flush=True)
if not list((out / "k").glob("*.mp4")): sys.exit(1)
