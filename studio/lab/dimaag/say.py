"""Test only: brain and finger in ONE take, two free Google voices talking to each other.  python studio/lab/dimaag/say.py OUT"""
import base64, json, os, re, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_KHOJ"]
HOW = """# AUDIO PROFILE
Dimaag: the brain as a cartoon boss of the body, a man of about forty, quick, bossy, curious, funny, a little too important, warm at heart.
Ungli: a finger as a cartoon character, a cheeky, confident young man of about twenty-five, street-smart, enjoys teasing the boss.
## THE SCENE
The control room inside the head. A loud crack was just heard. Fast comic quarrel of two friends, everyday Hindi, clear words, high energy, like the best animated film dubbing, never an announcer.
### DIRECTOR'S NOTES
Dimaag's first line: startled, then demanding. Ungli: proud, laughing. Ungli's explanation: slows down like telling a secret, a tiny pause before 'chat!', which is short and sharp. 'Phir se baja ke dikha': challenge. 'Bees minute?': disbelief, voice jumps up. Last line: a sudden clever idea, to the viewers, friendly.
#### TRANSCRIPT
"""
TEXT = """Dimaag: अरे! ये चट की आवाज़ किसने की?
Ungli: मैंने! पर हड्डी नहीं टूटी, दिमाग जी!
Dimaag: तो फिर आवाज़ आई कहाँ से?
Ungli: मेरे जोड़ में एक चिकना पानी भरा है। मुझे खींचो, तो उसमें गैस का बुलबुला बन जाता है... और चट!
Dimaag: अच्छा? तो फिर से बजा के दिखा!
Ungli: अभी नहीं! अब करीब बीस मिनट लगेंगे।
Dimaag: बीस मिनट? दोस्तो, तुम्हारी कौन सी उँगली सबसे ज़ोर से बजती है?"""
def take(job):
    n, maa, beta = job
    for m in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in (("Dimaag", maa), ("Ungli", beta))]
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": (out / f"dimaag-{n}.wav").write_bytes(raw)
            else:
                w = wave.open(str(out / f"dimaag-{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"HEARD {n} {maa}+{beta} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", n, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:400].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {n} none"
with ThreadPoolExecutor(2) as p: print("\n".join(p.map(take, [(1, "Fenrir", "Puck"), (2, "Sadachbia", "Zubenelgenubi"), (3, "Orus", "Puck")])), flush=True)
