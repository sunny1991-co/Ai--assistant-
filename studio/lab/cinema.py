"""Read only (owner, 25 Dec: keep improving the cinematic look by watching other channels): the most seen animated/AI story Shorts near our three channels
are watched whole, shot by shot: who moves, how the camera moves, light, cuts, sound.  python studio/lab/cinema.py"""
import datetime, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
Q = {"quiz": ["आदिमानव ai video shorts", "ai kahani hindi shorts", "bandar apna dost ai shorts"], "khoj": ["ai generated realistic video hindi shorts", "ai facts hindi shorts 3d animation", "ai cinematic history hindi shorts"], "sanatan": ["bhakti ai video shorts krishna", "mahadev ai cinematic shorts", "hanuman ai video shorts"]}
OURS = {"khoj": ["sDPVvmqEkno", "H5OIEIoyGJ8"], "sanatan": ["F9jZgPniEmU"], "quiz": []}
ASK = ('Watch this whole Short with sound, as a film director who must make one that looks better. Be strict and concrete, never praise. Answer one JSON object only, values in short simple English: "made": "real footage" or "AI video clips" or "3D animation" or "still pictures moved"; '
       '"picture_sharpness": 1-10; "real_or_plastic": one line; "cinematic": 1-10; "body_motion": 1-10; "faces_stay_same": 1-10; "mouth_clear": 1-10; "shots": list of at most 6 objects {"sec": start-end, "size": "wide/medium/close", "camera": exact movement, "action": what the body really does, "light": where from}; "average_shot_seconds": number; "speech": "characters speak on screen" or "narrator" or "song only"; '
       '"lips": do lips match; "sound": music and effects and when they hit; "first_2_seconds"; "three_tricks": the three things that make it look like cinema; "faults": visible AI faults; "why_people_stay": one line.')
def job(name):
    ids, out = [], []
    for q in Q[name]:
        try: ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "viewCount", "maxResults": 40, "regionCode": "IN", "videoDuration": "short", "publishedAfter": since}).get("items", [])]
        except Exception as e: out.append(f"SEARCH {name} {type(e).__name__} {str(e)[:100]}")  # noqa: BLE001,E701
    pick, seen = [], set()
    for v in sorted([x for x in cr.videos(list(dict.fromkeys(ids))) if 10 <= x["seconds"] <= 75], key=lambda x: -x["views"]):
        if v["channel_id"] in seen: continue
        seen.add(v["channel_id"]); pick.append(v)
        if len(pick) == 9: break
    pick += [dict(v, title='OURS ' + v['title']) for v in cr.videos(OURS[name])] if OURS[name] else []
    for v in pick:
        out.append(f"FOUND {name} | {v['views']} views | {v['published'][:10]} | {v['seconds']}s | {v['id']} | {v['channel']} | {v['title'][:80]}")
        for n in range(2):
            try: out.append(f"SAW {name} {v['id']} " + json.dumps(video_watch.ask(video_watch.youtube_part(v["id"]), video_watch.keys(name)[:1], models=("gemini-flash-lite-latest",), prompt=ASK, pause=4), ensure_ascii=False)); break
            except Exception as e: err = f"SAW {name} {v['id']} {type(e).__name__} {str(e)[:80]}"; time.sleep(8)  # noqa: BLE001,E701
        else: out.append(err)
    return out
with ThreadPoolExecutor(3) as p:
    for o in p.map(job, Q): print("\n".join(o), flush=True)
print("CINEMA units", dict(cr.UNITS))
