"""Test only: voice for a सच समझो Short (what happens inside a cracked knuckle).  python studio/lab/ungli/say.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import media
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
K = ["उँगली चटकाई... और ये आवाज़ आई! पर ये आवाज़, हड्डी की नहीं है!",
     "चलो, उँगली के अंदर चलकर देखते हैं।",
     "यहाँ दो हड्डियाँ मिलती हैं। और इनके बीच भरा होता है, एक चिकना पानी।",
     "जैसे ही उँगली खिंचती है, हड्डियाँ थोड़ी दूर होती हैं... और उस पानी में, अचानक गैस का एक बुलबुला बन जाता है!",
     "वैज्ञानिकों ने एम आर आई में देखा... चट की आवाज़, ठीक उसी पल आती है!",
     "इसीलिए वही उँगली, तुरंत दोबारा नहीं चटकती। उसे करीब बीस मिनट लग सकते हैं!",
     "तुम्हारी कौन सी उँगली, सबसे ज़ोर से चटकती है? कमेंट में बताओ!"]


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


KH = os.environ.get("KHOJ_SPEAKER") or "shubh"
jobs = [("k", i, x, KH, 1.05, .7, "SARVAM_API_KEY_KHOJ") for i, x in enumerate(K)]
with ThreadPoolExecutor(3) as a:
    print("\n".join(a.map(take, jobs)), flush=True)
