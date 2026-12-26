"""Pictures and voices for one Short of one channel, with that channel's own free keys (never YouTube).  python studio/lab/day/day.py khoj|quiz OUT
{channel}.json: {"pics": {name: [reference or "", text]}, "seeds": [..], "tail": "", "talks": [{"name","how","text","voices":{speaker:voice},"takes":2}]}; "todo" names what to make, empty = all"""
import base64, io, json, os, re, sys, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path.insert(0, str(here.parents[1]))
from PIL import Image
import makeover_stages
ch, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); J = json.loads((here / f"{ch}.json").read_text()); todo = J.get("todo") or []
def pic(job):
    name, (ref, text), seed = job
    for _ in range(3):
        try:
            form = {"prompt": text + J["tail"], "width": "768", "height": "1344", "seed": str(seed)}
            for k, r in enumerate(ref.split("+") if ref else []): form[f"input_image_{k}"] = (here / "ref" / r).read_bytes()     # "a.jpg+b.jpg": two references
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"{name}-{seed}.jpg", quality=94); return f"PIC {name} {seed} ok"
        except Exception as e: err = str(e)[:150]  # noqa: BLE001,E701
    return f"PIC {name} {seed} {err}"
def talk(job):
    t, n = job; err = ""
    for m in ("gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in t["voices"].items()]
            body = {"contents": [{"parts": [{"text": t["how"] + t["text"]}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": ({"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}} if len(sp) > 1 else {"voiceConfig": sp[0]["voiceConfig"]})}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=170))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"]); f = out / f"{t['name']}-{n}.wav"
            if raw[:4] == b"RIFF": f.write_bytes(raw)
            else: w = wave.open(str(f), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"TALK {f.name} {m} {len(raw) / 48000:.1f}s"
        except Exception as e: err += f" {m} {type(e).__name__} {getattr(e, 'code', '')}"  # noqa: BLE001,E701
    return f"TALK {t['name']} {n}{err}"
pics = [(k, v, s) for k, v in J["pics"].items() if not todo or k in todo for s in J["seeds"]]; talks = [(t, n) for t in J["talks"] if not todo or t["name"] in todo for n in range(1, t.get("takes", 2) + 1)]
with ThreadPoolExecutor(3) as a, ThreadPoolExecutor(2) as b:
    x, y = a.map(pic, pics), b.map(talk, talks); print("\n".join([*x, *y]), flush=True)
