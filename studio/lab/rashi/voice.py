"""Test only: voices of a weekly sign Short from lines.json, each written down again.  python studio/lab/rashi/voice.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import media
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
LINES = json.loads((Path(__file__).parent / "lines.json").read_text(encoding="utf-8"))


def hear(p):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + p.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {**KEY, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


def take(job):
    i, n, pace, temp = job
    try:
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": LINES[i], "target_language_code": "hi-IN", "speaker": "gokul", "model": "bulbul:v3", "pace": pace, "temperature": temp, "speech_sample_rate": 24000}, KEY)
        p = out / f"v-m{i}-{n}.wav"; p.write_bytes(base64.b64decode(d["audios"][0])); return f"HEARD {i}-{n} | {hear(p)}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD {i}-{n} | {type(exc).__name__} {str(exc)[:120]}"


with ThreadPoolExecutor(3) as pool:
    for line in pool.map(take, [(i, n, p, t) for i in range(len(LINES)) for n, p, t in ((1, 1.0, .7), (2, 1.04, .85))]):
        print(line, flush=True)
