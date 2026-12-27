"""Before a Short is public (owner, 24 Dec: review competitors' videos, compare with ours, watch whole, only then upload): the most seen
Shorts on the same subject are found, and Gemini watches ours and theirs together, twice, in both orders, not knowing which is ours.
studio/lab/duel/jobs.json = [[name, channel, [searches], [word that must be in the title]]], studio/lab/duel/<name>.mp4 = ours.  python studio/lab/duel.py"""
import base64, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch, writer
here = Path(__file__).resolve().parent / "duel"; jobs = json.loads((here / "jobs.json").read_text())
ASK = ('Two Hindi Shorts on a similar subject: the FIRST video and the SECOND video. Watch both whole, with sound. You are a strict judge of what keeps an Indian phone viewer watching; neither is preferred, do not praise. '
       'Answer one JSON object only, texts in simple Hindi: "first": {"hook": 1-10, "pictures": 1-10, "voice": 1-10, "clarity": 1-10, "pace": 1-10, "ending": 1-10, "total": 1-10}, "second": {same keys}, '
       '"better": "first" or "second" or "equal", "why": one line, "first_weakest": the most important weakness with seconds, "second_weakest": the same for the second, '
       '"second_could_learn": one concrete thing, "first_could_learn": one concrete thing.')
def rivals(queries, words):
    ids = []
    ids += [q[3:] for q in queries if q.startswith("id:")]                       # rivals already known: no search units
    for q in [q for q in queries if not q.startswith("id:")]: ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "relevance", "maxResults": 40, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short"}).get("items", [])]
    v = [x for x in cr.videos(list(dict.fromkeys(ids))) if (10 <= x["seconds"] <= 182 or f"id:{x['id']}" in queries) and any(w.lower() in x["title"].lower() for w in words)]
    return sorted(v, key=lambda x: -x["views"])
def both(a, b, key):
    def post(url, body, headers, timeout=300): body = dict(body, contents=[{"role": "user", "parts": [{"text": "FIRST video:"}, a, {"text": "SECOND video:"}, b, {"text": ASK}]}]); return writer._post(url, body, headers, timeout=timeout)
    for n in range(2):
        try: return video_watch.ask(a, key, models=("gemini-flash-lite-latest",), prompt=ASK, pause=4, post=post)
        except Exception as e: err = f"{type(e).__name__} {str(e)[:120]}"; time.sleep(8)  # noqa: BLE001,E701
    return {"error": err}
def job(j):
    name, channel, queries, words = j; out = []
    try: top = rivals(queries, words)
    except Exception as e: return [f"DUEL {name} search {type(e).__name__} {str(e)[:100]}"]  # noqa: BLE001,E701
    for v in top[:8]: out.append(f"RIVAL {name} | {v['views']} views | {v['likes']} likes | {v['published'][:10]} | {v['seconds']}s | {v['id']} | {v['channel']} | {v['title'][:80]}")
    ours = {"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode((here / f"{name}.mp4").read_bytes()).decode()}}; key = video_watch.keys(channel)[:1]; seen = set()
    for v in top:
        if v["channel_id"] in seen or len(seen) == 2: continue
        seen.add(v["channel_id"]); them = video_watch.youtube_part(v["id"])
        if v["seconds"] > 182: them = {**them, "video_metadata": {"start_offset": "0s", "end_offset": "100s"}}       # a long film named by us: its first 100 seconds, the part a new viewer decides on
        for order, (a, b) in (("ours=second", (them, ours)), ("ours=first", (ours, them))): out.append(f"DUEL {name} {v['id']} {order} " + json.dumps(both(a, b, key), ensure_ascii=False))
    return out
with ThreadPoolExecutor(4) as p:
    for o in p.map(job, jobs): print("\n".join(o), flush=True)
print("DUEL units", dict(cr.UNITS))
