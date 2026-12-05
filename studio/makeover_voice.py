"""Experimental keyless Hindi neural narration. No silent fallback to Kokoro."""
import asyncio
import os
from pathlib import Path
import subprocess
import wave
import media

VOICE = "hi-IN-MadhurNeural"
RATE = "-5%"

async def synthesize(text, path):
    import edge_tts
    await asyncio.wait_for(edge_tts.Communicate(text, VOICE, rate=RATE).save(str(path)), timeout=90)

def make_voices(directory, lines):
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for i, line in enumerate(lines, 1):
        path = Path(media.voice_file(str(folder), line, "edge-neural-v1-" + VOICE + RATE))
        if not path.exists():
            mp3 = path.with_suffix(".tmp.mp3")
            tmp = path.with_suffix(".tmp.wav")
            try:
                asyncio.run(synthesize(line["text"], mp3))
                subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(mp3),
                    "-af","apad=pad_dur=0.45","-ar","24000","-ac","1","-c:a","pcm_s16le",str(tmp)],check=True)
                with wave.open(str(tmp)) as w:
                    if w.getnframes() <= w.getframerate() * .5:
                        raise ValueError("Narration too short")
                tmp.replace(path)
            except Exception as exc:
                raise RuntimeError("MAKEOVER_VOICE_UNAVAILABLE: online neural voice failed; no robotic fallback.") from exc
            finally:
                mp3.unlink(missing_ok=True)
                tmp.unlink(missing_ok=True)
        with wave.open(str(path)) as w:
            duration = w.getnframes()/w.getframerate()
        out.append((str(path),duration))
        print(f"Makeover neural narration {i}/{len(lines)} ready ({duration:.1f}s)",flush=True)
    return out
