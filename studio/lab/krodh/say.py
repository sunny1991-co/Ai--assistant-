"""Test only: Shiv ji and Parvati ji in ONE take, two free Google voices talking to each other.  python studio/lab/krodh/say.py OUT"""
import base64, json, os, re, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_SANATAN"]
HOW = """# AUDIO PROFILE
Shiv: Lord Shiva, a very deep, powerful, resonant man's voice, slow to anger but terrible in anger; at the end soft and warm like a father.
Maa: Goddess Parvati, a woman about thirty, warm, dignified, completely unafraid, a mother who knows more than he does.
## THE SCENE
Snowy mount Kailash in a storm. Shiv's trident is gone. A real quarrel of husband and wife who love each other, played by great film actors, natural everyday Hindi, never theatre shouting, never a cartoon dubbing.
### DIRECTOR'S NOTES
Shiv's first line: thunder held back, each word heavy. Maa's first line: quiet, cool, she stops him. Shiv 'Devi!': louder, hurt pride. Maa's answer: quick, then with a small knowing smile 'zara peeche dekhiye'. Then two seconds of silence. Shiv's last line: whispered, all anger gone, moved.
#### TRANSCRIPT
"""
TEXT = """Shiv: मेरा त्रिशूल... किसने उठाया?
Maa: पहले आवाज़ नीची कीजिए, स्वामी।
Shiv: देवी! मेरे त्रिशूल को हाथ लगाने का साहस किसका हुआ?
Maa: आपके बेटे का। और डाँटने से पहले... ज़रा पीछे तो देखिए।
Shiv: एक चूहे को ठंड से बचाने के लिए...
Shiv: जहाँ इतनी दया हो... वहाँ मेरा क्रोध कैसे टिकेगा!"""
def take(job):
    n, maa, beta = job
    for m in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in (("Shiv", maa), ("Maa", beta))]
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": (out / f"krodh-{n}.wav").write_bytes(raw)
            else:
                w = wave.open(str(out / f"krodh-{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"HEARD {n} {maa}+{beta} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", n, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:400].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {n} none"
with ThreadPoolExecutor(2) as p: print("\n".join(p.map(take, [(1, "Algenib", "Vindemiatrix"), (2, "Charon", "Sulafat"), (3, "Orus", "Achernar")])), flush=True)
