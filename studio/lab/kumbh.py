"""Test only: the first line of the Kumbh Short, eight takes, each written down again by speech recognition.  python studio/lab/kumbh.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media

A = "कुम्भ राशि वालों! आपके फ़ोन में एक नाम है... जिसे आप रोज़ देखते हैं, पर फ़ोन नहीं करते। कौन है वो?"
B = "कुंभ राशि वालों! आपके फ़ोन में, एक नाम है... जिसे आप रोज़ देखते हैं, पर फ़ोन नहीं करते! कौन है वो?"
TAKES = [(A, .97, .6), (B, .97, .6), (A, 1.0, .8), (B, 1.0, .8), (A, .94, .7), (B, .94, .5)]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
KEY = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}


def hear(path):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {**KEY, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


def take(i):
    text, pace, temp = TAKES[i]
    try:
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": text, "target_language_code": "hi-IN", "speaker": "gokul", "model": "bulbul:v3", "pace": pace, "temperature": temp, "speech_sample_rate": 24000}, KEY)
        p = out / f"v-take-{i}.wav"; p.write_bytes(base64.b64decode(d["audios"][0])); return f"HEARD {i} | {hear(p)}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD {i} | {type(exc).__name__} {str(exc)[:120]}"


with ThreadPoolExecutor(3) as pool:
    for line in pool.map(take, range(len(TAKES))):
        print(line, flush=True)
