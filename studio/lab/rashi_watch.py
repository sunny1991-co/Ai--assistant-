"""Test only: how channels like ours tell the Rashifal: search (weekly, by first letter, one sign) and watch the winners.  python studio/lab/rashi_watch.py"""
import datetime, json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch

Q = {"weekly": ("साप्ताहिक राशिफल shorts", 14), "letter": ("S नाम वाले लोग राशि shorts", 60), "letter2": ("नाम के पहले अक्षर से राशि", 60), "kumbh": ("कुंभ राशि shorts दिसंबर", 10)}
now = datetime.datetime.now(datetime.timezone.utc)
found = {}
for kind, (q, days) in Q.items():
    try:
        s = cr.get("search", {"part": "snippet", "q": q, "type": "video", "order": "viewCount", "maxResults": 25, "regionCode": "IN", "relevanceLanguage": "hi",
                              "publishedAfter": (now - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")})
        ids = [i["id"]["videoId"] for i in s.get("items", [])]
        v = cr.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids)})["items"]
        rows = []
        for x in v:
            m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", x["contentDetails"]["duration"]); sec = sum(int(a or 0) * b for a, b in zip(m.groups(), (3600, 60, 1))) if m else 0
            age = max(.5, (now - datetime.datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 86400); n = int(x["statistics"].get("viewCount", 0))
            rows.append((n / age, n, sec, x["id"], x["snippet"]["channelTitle"], x["snippet"]["title"]))
        found[kind] = sorted(rows, reverse=True)
        for r in found[kind][:10]:
            print(f"FOUND {kind} | {r[0]:.0f}/day | {r[1]} | {r[2]}s | {r[3]} | {r[4]} | {r[5]}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("FOUND", kind, type(exc).__name__, str(exc)[:120], flush=True)
ask = ("Watch this Hindi horoscope Short with sound, whole. Answer only one JSON object, in simple Hindi: \"first_words\": exact spoken words of the first 5 seconds; \"script\": all spoken words exactly; "
       "\"how_it_addresses_people_who_do_not_know_their_sign\": e.g. name letters, dates, or nothing; \"voice\": man/woman, age, tone (friend, guru, scary, excited), speed; \"screen\": background and what moves; "
       "\"text\": size, colour, where, word by word or not; \"music\"; \"ending\": exact call to action; \"fear_or_false_promise\": any scary or impossible claim; \"why_people_stay\": one line.")
watch = ["qkozGo5M87A", "Pj3RPOwQ_jc", "q34ImxteMi4", "efzXX9oHxeM", "G1L8hVfM7ZY"]
for kind in ("weekly", "letter", "letter2"):
    watch += [r[3] for r in found.get(kind, []) if 8 <= r[2] <= 100][:1 if kind == "letter2" else 2]
for vid in dict.fromkeys(watch):
    try:
        print("SAW", vid, json.dumps(video_watch.ask(video_watch.youtube_part(vid), video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), prompt=ask, pause=5), ensure_ascii=False), flush=True)
    except Exception as exc:  # noqa: BLE001
        print("SAW", vid, type(exc).__name__, str(exc)[:120], flush=True)
