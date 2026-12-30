"""Read only: how the two most watched कुंभ channels tell the year and the day; script and way of speaking, to measure ours against.  python studio/lab/rashi_watch.py"""
import datetime, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
now = datetime.datetime.now(datetime.timezone.utc); ids = []
for q, days in (("कुंभ राशि 2027 राशिफल", 75), ("kumbh rashi 2027", 75), ("कुंभ राशि आज का राशिफल", 12)):
    try:
        r = cr.get("search", {"part": "snippet", "q": q, "type": "video", "order": "viewCount", "regionCode": "IN", "videoDuration": "medium", "maxResults": 25, "publishedAfter": (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")})
        ids += [x["id"]["videoId"] for x in r.get("items", [])]
    except Exception as e: print("SEARCH", type(e).__name__, str(e)[:160])
V = [v for v in cr.videos(list(dict.fromkeys(ids))) if any(w in v["title"].lower() for w in ("कुंभ", "कुम्भ", "kumbh", "aquarius")) and 180 < v["seconds"] < 1500]
V.sort(key=lambda v: -v["views"])
for v in V[:25]: print("LIST", v["views"], v["seconds"], v["published"][:10], v["id"], v.get("channel", "?"), "|", v["title"], flush=True)
pick = []
for v in V:
    if v.get("channel") not in [p.get("channel") for p in pick]: pick.append(v)
    if len(pick) == 3: break
Q = ('Watch this whole Hindi astrology film with sound, first to last second. You are a strict editor of scripts and of speaking; do not praise; "unsure" when unsure. One flat JSON object only, short simple Hindi, no lists of objects: "first_30s_words": the exact spoken words of the first 30 seconds, '
     '"hook": what holds the viewer, "beats": 8 strings "m:ss what is said", "example_lines": 4 exact spoken lines that touch the listener most, with time, "fear_or_promise": exact lines that frighten or promise too much, "speaks": who speaks, age, words per minute, pauses, where the voice rises and falls, warm or flat, human or machine, '
     '"pictures": what is seen, how often it changes, "music": "", "dates_and_times": how exact, "repeats": what is said again and again, "slow_parts": times, "why_people_stay": 3 strings, "scores": {"hook": 1-10, "script": 1-10, "voice": 1-10, "pictures": 1-10, "trust": 1-10}, "how_to_beat": 4 concrete strings')
key = video_watch.keys("sanatan")
for v in pick:
    for n in range(3):
        try: a = video_watch.ask(video_watch.youtube_part(v["id"]), key, models=("gemini-flash-lite-latest", "gemini-flash-latest"), prompt=Q, pause=15); break
        except Exception as e: a = {"error": f"{type(e).__name__} {str(e)[:160]}"}; time.sleep(25)
    print("FILM", v["id"], v["views"], v["seconds"], v.get("channel"), json.dumps(a, ensure_ascii=False), flush=True); time.sleep(10)
