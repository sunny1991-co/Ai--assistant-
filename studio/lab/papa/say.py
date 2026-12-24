"""Test only: the grown daughter tells the story, one take.  python studio/lab/papa/say.py OUT"""
import base64, json, os, re, sys, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = os.environ["GEMINI_API_KEY_QUIZ"]
HOW = """# AUDIO PROFILE: a daughter who remembers
A young Indian woman, about 28, warm, low, honest voice, real everyday Hindi, close to the microphone. She tells one true memory of her father to one friend, late in the evening.
## THE SCENE
She has never told this before. She does not act and does not weep; the feeling is held back, and one hears it.
### DIRECTOR'S NOTES
Unhurried but never slow. First sentence plain and a little hard, it must make one curious. At the kitchen: almost a whisper. Before 'mere naye joote' a long breath. The last part with a small smile in the voice. Never a news reader, never an announcer, no drama.
#### TRANSCRIPT
"""
TEXT = "मेरे पापा, रोज़ मुझसे झूठ बोलते थे।\n\nघर में रोटी एक ही बचती... और वो हँसकर कहते, तू खा ले, मैं तो काम पर खा आया।\n\nफिर एक रात, मेरी नींद खुली। रसोई से कुछ आवाज़ आ रही थी।\n\nपापा अँधेरे में बैठे थे... सूखी रोटी का टुकड़ा, पानी में डुबोकर खा रहे थे।\n\nऔर उनके पास रखे थे... मेरे नए जूते।\n\nमैं चुपचाप लौट आई। कुछ नहीं बोली।\n\nआज मैं डॉक्टर हूँ। कल रात रोटी फिर एक ही बची थी।\n\nमैंने थाली उनकी तरफ़ सरका दी, और कहा... पापा, मैं तो काम पर खा आई।\n\nवो हँसे... और रोटी के दो टुकड़े कर दिए।"
def take(voice):
    for m in ("gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"):
        try:
            body = {"contents": [{"parts": [{"text": HOW + TEXT}]}], "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={KEY}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=150))
            p = d["candidates"][0]["content"]["parts"][0]["inlineData"]; raw = base64.b64decode(p["data"]); w = wave.open(str(out / f"papa-{voice}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2)
            w.setframerate(int((re.search(r"rate=(\d+)", p["mimeType"]) or [0, 24000])[1])); w.writeframes(raw); w.close(); return f"HEARD {voice} {m} {len(raw)/48000:.1f}s"
        except Exception as e:  # noqa: BLE001
            print("HEARD", voice, m, type(e).__name__, getattr(e, "code", ""), (e.read().decode()[:300].replace("\n", " ") if hasattr(e, "read") else str(e)[:100]), flush=True)
    return f"HEARD {voice} none"
with ThreadPoolExecutor(3) as p: print("\n".join(p.map(take, ["Sulafat", "Achernar", "Despina"])), flush=True)
