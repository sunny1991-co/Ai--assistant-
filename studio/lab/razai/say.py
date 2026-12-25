"""Test only: Yashoda maa calls from outside the picture, free Google voices.  python studio/lab/razai/say.py OUT"""
import base64, json, os, re, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_SANATAN"]
HOW = """# AUDIO PROFILE
Yashoda: a loving village mother about thirty five, warm, lively, a little out of breath, laughs easily.
## THE SCENE
A cold winter morning in Vrindavan. She is in the next room and hears the two little ones quarrel over a quilt again. Natural everyday Hindi, like a real mother at home, never an announcer, never theatre.
### DIRECTOR'S NOTES
Line 1: calls out loud and quick, scolding but amused, 'phir se' stretched. Pause of one second. Line 2: firm, short. Pause of one second. Line 3: surprised, breaks into a warm laugh. Pause of one second. Line 4: melting with love, playful.
#### TRANSCRIPT
"""
TEXT = """कान्हा! फिर से राधा की रज़ाई ले ली?

वापस करो! अभी!

अरे... अभी तो लड़ रहे थे, अब दोनों हँस रहे हैं!

नटखट कहीं का!"""
def take(job):
    n, voice = job
    for m in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": (out / f"razai-{n}.wav").write_bytes(raw)
            else:
                w = wave.open(str(out / f"razai-{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"HEARD {n} {voice} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", n, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:400].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {n} none"
with ThreadPoolExecutor(2) as p: print("\n".join(p.map(take, [(1, "Sulafat"), (2, "Vindemiatrix"), (3, "Gacrux")])), flush=True)
# takes of 25 Dec, 13:32 IST
