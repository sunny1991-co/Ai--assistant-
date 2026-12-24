"""Test only: mother and child in ONE take, two free Google voices talking to each other.  python studio/lab/dialog/say.py OUT"""
import base64, json, os, re, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_SANATAN"]
HOW = """# AUDIO PROFILE
Maa: a loving young mother in an Indian village, about 28, warm soft voice, she already knows who the thief is and hides her laugh.
Beta: her little son, only four years old: small high thin child's voice, lisping a little, innocent, naughty, mouth full of sweets at first.
## THE SCENE
In a mud kitchen. The mother finds the plate empty. A real mother and child at home, not actors, not a cartoon dubbing.
### DIRECTOR'S NOTES
Quick answers, they almost talk over each other. Maa's first line: surprised. Beta's 'nahi khaye': far too fast, mouth full, caught. 'Achchha?' long and teasing. Beta's 'wo... wo to' stammers, then has an idea. Beta's friends line: soft and honest. The last laddoo line: whispered, shy, very sweet. Maa's last line: moved, close to tears, smiling.
#### TRANSCRIPT
"""
TEXT = """Maa: अरे! मेरे सारे लड्डू कहाँ गए?
Beta: मैंने नहीं खाए, माँ!
Maa: अच्छा? तो ये मुँह पर क्या लगा है?
Beta: वो... वो तो हवा उड़ाकर ले आई!
Maa: और ये लड्डू जंगल की तरफ़ कैसे गए?
Beta: माँ... मेरे दोस्त भूखे थे। मैंने सारे लड्डू उन्हें खिला दिए।
Beta: ये आख़िरी वाला... आपके लिए बचाया है, माँ।
Maa: मेरे लाल! तू तो सबका पेट भरने वाला निकला!"""
def take(job):
    n, maa, beta = job
    for m in ("gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            sp = [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}} for s, v in (("Maa", maa), ("Beta", beta))]
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": sp}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": (out / f"dlg-{n}.wav").write_bytes(raw)
            else:
                w = wave.open(str(out / f"dlg-{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close()
            return f"HEARD {n} {maa}+{beta} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", n, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:400].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {n} none"
with ThreadPoolExecutor(2) as p: print("\n".join(p.map(take, [(1, "Sulafat", "Leda"), (2, "Aoede", "Zephyr"), (3, "Vindemiatrix", "Leda"), (4, "Achernar", "Puck")])), flush=True)
