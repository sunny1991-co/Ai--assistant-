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
}

def phrases(text):
    import re
    return [part.strip() for part in re.split(r"(?<=[।!?])\s*|\s*[,;]\s*", text) if part.strip()]

def make_voices(directory, lines, profile="sanatan"):
    import numpy as np
    import soundfile
    folder = Path(directory)
    folder.mkdir(exist_ok=True, parents=True)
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
