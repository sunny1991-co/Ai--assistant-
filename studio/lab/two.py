"""Test only: voice takes and free real footage (Pixabay) for a सच समझो Short (airplane window) and an Exam Adda Short (the bird that flies backwards).  python studio/lab/two.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media, stock
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
K = ["हवाई जहाज़ की खिड़की में, एक छोटा सा छेद होता है! ग़लती से? नहीं... इसे जानबूझकर बनाया जाता है!",
     "अगली बार खिड़की के पास बैठो, तो नीचे की तरफ़, ध्यान से देखना।",
     "असल में वहाँ एक नहीं, तीन परतें होती हैं! और ये छेद होता है, बीच वाली परत में।",
     "ऊपर आसमान में, बाहर की हवा बहुत पतली होती है। इसलिए अंदर की हवा, खिड़की को बाहर की ओर धकेलती है!",
     "ये छेद, दबाव को सीधे बाहर वाली परत तक जाने देता है। और बीच वाली परत, बैकअप बनकर तैयार रहती है!",
     "और एक कमाल! इसी छेद की वजह से, खिड़की पर भाप कम जमती है... तभी बादल इतने साफ़ दिखते हैं!",
     "अब जो दोस्त हमेशा, खिड़की वाली सीट माँगता है... उससे पूछना, ये छेद क्यों है?"]
Q = ["ये पक्षी आगे ही नहीं... पीछे की तरफ़ भी उड़ सकता है!", "कौन है ये? बाज़, तोता, हमिंगबर्ड, या कबूतर?",
     "सही जवाब है, हमिंगबर्ड! इसका दिल, एक मिनट में, बारह सौ बार तक धड़क सकता है!",
     "अब आपकी बारी! दुनिया का सबसे बड़ा पक्षी कौन सा है? शुतुरमुर्ग, या एमू? कमेंट में लिखिए!"]
CLIPS = {"win": "airplane window", "wing": "airplane wing clouds", "plane": "airplane flying sky", "cabin": "airplane cabin passengers", "clouds": "above the clouds", "takeoff": "airplane takeoff",
         "fog": "condensation window", "hum": "hummingbird", "humfly": "hummingbird flying", "hawk": "eagle flying", "parrot": "parrot", "pigeon": "pigeon", "ostrich": "ostrich", "emu": "emu bird"}


def hear(path, key):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {"api-subscription-key": key, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


def take(job):
    ch, i, text, speaker, pace, temp, env = job
    try:
        key = os.environ[env]
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": text, "target_language_code": "hi-IN", "speaker": speaker, "model": "bulbul:v3", "pace": pace, "temperature": temp, "speech_sample_rate": 24000}, {"api-subscription-key": key})
        p = out / f"v-{ch}-{speaker}-{i}.wav"; p.write_bytes(base64.b64decode(d["audios"][0])); return f"HEARD {p.name} | {hear(p, key)}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD {ch}-{i} | {type(exc).__name__} {str(exc)[:120]}"


def clips(job):
    name, q = job; got = []
    try:
        for n, (page, url, w, h, s, tags) in enumerate(stock.videos(q, per_page=12, tags=True)[:5]):
            req = urllib.request.Request(url, headers={"User-Agent": stock.USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(40_000_000)
            f = out / f"c-{name}-{n}.mp4"; f.write_bytes(data); got.append(f"HEARD clip {f.name} {w}x{h} {s}s {page} | {tags[:90]}")
    except Exception as exc:  # noqa: BLE001
        got.append(f"HEARD clip {name} {type(exc).__name__} {str(exc)[:80]}")
    return "\n".join(got)


KH = os.environ.get("KHOJ_SPEAKER") or "shubh"
jobs = [("k", i, x, KH, 1.05, .7, "SARVAM_API_KEY_KHOJ") for i, x in enumerate(K)] + [("q", i, x, "simran", 1.08, .75, "SARVAM_API_KEY_QUIZ_2") for i, x in enumerate(Q)]
with ThreadPoolExecutor(3) as a, ThreadPoolExecutor(6) as b:
    v, c = a.map(take, jobs), b.map(clips, CLIPS.items())
    for line in [*v, *c]:
        print(line, flush=True)
