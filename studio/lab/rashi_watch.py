"""Read only: our कुंभ film before the same judge as the most watched ones, then ours beside each of two, both orders; script and way of speaking.  python studio/lab/rashi_watch.py"""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import video_watch, writer
OURS = Path(__file__).resolve().parent / "kumbhw/ours.mp4"; RIVALS = ["kgRPlH4MqMQ", "EStKQAhDBfw"]; M = ("gemini-flash-lite-latest", "gemini-flash-latest")
Q = ('Watch this whole Hindi astrology film with sound, first to last second. You are a strict editor of scripts and of speaking; do not praise; "unsure" when unsure. One flat JSON object only, short simple Hindi, no lists of objects: "first_30s_words": the exact spoken words of the first 30 seconds, '
     '"hook": what holds the viewer, "beats": 8 strings "m:ss what is said", "example_lines": 4 exact spoken lines that touch the listener most, with time, "fear_or_promise": exact lines that frighten or promise too much, "speaks": who speaks, age, words per minute, pauses, where the voice rises and falls, warm or flat, human or machine, '
     '"pictures": what is seen, how often it changes, "music": "", "dates_and_times": how exact, "repeats": what is said again and again, "slow_parts": times, "why_people_stay": 3 strings, "scores": {"hook": 1-10, "script": 1-10, "voice": 1-10, "pictures": 1-10, "trust": 1-10}, "how_to_beat": 4 concrete strings')
ASK = ('Two Hindi astrology films on the same sign and year: the FIRST and the SECOND. Watch and listen to both. You are a strict judge of SCRIPT and of SPEAKING; neither is preferred, do not praise, do not guess who made them. One flat JSON object only, texts in simple short Hindi: '
       '"script_first": 1-10, "script_second": 1-10, "speaking_first": 1-10, "speaking_second": 1-10, "would_watch_to_end": "first" or "second" or "equal", "better_script": "first" or "second" or "equal", "better_speaking": "first" or "second" or "equal", "why": two lines, '
       '"first_weakest_lines": 3 exact lines with time that bore or sound written, not spoken, "second_weakest_lines": the same, "first_speaking_faults": with time, "second_speaking_faults": with time, "first_could_learn": 3 concrete things, "second_could_learn": 3 concrete things')
KEYS = video_watch.keys("sanatan"); key = KEYS[:1]; up = video_watch.upload(OURS, key[0]); mine = {"file_data": {"file_uri": up["uri"], "mime_type": "video/mp4"}}
def cut(p): return dict(p, video_metadata={"start_offset": "0s", "end_offset": "240s"})
def go(name, part, prompt, post=None):
    for n in range(3):
        try: print(name, json.dumps(video_watch.ask(part, key, models=M, prompt=prompt, pause=15, **({"post": post} if post else {})), ensure_ascii=False), flush=True); return
        except Exception as e: err = f"{type(e).__name__} {str(e)[:160]}"; time.sleep(25)
    print(name, "ERROR", err, flush=True)
go("OURS", mine, Q)
for v in RIVALS:
    for order in ("ours first", "ours second"):
        a, b = cut(mine), cut(video_watch.youtube_part(v)); a, b = (a, b) if order == "ours first" else (b, a)
        def post(url, body, headers, timeout=300, a=a, b=b): return writer._post(url, dict(body, contents=[{"role": "user", "parts": [{"text": "FIRST:"}, a, {"text": "SECOND:"}, b, {"text": ASK}]}]), headers, timeout=timeout)
        go(f"DUEL {v} {order}", a, ASK, post); time.sleep(10)
video_watch.forget(up, key[0])
# run 1: our film as a small rough copy
