"""Test only: the first line of the Kumbh Short, eight takes, each written down again by speech recognition.  python studio/lab/kumbh.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media

REST = " सच बताइए... सबकी मदद आप करते हैं, पर जब आपको ज़रूरत पड़ती है, तो फ़ोन कोई नहीं उठाता?"
TAKES = [("कुंभ राशि वालों!" + REST, .97, .6), ("कुम्भ राशि वालों!" + REST, .97, .6), ("कुंभ राशि, वालों!" + REST, 1.0, .6), ("कुंभ राशि वालों, ध्यान दीजिए!" + REST, 1.0, .7),
         ("कुंभ राशि वालों!", .92, .6), ("कुम्भ राशि वालों!", .92, .6), ("कुंभ राशि वालों!", .92, .9), ("कुम्भ राशि वालों!", .95, .4)]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
KEY = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}


def hear(path):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {**KEY, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


import subprocess
MP3 = Path(__file__).with_name("kumbh.mp3")
for a, d in ((0, 13), (12.8, 14.8), (27.2, 20)):
    p = out / f"v-part-{int(a)}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(d), "-i", MP3, "-ac", "1", "-ar", "16000", p], check=True); print("HEARD", a, "|", hear(p), flush=True)
