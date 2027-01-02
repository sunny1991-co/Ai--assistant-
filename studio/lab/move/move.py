"""Test only: real motion for the laddoo pictures by LTX-Video on the free Kaggle GPUs (both T4s at once), so it does not wait for
the Hugging Face daily runs.  python studio/lab/move/move.py STUDIO_OF_MAIN OUT"""
import base64, json, os, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import gpu_clip
here, out = Path(__file__).resolve().parent, Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
TAIL = " Smooth natural lively motion, expressive character animation, stable face and clothes, high-end 3D animated feature film, soft light, slow steady camera."
SAY = {1: "The mother in a red saree looks down at the empty plate, then lifts her head with widening shocked eyes and an open mouth, turning her head left and right searching.",
       2: "The little monkey god with stuffed cheeks chews quickly, then quickly shakes his head from side to side to say no, his eyes wide and innocent, his ears wiggle.",
       3: "The mother bends forward and wags her pointing finger at the little monkey god's mouth, he looks up at her and touches his mouth with his hand.",
       4: "The little monkey god waves his raised hand towards the window and grins, leaves fly in through the window and the curtain blows in the wind.",
       5: "The camera glides slowly forward low over the ground along the trail of round orange laddoos towards the sunny forest, leaves and grass sway, dust shines in the sunlight.",
       6: "The little monkey god hands a round orange laddoo to the small hungry monkey, who takes it and eats happily, the small monkeys nibble.",
       7: "The little monkey god shyly lifts the round orange laddoo towards the viewer with both hands, blinks his shining eyes and smiles softly.",
       8: "The mother hugs the little monkey god tighter and gently rocks him, she smiles and strokes his head, he snuggles into her, leaves drift in golden light."}
