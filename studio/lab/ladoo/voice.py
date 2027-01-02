"""Test only: voices of the laddoo Short (Bal Hanuman and mother Anjana), each written down again.  python studio/lab/ladoo/voice.py OUT"""
import base64, json, os, subprocess, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import media
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); KEY = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
M, B = "mother", "child"
LINES = [(M, "अरे! मेरे सारे लड्डू कहाँ गए?"), (B, "मैंने नहीं खाए, माँ!"), (M, "अच्छा? तो ये मुँह पर क्या लगा है?"),
         (B, "वो... वो तो हवा, उड़ाकर ले आई!"), (M, "पर ये लड्डू, जंगल की तरफ़ कैसे गए?"),
         (B, "माँ, मेरे दोस्त भूखे थे। मैंने सारे लड्डू, उन्हें खिला दिए।"), (B, "ये आख़िरी वाला... आपके लिए बचाया है, माँ!"), (M, "मेरे लाल! तू तो सबका पेट भरने वाला निकला!")]


def hear(p):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + p.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {**KEY, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


def take(job):
    i, n, temp = job; who, text = LINES[i]
    try:
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": text, "target_language_code": "hi-IN", "speaker": "ishita" if who == B else "shreya", "model": "bulbul:v3", "pace": 1.0, "temperature": temp, "speech_sample_rate": 24000}, KEY)
        raw, p = out / f"r{i}-{n}.wav", out / f"l{i}-{n}.wav"; raw.write_bytes(base64.b64decode(d["audios"][0]))
        af = "aresample=48000" if who == M else "aresample=48000,asetrate=54720,aresample=48000,rubberband=pitch=1.14:tempo=0.8772:formant=preserved:pitchq=quality,highpass=f=140"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ac", "1", p], check=True); raw.unlink()
        return f"HEARD {p.name} {who} | {hear(p)}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD {i}-{n} | {type(exc).__name__} {str(exc)[:120]}"


with ThreadPoolExecutor(3) as pool:
    for line in pool.map(take, [(i, n, t) for i in range(len(LINES)) for n, t in ((1, .7), (2, .95))]):
        print(line, flush=True)
