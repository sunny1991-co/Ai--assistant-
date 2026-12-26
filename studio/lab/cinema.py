"""Read only (owner, 25 Dec: keep improving the cinematic look by watching other channels): the most seen animated/AI story Shorts near our three channels
are watched whole, shot by shot: who moves, how the camera moves, light, cuts, sound.  python studio/lab/cinema.py"""
import datetime, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=120)).strftime("%Y-%m-%dT%H:%M:%SZ")
Q = {"quiz": ["bandar apna dost ai", "ai generated short film hindi veo", "ai monkey vlog hindi shorts"], "khoj": ["veo 3 ai video hindi shorts", "ai vlog hindi himalaya baba shorts", "sora ai video hindi shorts"], "sanatan": ["ai mahabharat cinematic shorts", "ai ramayan realistic shorts hindi", "ai movie scene hindi shorts"]}
OURS = {"quiz": ["U3877to6ymk", "kQXB_gPxzBI", "4jiLcyMh0hc"], "khoj": ["sDPVvmqEkno", "Yf8y5z26ayU"], "sanatan": ["fFF5K23ZWWM", "VTktjDdTF2k", "_Pv-hWP-V3M"]}
ASK = ('You are a strict picture-quality inspector. Watch this Short from the first to the last second. First decide how it was made. Then judge ONLY the quality of the AI pictures and motion, not the subject. Be concrete, give seconds, never praise. Answer one JSON object only, short simple English: '
       '"made": "real footage" or "AI video clips" or "3D animation made by hand" or "still pictures moved"; "sure": 1-10; "tool_guess"; "look": "photo-real" or "3D cartoon" or "painting"; "clips": number of different shots; "longest_clip_seconds"; "seconds_with_real_motion": number; "length_seconds"; '
       '"start": what is seen and how good, first 3 s; "middle"; "end"; "sharp": 1-10; "motion": 1-10; "faces": 1-10; "hands": 1-10; "same_person_all_through": 1-10; "mouth_when_speaking": 1-10 or null if nobody speaks on screen; "water_fire_cloth": 1-10 or null; "camera": 1-10; "sound": 1-10; "real_sounds": list; "faults": list of up to 4 with seconds; "best_moment": with second and why; "total": 1-10.')
class Now(list):
    def append(self, x): print(x, flush=True)      # at once, so a stopped run loses nothing
def job(name):
    ids, out = [], Now()
    for q in Q[name]:
        try: ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "viewCount", "maxResults": 40, "regionCode": "IN", "videoDuration": "short", "publishedAfter": since}).get("items", [])]
        except Exception as e: out.append(f"SEARCH {name} {type(e).__name__} {str(e)[:100]}")  # noqa: BLE001,E701
    pick, seen = [], set()
    for v in sorted([x for x in cr.videos(list(dict.fromkeys(ids))) if 10 <= x["seconds"] <= 75], key=lambda x: -x["views"]):
        if v["channel_id"] in seen: continue
        seen.add(v["channel_id"]); pick.append(v)
        if len(pick) == 6: break
    pick += [dict(v, title='OURS ' + v['title']) for v in cr.videos(OURS[name])] if OURS[name] else []
    for v in pick:
        out.append(f"FOUND {name} | {v['views']} views | {v['published'][:10]} | {v['seconds']}s | {v['id']} | {v['channel']} | {v['title'][:80]}")
        for n in range(2):
            try: out.append(f"SAW {name} {v['id']} " + json.dumps(video_watch.ask(video_watch.youtube_part(v["id"]), video_watch.keys(name)[:1], models=("gemini-flash-lite-latest",), prompt=ASK, pause=4), ensure_ascii=False)); break
            except Exception as e: err = f"SAW {name} {v['id']} {type(e).__name__} {str(e)[:80]}"; time.sleep(8)  # noqa: BLE001,E701
        else: out.append(err)
    return out
with ThreadPoolExecutor(3) as p:
    list(p.map(job, Q))
print("CINEMA units", dict(cr.UNITS))
