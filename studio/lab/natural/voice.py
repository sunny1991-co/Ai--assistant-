"""Test only (owner, 24 Dec: "voice abhi bhi AI jaisi lag rahi hai"): one whole script in ONE breath of acting, not line by line and not
sped up afterwards. Google's free speech model with a spoken direction, beside Sarvam.  python studio/lab/natural/voice.py OUT"""
import base64, json, os, re, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import media
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); J = json.loads((Path(__file__).parent / "say.json").read_text()); TEXT = "\n".join(J["text"]); G = "https://generativelanguage.googleapis.com/v1beta"; KEY = os.environ["GEMINI_API_KEY_SANATAN"]
HOW = J.get("how") or ("You are a warm village temple priest in his fifties from Varanasi, sitting with neighbours and talking to one friend across the table, not reading and not announcing. Real spoken Hindi: "
       "small breaths, uneven rhythm, a smile in the voice, lower and slower for a secret, a real pause after a question, light emphasis only on the word that matters. Never like an advertisement or a news reader. Say only this:\n\n")
def models():
    d = json.load(urllib.request.urlopen(f"{G}/models?pageSize=200&key={KEY}", timeout=60)); return [m["name"].split("/")[-1] for m in d["models"] if "tts" in m["name"]]
try: M = models()
except Exception as e: M = []; print("HEARD models", type(e).__name__, getattr(e, "code", ""))  # noqa: BLE001,E701
print("HEARD models", M, flush=True); ORDER = sorted((m for m in M if "flash" in m), key=lambda m: (-float((re.search(r"(\d+\.?\d*)", m) or [0, 0])[1]), "lite" in m))
def google(voice):
    tag, voice = voice.replace(":", ""), voice.split(":")[0]
    for m in ORDER[:3]:
        for n in range(2):
            try:
                body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
                d = json.load(urllib.request.urlopen(urllib.request.Request(f"{G}/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=180))
                p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; r = int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1]); w = wave.open(str(out / f"{J['name']}-g-{tag}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(r)
                raw = base64.b64decode(p["data"]); w.writeframes(raw); w.close(); return f"HEARD {tag} {m} {len(raw)/2/r:.1f}s"
            except Exception as e:  # noqa: BLE001
                err = f"{m} {type(e).__name__} {getattr(e, 'code', '')} " + (e.read().decode()[:260].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]); print("HEARD", voice, err, flush=True)
                if getattr(e, "code", 0) in (404, 400): break
                time.sleep(25)
    return f"HEARD {voice} none"
def sarvam(job):
    sp, pace, temp = job
    try:
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": TEXT.replace("\n", " "), "target_language_code": "hi-IN", "speaker": sp, "model": "bulbul:v3", "pace": pace, "temperature": temp, "speech_sample_rate": 24000}, {"api-subscription-key": os.environ["SARVAM_API_KEY_SANATAN"]})
        (out / f"{J['name']}-s-{sp}.wav").write_bytes(base64.b64decode(d["audios"][0])); return f"HEARD sarvam {sp} ok"
    except Exception as e: return f"HEARD sarvam {sp} {type(e).__name__} {str(e)[:120]}"  # noqa: BLE001,E701
with ThreadPoolExecutor(3) as p: print("\n".join(p.map(sarvam, [tuple(x) for x in J.get("sarvam", [["gokul", 1.0, .9]])])), flush=True)
with ThreadPoolExecutor(3) as p: print("\n".join(p.map(google, J.get("voices", ["Charon", "Algieba", "Sadaltager"]))), flush=True)
