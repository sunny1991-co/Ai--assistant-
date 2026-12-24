"""Blind listening: which of these takes sounds least like a machine?  python judge.py KEYNAME FILE.wav ..."""
import base64, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import video_watch, writer
files = sys.argv[2:]; ASK = ('Several voices say the same Hindi text. Judge like a strict Indian listener who hates AI voices: rhythm, breath, feeling, natural Hindi accent. Answer one JSON object: "takes": {"<letter>": {"heard": every word exactly as spoken from the very first sound, also English or extra words, "human": 1-10, "sounds_ai_because": short with seconds, "wrong_words": list with seconds, "too_slow_or_fast": short}}, "most_human": letter, "order": letters best first.')
def part(f): 
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "1", "-b:a", "64k", f + ".mp3"], check=True); return {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(Path(f + ".mp3").read_bytes()).decode()}}
for turn, fs in enumerate((files, files[::-1])):
    parts = []
    for k, f in enumerate(fs): parts += [{"text": f"Voice {chr(65 + k)}:"}, part(f)]
    def post(url, body, headers, timeout=300): return writer._post(url, dict(body, contents=[{"role": "user", "parts": parts + [{"text": ASK}]}]), headers, timeout=timeout)
    try: print("JUDGE", {chr(65 + k): Path(f).stem for k, f in enumerate(fs)}, json.dumps(video_watch.ask(parts[1], [os.environ[sys.argv[1]]], models=("gemini-flash-lite-latest",), prompt=ASK, pause=5, post=post), ensure_ascii=False), flush=True)
    except Exception as e: print("JUDGE", type(e).__name__, str(e)[:120])  # noqa: BLE001,E701
