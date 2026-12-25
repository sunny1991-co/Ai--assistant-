"""Test only: Kanha and Radha quarrel over the quilt and speak for themselves (owner, 25 Dec), two free Google voices in ONE take.  python studio/lab/razai/say.py OUT"""
import base64, json, os, re, sys, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_SANATAN"]
HOW = """# AUDIO PROFILE
Kanha: a playful, cheeky, charming teenager of about sixteen, bright light voice, always on the edge of laughing. Never a baby voice, never a squeaky cartoon.
Radha: a girl of about sixteen, sweet clear voice, hurt and cross, but she cannot stay cross for long.
## THE SCENE
A freezing winter morning in Vrindavan. Kanha sits wrapped in Radha's quilt. A real, quick, funny quarrel of two best friends, played by fine film actors, natural everyday Hindi, never theatre, never dubbing.
### DIRECTOR'S NOTES
Quick answers, one on top of the other, but a clear half second of silence between two speakers. Radha 1: almost crying, 'Kanha!' called out. Kanha 1: all innocence. Radha 2: exploding. Kanha 2: laughing, running away. Then one second of silence. Kanha 3: suddenly soft, guilty. Radha 3: small, sulking, sniffing. Kanha 4: warm, a bright idea. Radha 4: a real giggle, she gives in. Kanha 5: a secret whisper to the viewer, wicked little laugh.
#### TRANSCRIPT
"""
TEXT = """Radha: कान्हा! मेरी रज़ाई वापस करो!
Kanha: रज़ाई? कौन सी रज़ाई?
Radha: यही! जो तुमने ओढ़ रखी है!
Kanha: ठंड लगी है? तो पकड़ो मुझे!
Kanha: अरे... रो मत, राधे।
Radha: तो मेरी रज़ाई दो।
Kanha: आधी तुम्हारी, आधी मेरी!
Radha: ठीक है... पर बस आज!
Kanha: कल तो पूरी मेरी!"""
def take(job):
    n, k, r = job
    for m in ("gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview"):
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in (("Kanha", k), ("Radha", r))]
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": (out / f"razai-{n}.wav").write_bytes(raw)
            else:
                w = wave.open(str(out / f"razai-{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"HEARD {n} {k}+{r} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", n, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:400].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {n} none"
with ThreadPoolExecutor(2) as p: print("\n".join(p.map(take, [(1, "Puck", "Leda"), (2, "Zephyr", "Achernar"), (3, "Leda", "Sulafat")])), flush=True)
