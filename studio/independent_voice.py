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

def make_voices(directory, lines):
    import soundfile
    folder = Path(directory)
    folder.mkdir(exist_ok=True, parents=True)
    voices = []
    for i,line in enumerate(lines, 1):
        path = Path(media.voice_file(str(folder), line, "kokoro-v1-hi-omega"))
        if not path.exists():
            audio, rate = load_voice().create(line["text"], voice="hm_omega", lang="hi", speed=0.98)
            tmp = path.with_suffix(".tmp")
            soundfile.write(tmp, audio, rate, format="WAV", subtype="PCM_16")
            tmp.replace(path)
        with wave.open(str(path)) as wav:
            duration = wav.getnframes() / wav.getframerate()
        voices.append((str(path), duration))
        print(f"Hindi narration {i}/{len(lines)} ready", flush=True)
    return voices
