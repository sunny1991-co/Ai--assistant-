"""Bhakti channel narration (Katha + Rashifal), chosen by the owner after listening to samples:
Microsoft's Hindi neural voices — Madhur (man) and, in Katha, Swara (woman) taking turns scene by scene —
at a calm but not slow pace. If Microsoft's service fails, the whole video is voiced by Google Gemini TTS
(Charon / Sulafat); if that fails too, by the local Kokoro voice. One provider per video, never a mix."""
import asyncio
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.request
import wave

import media

BACKOFF = (5, 10, 20)
LAST_PROVIDER = None            # read by independent.py for quality.json
RATE = "-6%"                    # owner: Madhur "katha-dheema" (-14%) was right, but "thoda fast bole"
EDGE = {"man": ("hi-IN-MadhurNeural", "-3Hz"), "woman": ("hi-IN-SwaraNeural", "-2Hz")}
GEMINI_MODEL = "gemini-3.8-flash-tts"
GEMINI = {"man": "Charon", "woman": "Sulafat"}
STYLE = ("Read the following Hindi text aloud in natural Indian Hindi, as a calm, warm, devotional kathavachak "
         "telling a sacred story to listeners: steady pace, gentle pauses at commas and full stops, heartfelt but not dramatic.\n\n")
TAIL = 0.5                      # seconds of silence after each scene

def speakers(lines, profile):
    """Katha: man and woman take turns scene by scene. Everything else: the man's voice."""
    return ["woman" if profile == "katha" and i % 2 else "man" for i in range(len(lines))]

def spoken(text):
    t = text.replace("ॐ", "ओम").replace("…", ",").replace("—", ",")
    return re.sub(r"\s*,(\s*,)*", ",", t).strip()

def _wav(src, dst, raw=None, trim=0.0):
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *(raw or []), "-i", str(src), "-af",
            (f"atrim=start={trim},asetpts=N/SR/TB,afade=t=in:d=0.04," if trim else "") + f"apad=pad_dur={TAIL}",
            "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)]
    subprocess.run(args, check=True)

def _seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()

async def _edge(text, voice, pitch, path):
    import edge_tts
    await asyncio.wait_for(edge_tts.Communicate(text, voice, rate=RATE, pitch=pitch).save(str(path)), timeout=90)

def edge_line(text, who, dst):
    voice, pitch = EDGE[who]
    mp3 = Path(dst).with_suffix(".tmp.mp3")
    for attempt, wait in enumerate((*BACKOFF, None), 1):
        try:
            asyncio.run(_edge(spoken(text), voice, pitch, mp3))
            break
        except Exception as exc:          # network / service errors: retry, then give up for the whole video
            if wait is None:
                raise RuntimeError(f"Microsoft voice failed: {type(exc).__name__}") from exc
            print(f"Bhakti voice attempt {attempt} failed ({type(exc).__name__}); retry in {wait}s", flush=True)
            time.sleep(wait)
    _wav(mp3, dst)
    mp3.unlink(missing_ok=True)

def gemini_audio(text, who, key):
    """Returns (bytes, is_wav, rate). Some replies are WAV files, others raw 16-bit PCM."""
    body = {"contents": [{"parts": [{"text": STYLE + spoken(text)}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI[who]}}}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                                 json.dumps(body, ensure_ascii=False).encode(),
                                 {"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=180) as r:
        part = json.loads(r.read())["candidates"][0]["content"]["parts"][0]["inlineData"]
    data = base64.b64decode(part["data"])
    rate = re.search(r"rate=(\d+)", part.get("mimeType", ""))
    return data, data[:4] == b"RIFF", rate.group(1) if rate else "24000"

def gemini_line(text, who, dst, key):
    for attempt, wait in enumerate((*BACKOFF, None), 1):
        try:
            data, is_wav, rate = gemini_audio(text, who, key)
            break
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError) as exc:
            if wait is None:
                raise RuntimeError(f"Gemini voice failed: {type(exc).__name__}") from exc
            print(f"Gemini voice attempt {attempt} failed ({type(exc).__name__}); retry in {wait}s", flush=True)
            time.sleep(wait)
    raw = Path(dst).with_suffix(".tmp.wav" if is_wav else ".tmp.pcm")
    raw.write_bytes(data)
    _wav(raw, dst, None if is_wav else ["-f", "s16le", "-ar", rate, "-ac", "1"], trim=0.09)   # 3.8 TTS clicks at the start
    raw.unlink(missing_ok=True)

def _all(folder, lines, who, provider, make):
    Path(folder).mkdir(parents=True, exist_ok=True)
    out = []
    for line, w in zip(lines, who):
        path = Path(media.voice_file(str(folder), line, f"{provider}-{w}-{RATE}"))
        if not path.exists():
            tmp = path.with_suffix(".part.wav")
            make(line["text"], w, tmp)
            tmp.replace(path)
        out.append((str(path), _seconds(path)))
    return out

def make_voices(directory, lines, profile="pravachan"):
    """Same contract as independent_voice.make_voices: [(wav path, seconds)] in line order."""
    global LAST_PROVIDER
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    who = speakers(lines, profile)
    try:
        out = _all(folder / "edge", lines, who, "edge-v1", edge_line)
        LAST_PROVIDER = "microsoft-madhur" + ("+swara" if "woman" in who else "")
        return out
    except Exception as exc:
        print(f"Microsoft voice unavailable ({exc}); the whole video uses Gemini TTS", flush=True)
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        try:
            out = _all(folder / "gemini", lines, who, "gemini-v1-" + GEMINI_MODEL, lambda t, w, d: gemini_line(t, w, d, key))
            LAST_PROVIDER = "gemini-charon" + ("+sulafat" if "woman" in who else "")
            return out
        except Exception as exc:
            print(f"Gemini voice unavailable ({exc}); the whole video uses the local Kokoro voice", flush=True)
    import independent_voice
    LAST_PROVIDER = "kokoro-" + profile
    return independent_voice.make_voices(str(folder / "kokoro"), lines, profile=profile)
