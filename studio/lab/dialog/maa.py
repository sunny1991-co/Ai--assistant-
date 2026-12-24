"""Test only: the mother alone, one take (the owner refused every child voice: little Hanuman answers without words).  python studio/lab/dialog/maa.py OUT"""
import base64, json, os, re, sys, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_SANATAN"]
HOW = """# AUDIO PROFILE: Maa
A loving young village mother, about 30, warm soft natural voice, real everyday Hindi. She talks to her naughty little son who only answers with his eyes and hands.
## THE SCENE
In the kitchen: the plate of laddoos is empty. She already guesses who it was and hides her laugh.
### DIRECTOR'S NOTES
Line 1: surprised, quick. Line 2: long teasing 'achchha', playful. Line 3: curious, pretending to be strict. Line 4: very soft, she suddenly understands, touched. Line 5: moved, a small laugh with tears, hugging him. Between two lines a silence of one second. Never an announcer, never a cartoon dubbing.
#### TRANSCRIPT
"""
TEXT = "अरे! मेरे सारे लड्डू कहाँ गए?\n\nअच्छा... तो ये मुँह पर क्या लगा है?\n\nहवा ले गई? और ये लड्डू, जंगल की तरफ़ कैसे गए?\n\nओह... तूने सब अपने भूखे दोस्तों को खिला दिए!\n\nऔर ये आख़िरी वाला मेरे लिए? मेरे लाल... तू तो सबका पेट भरने वाला निकला!"
def take(voice):
    for m in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"]); w = wave.open(str(out / f"maa-{voice}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2)
            w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close(); return f"HEARD {voice} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", voice, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:300].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {voice} none"
with ThreadPoolExecutor(3) as p: print("\n".join(p.map(take, ["Achernar", "Sulafat", "Vindemiatrix"])), flush=True)
