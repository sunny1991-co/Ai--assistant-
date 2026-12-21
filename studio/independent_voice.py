"""Render Hindi narration on the CPU with the multilingual Kokoro model."""
from functools import lru_cache
from pathlib import Path
import os
import urllib.request
import wave

import media

@lru_cache(maxsize=1)
def load_voice():
    from kokoro_onnx import Kokoro
    dest = Path(os.getenv("RUNNER_TEMP", "/tmp")) / "sahayak-kokoro-v1"
    dest.mkdir(parents=True, exist_ok=True)
    base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    paths = []
    for filename in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
        path = dest / filename
        if not path.exists():
            tmp = path.with_suffix(".download")
            urllib.request.urlretrieve(base + filename, tmp)
            tmp.replace(path)
        paths.append(str(path))
    return Kokoro(*paths)

# Keep separate cache identities for each delivery style. No Khoji changes.
PROFILES = {
    "rashifal": (0.81, 0.48, 1.15),
    "makeover": (0.89, 0.28, 0.65),
    "sanatan": (0.86, 0.40, 0.80),
    # Katha story Shorts (owner, 20 Dec: "voice slow hai"): 1.8 words a second was well below the ~2.5 of the
    # top bhakti Shorts — Kokoro's own speed and shorter rests between phrases.
    "katha-short": (1.1, 0.18, 0.6),
    # The Rashifal's "too long" steps (independent.py asks bhakti_voice for these; when Madhur is down it falls back
    # to Kokoro here). 21 Dec: the 22 Dec Rashifal stopped with KeyError 'rashifal-fast' after 198 s at "rashifal".
    "rashifal-fast": (0.9, 0.32, 0.85),
    "rashifal-faster": (1.0, 0.22, 0.65),
}

def phrases(text):
    import re
    return [part.strip() for part in re.split(r"(?<=[।!?])\s*|\s*[,;]\s*", text) if part.strip()]

# Pravachan: calm, loving storyteller (owner-approved Rashifal sample v5). Whole sentences so Kokoro keeps its
# own natural phrasing; no pitch-shift, echo or tempo change; spelling hints for words it reads oddly.
SAY = {"राशि वालों": "राशी वालों", "चंद्रमा": "चन्द्रमा", "त्रयोदशी": "त्रयो दशी", "स्वाति": "स्वाती", "भोलेनाथ": "भोले नाथ",
       "प्रदोष": "प्रदोष्", "साझेदारी": "साझे दारी", "दिनचर्या": "दिन चर्या", "रचनात्मकता": "रचनात्मक ता",
       "आत्मविश्वास": "आत्म विश्वास", "अहंकार": "अहन्कार", "सूर्याय": "सूर्याय्", "शिवलिंग": "शिव लिंग", "वृषभ": "वृषभ्"}
NUMBERS = ("एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस "
           "तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस").split()
WARM = ("प्रिय भक्तों", "सुप्रभात", "उपाय", "शुभ रंग", "और ")
EQ = "highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3000:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=2"

def pravachan_text(text):
    import re
    t = text.replace("ॐ", "ओम").replace("…", ",").replace("—", ",")
    t = re.sub("([कखगजफ])\u093c", r"\1", t)                     # ज़→ज, फ़→फ … but keep ड़ / ढ़
    t = t.translate({0x0958: "क", 0x0959: "ख", 0x095A: "ग", 0x095B: "ज", 0x095E: "फ"})
    t = re.sub(r"\b([0-9]{1,2})\b", lambda m: NUMBERS[int(m.group(1)) - 1] if 1 <= int(m.group(1)) <= 31 else m.group(1), t)
    for a, b in SAY.items():
        t = t.replace(a, b)
    return re.sub(r"\s*,(\s*,)*", ",", t)

# Katha: unhurried, with a pause at every comma and a longer rest between sentences (owner: "thoda thahrav").
PACE = {"pravachan": dict(gap=(.35, .55), end=.5, comma_words=18, comma_gap=.12),
        "katha": dict(gap=(.8, 1.05), end=1.0, comma_words=8, comma_gap=.32)}

