"""Experimental keyless Hindi neural narration. No silent fallback to Kokoro.
A dropped connection is retried (5/10/20 s); if the service stays down and SARVAM_API_KEY is set,
the whole episode is voiced by Sarvam's neural "shubh" instead (never a mix of two voices)."""
import asyncio
import os
from pathlib import Path
import subprocess
import time
import wave
import media

BACKOFF = (5, 10, 20)
LAST_PROVIDER = None  # read by independent.py for quality.json

VOICE = "hi-IN-MadhurNeural"
RATE = "+8%"   # lively creator pace (owner: the old -5% sounded dull)
PITCH = "+2Hz"

async def synthesize(text, path):
    import edge_tts
    await asyncio.wait_for(edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH).save(str(path)), timeout=90)

def make_voices(directory, lines):
    global LAST_PROVIDER
    LAST_PROVIDER = "edge-neural-" + VOICE + "-experimental"
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for i, line in enumerate(lines, 1):
        path = Path(media.voice_file(str(folder), line, "edge-neural-v2-" + VOICE + RATE + PITCH))
        if not path.exists():
            mp3 = path.with_suffix(".tmp.mp3")
            tmp = path.with_suffix(".tmp.wav")
            try:
                for attempt, wait in enumerate((*BACKOFF, None), 1):
                    try:
                        asyncio.run(synthesize(line["text"], mp3))
                        break
                    except Exception as exc:
                        if wait is None:
                            raise
                        print(f"Makeover voice line {i} attempt {attempt} failed ({type(exc).__name__}); retry in {wait}s", flush=True)
                        time.sleep(wait)
                subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(mp3),
                    "-af","apad=pad_dur=0.45","-ar","24000","-ac","1","-c:a","pcm_s16le",str(tmp)],check=True)
                with wave.open(str(tmp)) as w:
                    if w.getnframes() <= w.getframerate() * .5:
                        raise ValueError("Narration too short")
                tmp.replace(path)
            except Exception as exc:
                if os.getenv("SARVAM_API_KEY"):
                    print("Edge neural voice unavailable; using Sarvam neural voice (shubh) for the whole episode", flush=True)
                    LAST_PROVIDER = "sarvam-bulbul-v3-shubh"
                    return media.make_voices(str(folder / "sarvam"), lines, speaker="shubh")
                raise RuntimeError("MAKEOVER_VOICE_UNAVAILABLE: online neural voice failed; no robotic fallback.") from exc
            finally:
                mp3.unlink(missing_ok=True)
                tmp.unlink(missing_ok=True)
        with wave.open(str(path)) as w:
            duration = w.getnframes()/w.getframerate()
        out.append((str(path),duration))
        print(f"Makeover neural narration {i}/{len(lines)} ready ({duration:.1f}s)",flush=True)
    return out
