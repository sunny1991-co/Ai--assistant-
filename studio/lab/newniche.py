"""Read only: which kind of new Hindi channel could take the quiz channel's place? Small channels' Shorts of the last 45 days, topic by topic; the best one of each is watched.  python studio/lab/newniche.py"""
import datetime, json, os, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
now = datetime.datetime.now(datetime.timezone.utc)
Q = {"kids_moral": ["बच्चों की नैतिक कहानी cartoon shorts", "moral story hindi animation shorts"], "ai_story_emotional": ["ai animation kahani hindi shorts", "गरीब माँ बेटा कहानी ai shorts"], "animal_ai_story": ["cat ai story hindi shorts", "जानवरों की कहानी ai shorts"],
     "akbar_birbal": ["अकबर बीरबल shorts", "तेनालीराम shorts"], "riddles": ["paheli shorts hindi dimag", "जासूसी पहेली कौन चोर shorts"], "horror": ["horror story hindi shorts animation", "भूत की कहानी shorts"],
     "history_heroes": ["शिवाजी महाराज महाराणा प्रताप कहानी shorts ai", "इतिहास की वीर कहानी shorts"], "body_health_3d": ["शरीर में क्या होता है 3d animation hindi shorts", "human body facts hindi shorts"], "what_if": ["क्या होगा अगर shorts hindi", "what if hindi shorts ai"], "study_kids": ["science experiment hindi students shorts", "bacchon ke liye gk hindi cartoon shorts"]}
def age(v): return max(1, (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400)
ask = ("Watch this whole Short with sound. Strict and concrete. One JSON object only, short values in simple Hindi: \"what_happens\"; \"first_2_seconds\"; \"why_people_stay\"; \"picture\": real/AI/animation and how much really moves; \"voice\"; \"weakest_thing\"; \"ai_pictures_with_camera_motion_enough\": yes/no and why; \"score\": 0-10.")
def job(n):
    out = []
    try:
        ids = []
        for q in Q[n]: ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "viewCount", "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short", "publishedAfter": (now - datetime.timedelta(days=45)).strftime("%Y-%m-%dT%H:%M:%SZ")}).get("items", [])]
        v = cr.videos(list(dict.fromkeys(ids))); C = {}; cs = list({x["channel_id"] for x in v}); kid = {}
        for k in range(0, len(cs), 50):
            for c in cr.get("channels", {"part": "statistics,snippet", "id": ",".join(cs[k:k + 50])})["items"]: C[c["id"]] = (int(c["statistics"].get("subscriberCount", 0)), int(c["statistics"]["videoCount"]), int(c["statistics"]["viewCount"]), c["snippet"]["publishedAt"][:7])
        vi = [x["id"] for x in v]
        for k in range(0, len(vi), 50):
            for x in cr.get("videos", {"part": "status", "id": ",".join(vi[k:k + 50])})["items"]: kid[x["id"]] = x["status"].get("madeForKids")
        s = [x for x in v if x["channel_id"] in C and 0 < C[x["channel_id"]][0] < 30000 and x["seconds"] <= 180]; s.sort(key=lambda x: -x["views"])
        out.append(f"SUM {n} | found {len(v)} | small channels {len({x['channel_id'] for x in s})} | median views {st.median([x['views'] for x in s]) if s else 0:.0f} | small with 1 lakh+ {len({x['channel_id'] for x in s if x['views'] >= 1e5})} | made for kids {sum(bool(kid.get(x['id'])) for x in s)}/{len(s)}")
        seen = set(); pick = []
        for x in s:
            if x["channel_id"] in seen: continue
            seen.add(x["channel_id"]); pick.append(x); c = C[x["channel_id"]]
            if len(pick) <= 7: out.append(f"TOP {n} | {x['views']} | {age(x):.0f}d | subs {c[0]} | {c[1]} videos | since {c[3]} | avg {c[2]//max(1,c[1])} | kids {kid.get(x['id'])} | {x['seconds']}s | {x['id']} | {x['channel']} | {x['title'][:80]}")
        for x in pick[:1]:
            for t in range(2):
                try: out.append(f"SAW {n} {x['id']} " + json.dumps(video_watch.ask(video_watch.youtube_part(x["id"]), video_watch.keys("quiz")[:1], models=("gemini-flash-lite-latest",), prompt=ask, pause=3), ensure_ascii=False)); break
                except Exception as e: err = f"SAW {n} {type(e).__name__} {str(e)[:80]}"; time.sleep(5)  # noqa: BLE001,E701
            else: out.append(err)
    except Exception as e: out.append(f"SUM {n} {type(e).__name__} {str(e)[:120]}")  # noqa: BLE001,E701
    return out
with ThreadPoolExecutor(5) as p:
    for o in p.map(job, Q): print("\n".join(o), flush=True)
print("SUM units", dict(cr.UNITS))