def pravachan_audio(text, seed=0, pace="pravachan"):
    """Returns (float32 samples, rate) before EQ."""
    cfg = PACE[pace]
    import re
    import numpy as np
    rng = np.random.default_rng(seed)
    out, rate = [], None
    sentences = [s for s in re.split(r"(?<=[।?!])\s*", pravachan_text(text)) if s.strip()]
    for k, sentence in enumerate(sentences):
        parts = [sentence]
        if pace == "katha" and len(sentence.split()) >= cfg["comma_words"]:   # breathe at every comma
            parts = [x.strip() + "," for x in sentence.split(",")[:-1]] + [sentence.split(",")[-1].strip()]
            parts = [x for x in parts if x.strip(", ")]
        elif len(sentence.split()) >= cfg["comma_words"] and "," in sentence:   # a long sentence breathes once, at its first comma
            head, rest = sentence.split(",", 1)
            parts = [head + ",", rest.strip()]
        warm = sentence.startswith(WARM)
        for j, part in enumerate(parts):
            speed = .88 * (.95 if warm and j == 0 else 1) * rng.uniform(.98, 1.02)
            audio, sr = load_voice().create(part, voice="hm_psi", lang="hi", speed=speed)
            if rate is not None and rate != sr:
                raise ValueError("Voice sample rate changed")
            rate = sr
            out.append(np.asarray(audio, dtype=np.float32).reshape(-1))
            if j < len(parts) - 1:
                out.append(np.zeros(round(rate * cfg["comma_gap"]), dtype=np.float32))
        out.append(np.zeros(round(rate * (rng.uniform(*cfg["gap"]) if k < len(sentences) - 1 else cfg["end"])), dtype=np.float32))
    if rate is None:
        raise ValueError("Empty Hindi narration")
    return np.concatenate(out), rate

def make_voices(directory, lines, profile="sanatan"):
    import numpy as np
    import soundfile
    folder = Path(directory)
    folder.mkdir(exist_ok=True, parents=True)
    if profile in PACE:
        return _make_pravachan(folder, lines, profile)
    speed, pause, tail = PROFILES[profile]
    voices = []
    for i,line in enumerate(lines, 1):
        path = Path(media.voice_file(str(folder), line, f"kokoro-v3-hi-omega-{profile}-{speed}-{pause}-{tail}"))
        if not path.exists():
            chunks, rate = [], None
            for phrase in phrases(line["text"]):
                audio, sr = load_voice().create(phrase, voice="hm_omega", lang="hi", speed=speed)
                if rate is not None and rate != sr:
                    raise ValueError("Voice sample rate changed")
                rate = sr
                chunks.append(np.asarray(audio, dtype=np.float32).reshape(-1))
                chunks.append(np.zeros(round(rate * pause), dtype=np.float32))
            if not chunks or rate is None:
                raise ValueError("Empty Hindi narration")
            chunks[-1] = np.zeros(round(rate * tail), dtype=np.float32)
            audio = np.concatenate(chunks)
            tmp = path.with_suffix(".tmp")
            soundfile.write(tmp, audio, rate, format="WAV", subtype="PCM_16")
            tmp.replace(path)
        with wave.open(str(path)) as wav:
            duration = wav.getnframes() / wav.getframerate()
        voices.append((str(path), duration))
        print(f"Hindi narration {i}/{len(lines)} ready ({profile}, {duration:.1f}s)", flush=True)
    return voices

def _make_pravachan(folder, lines, pace="pravachan"):
    import subprocess
    import zlib
    import soundfile
    voices = []
    for i, line in enumerate(lines, 1):
        path = Path(media.voice_file(str(folder), line, f"kokoro-{pace}-v1-psi-0.88"))
        if not path.exists():
            audio, rate = pravachan_audio(line["text"], seed=zlib.crc32(line["text"].encode()), pace=pace)
            raw = path.with_suffix(".raw.wav")
            soundfile.write(raw, audio, rate, format="WAV", subtype="PCM_16")
            tmp = path.with_suffix(".tmp.wav")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af", EQ,
                            "-c:a", "pcm_s16le", str(tmp)], check=True)
            raw.unlink()
            tmp.replace(path)
        with wave.open(str(path)) as wav:
            duration = wav.getnframes() / wav.getframerate()
        voices.append((str(path), duration))
        print(f"Hindi narration {i}/{len(lines)} ready ({pace}, {duration:.1f}s)", flush=True)
    return voices
