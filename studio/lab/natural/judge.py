"""Blind listening: which of these takes sounds least like a machine?  python judge.py KEYNAME FILE.wav ..."""
import base64, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import video_watch, writer
files = sys.argv[2:]; ASK = ('Several voices say the same Hindi text. It must sound like a real old village pandit ji / kathavachak, sing-song, drawn-out, aged, not a studio announcer. Judge like a strict Indian listener who hates AI voices: rhythm, breath, feeling, natural Hindi accent. Answer one JSON object: "takes": {"<letter>": {"heard": every word exactly as spoken from the very first sound, also English or extra words, "human": 1-10, "real_pandit": 1-10, "age_heard": number, "english_directions_read_aloud_until_second": number or 0, "sounds_ai_because": short with seconds, "wrong_words": list with seconds, "words_that_sound_like_AI": list of {"word", "second", "why": mispronounced, too clean, robotic, strange stress, cut, swallowed or bookish word nobody says}, "too_slow_or_fast": short}}, "most_like_real_pandit": letter, "order": letters most pandit-like first.')
def part(f): 
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "1", "-b:a", "64k", f + ".mp3"], check=True); return {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(Path(f + ".mp3").read_bytes()).decode()}}
for turn, fs in enumerate((files, files[::-1])):
    parts = []
    for k, f in enumerate(fs): parts += [{"text": f"Voice {chr(65 + k)}:"}, part(f)]
    def post(url, body, headers, timeout=300): return writer._post(url, dict(body, contents=[{"role": "user", "parts": parts + [{"text": ASK}]}]), headers, timeout=timeout)
    try: print("JUDGE", {chr(65 + k): Path(f).stem for k, f in enumerate(fs)}, json.dumps(video_watch.ask(parts[1], [os.environ[sys.argv[1]]], models=("gemini-flash-lite-latest",), prompt=ASK, pause=5, post=post), ensure_ascii=False), flush=True)
    except Exception as e: print("JUDGE", type(e).__name__, str(e)[:120])  # noqa: BLE001,E701
