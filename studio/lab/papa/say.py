"""Test only: father and daughter in ONE take, two free Google voices talking to each other.  python studio/lab/papa/say.py OUT"""
import base64, json, os, re, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_QUIZ"]
HOW = """# AUDIO PROFILE
Papa: a poor, gentle Indian village father, about forty-five, warm slightly rough low voice, hides his worry behind a smile.
Beti: his grown-up daughter, now a doctor, about twenty-six, warm natural young woman's voice.
## THE SCENE
A small mud house, very quiet. First Papa gives his only roti to his little girl (she does not speak). Then at night he is alone in the dark kitchen. Then twenty years later the grown daughter sits in front of him. Real people at home, everyday Hindi, close to the microphone, like a very good film, never theatre, never an announcer.
### DIRECTOR'S NOTES
Papa's first line: tender, light. 'Main?': caught for a moment, then quickly a cheerful lie with a small laugh. The night line: almost a whisper to himself, tired, but content. Two seconds of silence before Beti's first line. Beti: playful, she uses exactly his old tone. Papa's 'Jhoothi...': half laugh, voice breaks. Beti's last line: soft, smiling, close to tears.
#### TRANSCRIPT
"""
TEXT = """Papa: ले बेटा, रोटी तू खा ले।
Papa: मैं? अरे, मैं तो काम पर पेट भर के खा आया!
Papa: चलो... बेटी के नए जूते तो आ गए। भूख का क्या है।
Beti: पापा, आज ये रोटी आप खाओ।
Papa: और तू, बेटा?
Beti: मैं? अरे, मैं तो काम पर पेट भर के खा आई!
Papa: झूठी! ये झूठ तो मेरा है।
Beti: सीखा भी तो आपसे ही है, पापा।"""
def take(job):
    n, maa, beta = job
    for m in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in (("Papa", maa), ("Beti", beta))]
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": (out / f"baat-{n}.wav").write_bytes(raw)
            else:
                w = wave.open(str(out / f"baat-{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"HEARD {n} {maa}+{beta} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", n, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:400].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {n} none"
with ThreadPoolExecutor(2) as p: print("\n".join(p.map(take, [(1, "Algieba", "Achernar"), (2, "Iapetus", "Achernar"), (3, "Umbriel", "Sulafat")])), flush=True)
