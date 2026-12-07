"""Katha voice samples for the owner to compare: Google Gemini TTS (a few prebuilt voices) and Sarvam Bulbul.
Same passage, plain voice (no music), one MP3 each, plus a log of what worked or failed and why."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request

TEXT = ("पिछले भाग में हमने गुरु वंदना की पावन परंपरा को समझा था। अब तुलसीदास जी बालकाण्ड में संत समाज की महिमा का "
        "अत्यंत सुंदर एवं भावपूर्ण वर्णन आदर सहित प्रारंभ करते दिखाई देते हैं। तुलसीदास जी कहते हैं कि संतों का समाज "
        "साक्षात तीर्थराज प्रयाग के समान पवित्र है। जहाँ संतों का समागम होता है, वहाँ श्रद्धा और भक्ति की त्रिवेणी बहती है "
        "जो अंतःकरण को निर्मल बनाती है।")
STYLE = ("Read the following Hindi text aloud in natural Indian Hindi, as a calm, warm, devotional kathavachak "
         "telling a sacred story to listeners: unhurried, gentle pauses at commas and full stops, heartfelt but not dramatic.\n\n")
GEMINI_VOICES = ("Charon", "Iapetus", "Sulafat")
SARVAM = (("bulbul:v3", "shubh"), ("bulbul:v3", "aditya"), ("bulbul:v3", "ritu"))
LOG = []

def log(msg):
    LOG.append(msg); print(msg, flush=True)

def post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, json.dumps(body, ensure_ascii=False).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def to_mp3(raw_args, src, dst):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *raw_args, "-i", str(src),
                    "-ar", "48000", "-ac", "1", "-b:a", "160k", str(dst)], check=True)

def gemini_models(key):
    with urllib.request.urlopen("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200&key=" + key, timeout=60) as r:
        names = [m["name"].removeprefix("models/") for m in json.loads(r.read()).get("models", [])]
    tts = [n for n in names if "tts" in n]
    log("Gemini TTS models: " + ", ".join(tts))
    flash = [n for n in tts if "flash" in n and "lite" not in n] or tts
    return sorted(flash, key=lambda n: [int(x) if x.isdigit() else 0 for x in re.findall(r"\d+", n)], reverse=True)

def gemini(out):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return log("Gemini: no key")
    models = gemini_models(key)
    for voice in GEMINI_VOICES:
        for model in models[:2]:
            body = {"contents": [{"parts": [{"text": STYLE + TEXT}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"],
                                         "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
            try:
                r = post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}", body, {})
                part = r["candidates"][0]["content"]["parts"][0]["inlineData"]
                rate = re.search(r"rate=(\d+)", part.get("mimeType", "")); rate = rate.group(1) if rate else "24000"
                data = base64.b64decode(part["data"])
                is_wav = data[:4] == b"RIFF"                       # some models return a WAV file, others raw PCM
                raw = out / (f"g-{voice}.wav" if is_wav else f"g-{voice}.pcm"); raw.write_bytes(data)
                to_mp3([] if is_wav else ["-f", "s16le", "-ar", rate, "-ac", "1"], raw, out / f"1-gemini-{voice}.mp3"); raw.unlink()
                log(f"Gemini {model} {voice}: OK ({part.get('mimeType')})")
                break
            except urllib.error.HTTPError as e:
                log(f"Gemini {model} {voice}: HTTP {e.code} {e.read()[:300]!r}")
            except (KeyError, IndexError, OSError, ValueError, subprocess.CalledProcessError) as e:
                log(f"Gemini {model} {voice}: {type(e).__name__} {str(e)[:200]}")

def sarvam(out):
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        return log("Sarvam: no key")
    for model, speaker in SARVAM:
        body = {"text": TEXT, "target_language_code": "hi-IN", "speaker": speaker, "model": model, "pace": 0.9, "speech_sample_rate": 24000}
        try:
            r = post("https://api.sarvam.ai/text-to-speech", body, {"api-subscription-key": key})
            wav = out / f"s-{speaker}.wav"; wav.write_bytes(base64.b64decode("".join(r["audios"]) if len(r["audios"]) == 1 else r["audios"][0]))
            to_mp3([], wav, out / f"2-sarvam-{speaker}.mp3"); wav.unlink()
            log(f"Sarvam {model} {speaker}: OK")
        except urllib.error.HTTPError as e:
            log(f"Sarvam {model} {speaker}: HTTP {e.code} {e.read()[:300]!r}")
        except (KeyError, IndexError, OSError, ValueError, subprocess.CalledProcessError) as e:
            log(f"Sarvam {model} {speaker}: {type(e).__name__} {str(e)[:200]}")

RASHIFAL = ("प्रिय भक्तों, आज चंद्रमा, शुक्र के साथ तुला राशि में है… प्रेम और सुकून का योग। मेष से मीन तक, किसके लिए आज का दिन है सबसे खास?",
            "आज सात दिसंबर, सोमवार। कृष्ण पक्ष की चतुर्दशी, और विशाखा नक्षत्र।",
            "मेष राशि वालों, जीवनसाथी के संग साझा प्रयास सुखद रहेंगे। उपाय, शिवलिंग पर जल चढ़ाइए।",
            "वृषभ राशि वालों, दैनिक कार्यों को सहज भाव से निपटाएँ। उपाय, गाय को हरा चारा खिलाइए।",
            "और आज का, सबके लिए उपाय… शिवलिंग पर जल चढ़ाइए, और ओम नमः शिवाय ग्यारह बार बोलिए। अपनी राशि कमेंट में लिखिए। हर हर महादेव!")

def rashifal(out):
    """Rashifal lines from 7 December, one file per line (Madhur, Katha pace), joined later with the real sound mix."""
    import asyncio
    import edge_tts
    for i, line in enumerate(RASHIFAL):
        mp3 = out / f"5-rashifal-{i}.mp3"
        try:
            asyncio.run(asyncio.wait_for(edge_tts.Communicate(line.replace("…", ","), "hi-IN-MadhurNeural", rate="-14%", pitch="-3Hz").save(str(mp3)), timeout=120))
            log(f"Rashifal line {i}: OK")
        except Exception as e:
            log(f"Rashifal line {i}: {type(e).__name__} {str(e)[:200]}")

KATHA = ("तुलसीदास जी कहते हैं कि संतों का समाज साक्षात तीर्थराज प्रयाग के समान पवित्र है। जहाँ संतों का समागम होता है, वहाँ श्रद्धा और भक्ति की त्रिवेणी बहती है जो अंतःकरण को निर्मल बनाती है।",
         "उस अलौकिक तीर्थ में राम भक्ति गंगा की धारा है और ब्रह्म विचार सरस्वती की भांति प्रवाहित होता है। साथ ही धर्म के नियम पापों को हरने वाली यमुना जी के समान कहे गए हैं।",
         "इस प्रकार संतों का पावन समागम परम दुर्लभ माना गया है। जो मनुष्य इस सत्संग रूपी तीर्थराज में स्नान करता है, उसे धर्म, अर्थ, काम और मोक्ष ये चारों फल सहज प्राप्त होते हैं।",
         "सत्संग की सबसे बड़ी विशेषता यह है कि इसका प्रभाव तत्काल दिखाई पड़ता है। काग कोयल बन जाते हैं और बगुले हंस हो जाते हैं, अर्थात दुष्ट व्यक्ति भी परम श्रेष्ठ बन जाता है।")

def katha(out):
    """Four Katha scenes through the real bhakti_voice chain (Madhur and Swara in turns)."""
    sys.path.insert(0, str(Path(__file__).parent))
    import shutil
    import bhakti_voice
    voices = bhakti_voice.make_voices(str(out / "work"), [{"text": t, "mood": "normal"} for t in KATHA], profile="katha")
    for i, (path, sec) in enumerate(voices):
        shutil.copy(path, out / f"6-katha-{i}.wav")
    shutil.rmtree(out / "work")
    log(f"Katha voices: {bhakti_voice.LAST_PROVIDER}, " + ", ".join(f"{s:.1f}s" for _, s in voices))

def swara(out):
    """Microsoft's Hindi neural voice hi-IN-SwaraNeural (woman), at the same calm Katha pace as Madhur."""
    import asyncio
    import edge_tts
    for name, rate, pitch in (("katha-dheema", "-14%", "-2Hz"),):
        mp3 = out / f"4-swara-{name}.mp3"
        try:
            asyncio.run(asyncio.wait_for(edge_tts.Communicate(TEXT, "hi-IN-SwaraNeural", rate=rate, pitch=pitch).save(str(mp3)), timeout=120))
            log(f"Swara {name} (rate {rate}, pitch {pitch}): OK")
        except Exception as e:
            log(f"Swara {name}: {type(e).__name__} {str(e)[:200]}")

def madhur(out):
    """Microsoft's Hindi neural voice hi-IN-MadhurNeural (as in Makeover), at a calm Katha pace."""
    import asyncio
    import edge_tts
    for name, rate, pitch in (("saamaanya", "-5%", "+0Hz"), ("katha-dheema", "-14%", "-3Hz")):
        mp3 = out / f"3-madhur-{name}.mp3"
        try:
            asyncio.run(asyncio.wait_for(edge_tts.Communicate(TEXT, "hi-IN-MadhurNeural", rate=rate, pitch=pitch).save(str(mp3)), timeout=120))
            log(f"Madhur {name} (rate {rate}, pitch {pitch}): OK")
        except Exception as e:   # unofficial endpoint: report any failure plainly
            log(f"Madhur {name}: {type(e).__name__} {str(e)[:200]}")

if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    only = os.environ.get("ONLY", "")
    if only in ("", "gemini"): gemini(out)
    if only in ("", "sarvam"): sarvam(out)
    if only in ("", "madhur"): madhur(out)
    if only in ("", "swara"): swara(out)
    if only == "rashifal": rashifal(out)
    if only == "katha": katha(out)
    (out / "log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