pics = {int(p.stem.split("-")[-1]): p for p in sorted(here.glob("ladoo-*.webp"))}
JOBS = [(str(k), base64.b64encode(p.read_bytes()).decode(), SAY[k] + TAIL) for k, p in sorted(pics.items(), key=lambda x: [2, 4, 6, 7, 1, 8, 3, 5].index(x[0]))]   # those that need motion most come first
KERNEL = r'''
import base64, gc, io, json, pathlib, subprocess, sys, threading, time, traceback
out = pathlib.Path("/kaggle/working"); report = {"clips": {}}; t0 = time.time()
try:
    import urllib.request       # an account without a verified phone has no internet and no GPU: say so at once, then the common one is tried
    try: urllib.request.urlopen("https://huggingface.co/api/models?limit=1", timeout=20).read()
    except Exception as exc: raise RuntimeError("Could not resolve host: no internet in this notebook: " + repr(exc)[:150])
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.37", "transformers>=4.56", "accelerate", "safetensors", "sentencepiece", "imageio", "imageio-ffmpeg"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("pip: " + r.stderr[-600:])
    import torch, torch.nn.functional as F
    from PIL import Image
    sdpa = F.scaled_dot_product_attention       # a T4 has no saving attention for bfloat16 (11 GB at once): run it in float16, where it has
    def light(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, **kw):
        if query.dtype != torch.bfloat16 or query.shape[-2] < 1500: return sdpa(query, key, value, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal, **kw)
        m = attn_mask.half() if attn_mask is not None and attn_mask.dtype == torch.bfloat16 else attn_mask
        return sdpa(query.contiguous().half(), key.contiguous().half(), value.contiguous().half(), attn_mask=m, dropout_p=dropout_p, is_causal=is_causal, **kw).to(torch.bfloat16)
    F.scaled_dot_product_attention = light
    from diffusers import LTXConditionPipeline
    from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
    from diffusers.utils import export_to_video, load_video
    REPO = "Lightricks/LTX-Video-0.9.5"; NEG = "worst quality, blurry, jittery, distorted, deformed face, extra limbs, morphing, text, watermark, static"
    enc = LTXConditionPipeline.from_pretrained(REPO, transformer=None, vae=None, torch_dtype=torch.bfloat16); enc.text_encoder.to("cuda:0"); words = {}
    with torch.no_grad():
        for name, _, prompt in JOBS: words[name] = [x.cpu() if x is not None else None for x in enc.encode_prompt(prompt, NEG, device="cuda:0")]
    del enc; gc.collect(); torch.cuda.empty_cache(); report["encoded"] = round(time.time() - t0)
    N = torch.cuda.device_count(); report["gpus"] = N; pipes = [LTXConditionPipeline.from_pretrained(REPO, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16).to(f"cuda:{i}") for i in range(N)]
    for p in pipes: p.vae.enable_tiling(); p.set_progress_bar_config(disable=True)
    report["load_seconds"] = round(time.time() - t0)

    def work(i):
        for name, b64, _ in JOBS[i::N]:
            t1 = time.time()
            if t1 - t0 > 2300: report['clips'][name] = {'ok': False, 'error': 'no time left'}; continue
            try:
                pipes[i].transformer.to(f'cuda:{i}')
                im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB").resize((512, 896), Image.LANCZOS); a, am, b, bm = [x.to(f"cuda:{i}") for x in words[name]]
                buf = out / f"_{name}.mp4"; export_to_video([im], str(buf), fps=24); cond = LTXVideoCondition(video=load_video(str(buf)), frame_index=0); buf.unlink()
                fr = pipes[i](conditions=[cond], prompt_embeds=a, prompt_attention_mask=am, negative_prompt_embeds=b, negative_prompt_attention_mask=bm, width=512, height=896, num_frames=65, num_inference_steps=25, output_type='latent', guidance_scale=3.0,
                              decode_timestep=0.05, decode_noise_scale=0.025, image_cond_noise_scale=0.025, generator=torch.Generator("cpu").manual_seed(SEED)).frames
                t2 = time.time(); torch.save(fr.cpu(), out / f"{name}.pt")
                # the picture decoder alone needs 9 GB: the big model leaves the card first (24 Dec: every clip was lost at this last step)
                pipes[i].transformer.to("cpu"); gc.collect(); torch.cuda.empty_cache(); v = pipes[i].vae
                with torch.no_grad():
                    z = fr.to(f"cuda:{i}", v.dtype)
                    z = pipes[i]._denormalize_latents(z, v.latents_mean, v.latents_std, v.config.scaling_factor); g = torch.Generator("cpu").manual_seed(SEED)
                    ts = None
                    if v.config.timestep_conditioning:
                        n = torch.randn(z.shape, generator=g).to(z.device, z.dtype); z = .975 * z + .025 * n; ts = torch.tensor([.05], device=z.device, dtype=z.dtype)
                    fr = pipes[i].video_processor.postprocess_video(v.decode(z, ts, return_dict=False)[0], output_type="pil")[0]
                export_to_video(fr, str(out / f"{name}.mp4"), fps=24, quality=9); report["clips"][name] = {"ok": True, "seconds": round(time.time() - t1), "steps": round(t2 - t1)}
            except Exception as exc:
                report["clips"][name] = {"ok": False, "error": (type(exc).__name__ + ": " + str(exc))[:300], "trace": traceback.format_exc()[-1800:]}; gc.collect(); torch.cuda.empty_cache()
            (out / "report.json").write_text(json.dumps(report))
    ts = [threading.Thread(target=work, args=(i,)) for i in range(N)]; [t.start() for t in ts]; [t.join() for t in ts]
    report["ok"] = True
except Exception as exc:
    report.update(ok=False, error=(type(exc).__name__ + ": " + str(exc))[:800], trace=traceback.format_exc()[-2500:])
report["total_seconds"] = round(time.time() - t0); (out / "report.json").write_text(json.dumps(report, indent=1)); print(json.dumps(report)[:3000])
'''
rep = gpu_clip.run([(n, b"", p) for n, _, p in JOBS], f"sanatan-move-{os.environ['GITHUB_RUN_ID']}", out / "k", time.monotonic() + 3300, source=f"JOBS = {JOBS!r}\nSEED = 7\n" + KERNEL, what="clips")
print("HEARD", json.dumps(rep)[:3500], flush=True)
if not list((out / "k").glob("*.mp4")):
    sys.exit(1)
