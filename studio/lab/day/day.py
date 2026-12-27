"""Pictures and voices for one Short of one channel, with that channel's own free keys (never YouTube).  python studio/lab/day/day.py khoj|quiz OUT
{channel}.json: {"pics": {name: [reference or "", text]}, "seeds": [..], "tail": "", "talks": [{"name","how","text","voices":{speaker:voice},"takes":2}]}; "todo" names what to make, empty = all"""
import base64, io, json, os, re, sys, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
here = Path(__file__).resolve().parent; sys.path.insert(0, str(here.parents[1]))
from PIL import Image
import makeover_stages
ch, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); J = json.loads((here / f"{ch}.json").read_text()); todo = J.get("todo") or []
HF = [t for t in (os.environ.get("HF_TOKEN_CHANNEL"), os.environ.get("HF_TOKEN")) if t]; CL = {}; LOCK = Lock(); USED = []
GEM = [k for k in (os.environ.get("GEMINI_API_KEY"), os.environ.get("GEMINI_API_KEY_COMMON")) if k]      # own first, then the common one: the voices stay the same
def pic(job):
    name, (ref, text), seed = job
    for _ in range(3):
        try:
            form = {"prompt": text + J["tail"], "width": "1344" if J.get("wide") else "768", "height": "768" if J.get("wide") else "1344", "seed": str(seed)}
            for k, r in enumerate(ref.split("+") if ref else []): form[f"input_image_{k}"] = (here / "ref" / r).read_bytes()     # "a.jpg+b.jpg": two references
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"{name}-{seed}.jpg", quality=94); return f"PIC {name} {seed} ok"
        except Exception as e: err = str(e)[:150]  # noqa: BLE001,E701
    with LOCK: more = hf_pic(name, ref, text + J["tail"], seed)
    return more or f"PIC {name} {seed} LEFT for the Kaggle GPU (day/gpu-pics.txt): {err}"
def hf_pic(name, ref, text, seed):
    """Cloudflare's day is used up: the same picture model on Hugging Face, the channel's own account, then the common one."""
    for t in list(HF):
        if len(USED) >= 6: break            # Hugging Face also counts runs a day: leave them for the moving clips
        try:
            from gradio_client import Client, handle_file
            if t not in CL: CL[t] = Client("black-forest-labs/FLUX.2-klein-4B", token=t, verbose=False)
            im = [{"image": handle_file(str(here / "ref" / r)), "caption": None} for r in ref.split("+")] if ref else None
            USED.append(name); r = CL[t].predict(prompt=text, input_images=im, mode_choice="Distilled (4 steps)", seed=seed, randomize_seed=False, width=1024 if J.get('wide') else 576, height=576 if J.get('wide') else 1024, num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False, api_name="/infer")
            p = r[0]; Image.open(p["path"] if isinstance(p, dict) else p).convert("RGB").save(out / f"{name}-{seed}.jpg", quality=95); return f"PIC {name} {seed} ok (Hugging Face)"
        except Exception as e:  # noqa: BLE001
            if "quota" in str(e).lower() or "limit" in str(e).lower(): HF.remove(t)
    return ""
def talk(job):
    t, n = job; err = ""
    for m, key in [(m, k) for k in GEM for m in ("gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts")]:
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in t["voices"].items()]
            body = {"contents": [{"parts": [{"text": t["how"] + t["text"]}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": ({"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}} if len(sp) > 1 else {"voiceConfig": sp[0]["voiceConfig"]})}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={key}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=170))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"]); f = out / f"{t['name']}-{n}.wav"
            if raw[:4] == b"RIFF": f.write_bytes(raw)
            else: w = wave.open(str(f), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"TALK {f.name} {m} {len(raw) / 48000:.1f}s"
        except Exception as e: err += f" {m} {type(e).__name__} {getattr(e, 'code', '')}"  # noqa: BLE001,E701
    return f"TALK {t['name']} {n}{err}"
pics = [(k, v, s) for k, v in J["pics"].items() if not todo or k in todo for s in J["seeds"]]; talks = [(t, n) for t in J["talks"] if not todo or t["name"] in todo for n in range(1, t.get("takes", 2) + 1)]
with ThreadPoolExecutor(3) as a, ThreadPoolExecutor(2) as b:
    x, y = a.map(pic, pics), b.map(talk, talks); print("\n".join([*x, *y]), flush=True)
