"""Test only: voice takes and free real footage (Pixabay) for a सच समझो Short (lift mirror) and an Exam Adda Short (three hearts).  python studio/lab/two.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media, stock
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
K = ["लिफ़्ट में शीशा क्यों लगा होता है? बाल ठीक करने के लिए? असली वजह जानकर, हैरान रह जाओगे!",
     "पहली वजह, आपका दिमाग! खुद को देखते-देखते, इंतज़ार छोटा लगने लगता है।",
     "दूसरी वजह, डर! शीशे से वही छोटा डिब्बा, बड़ा दिखता है... और घुटन कम लगती है।",
     "पर तीसरी वजह, सबसे ज़रूरी है! और ज़्यादातर लोग, इसे जानते ही नहीं।",
     "सोचिए, कोई व्हीलचेयर पर है। छोटी लिफ़्ट में, वो घूम नहीं सकता! उसे उल्टा, पीछे की तरफ़ निकलना पड़ता है।",
     "तब यही शीशा, उसकी पीछे वाली आँख बन जाता है! यूरोप के लिफ़्ट नियम में भी, ये बात लिखी है।",
     "तो अगली बार लिफ़्ट में शीशा दिखे, बाल बाद में ठीक करना... पहले ये बात, किसी को बताना!"]
Q = ["इस जीव के एक नहीं, तीन दिल होते हैं! और खून, नीला!", "कौन है ये? डॉल्फ़िन, कछुआ, ऑक्टोपस, या मगरमच्छ?",
     "सही जवाब है, ऑक्टोपस! दो दिल गलफड़ों के लिए, और तीसरा, पूरे शरीर के लिए!",
     "अब असली एग्ज़ाम वाला सवाल! इसका खून, किस धातु से नीला है? लोहा, या ताँबा? कमेंट में लिखिए!"]
CLIPS = {"lift": "elevator", "liftin": "elevator interior", "liftdoor": "elevator doors", "button": "elevator button", "mirror": "man looking mirror", "hair": "man mirror hair", "wait": "people waiting", "clock": "clock time",
         "wheel": "wheelchair", "wheel2": "wheelchair man", "building": "skyscraper europe", "claus": "claustrophobia", "octo": "octopus", "octo2": "octopus underwater", "ocean": "deep ocean dark", "sea": "underwater blue", "heart": "heart beating", "blue": "blue ink water"}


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
jobs = [("k", i, t, KH, 1.12, .75, "SARVAM_API_KEY_KHOJ") for i, t in enumerate(K)] + [("q", i, t, "simran", 1.08, .75, "SARVAM_API_KEY_QUIZ") for i, t in enumerate(Q)]
with ThreadPoolExecutor(3) as a, ThreadPoolExecutor(5) as b:
    v, c = a.map(take, jobs), b.map(clips, CLIPS.items())
    for line in [*v, *c]:
        print(line, flush=True)
