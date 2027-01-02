"""Blind listening: which of these takes sounds least like a machine?  python judge.py KEYNAME FILE.wav ..."""
import base64, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import video_watch, writer
files = sys.argv[2:]; ASK = ('Several takes of the same Hindi scene for a cute devotional 3D cartoon Short: a mother and her four-year-old son, little Hanuman. Judge like a strict Indian mother who hates AI voices. Answer one JSON object: "takes": {"<letter>": {"heard": every word as spoken, "child_sounds_like_real_small_child": 1-10, "mother_real": 1-10, "cute": 1-10, "feeling": 1-10, "who_speaks_wrong_line": list, "wrong_words": list, "sounds_ai_because": short with seconds}}, "best": letter, "order": letters best first.')
def part(f): 
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "1", "-b:a", "64k", f + ".mp3"], check=True); return {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(Path(f + ".mp3").read_bytes()).decode()}}
for turn, fs in enumerate((files, files[::-1])):
    parts = []
    for k, f in enumerate(fs): parts += [{"text": f"Voice {chr(65 + k)}:"}, part(f)]
    def post(url, body, headers, timeout=300): return writer._post(url, dict(body, contents=[{"role": "user", "parts": parts + [{"text": ASK}]}]), headers, timeout=timeout)
    try: print("JUDGE", {chr(65 + k): Path(f).stem for k, f in enumerate(fs)}, json.dumps(video_watch.ask(parts[1], [os.environ[sys.argv[1]]], models=("gemini-flash-lite-latest",), prompt=ASK, pause=5, post=post), ensure_ascii=False), flush=True)
    except Exception as e: print("JUDGE", type(e).__name__, str(e)[:120])  # noqa: BLE001,E701
