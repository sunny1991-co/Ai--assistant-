"""Read only: this week's fastest videos of small channels like our three, beside our own latest; the best are watched whole.  python studio/lab/compete.py"""
import datetime, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
now = datetime.datetime.now(datetime.timezone.utc)
Q = {"sanatan": ["bal hanuman shorts", "भक्ति कहानी shorts", "साप्ताहिक राशिफल 2027"], "khoj": ["रहस्य shorts hindi", "रोचक तथ्य इतिहास shorts", "ऐसा क्यों होता है shorts"], "quiz": ["gk quiz hindi shorts", "current affairs quiz shorts december 2026", "gk question ssc shorts"]}
OUR = {"sanatan": dict(mine="YT_TOKEN_OWNER"), "khoj": dict(mine="YT_REFRESH_TOKEN_KHOJ"), "quiz": dict(handle="@khulapitarahindi")}
def age(v): return max(.5, (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400)
def ours(name):
    o = OUR[name]; tok = cr.access_token(os.environ[o["mine"]]) if "mine" in o else None
    c = cr.get("channels", {"part": "statistics,contentDetails", **({"mine": "true"} if tok else {"forHandle": o["handle"]})}, tok)["items"][0]
    i = cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50}, tok)["items"]
    s = c["statistics"]; return dict(subs=int(s.get("subscriberCount", 0)), total=int(s["viewCount"]), n=int(s["videoCount"])), cr.videos([x["contentDetails"]["videoId"] for x in i])
def market(name):
    ids = []
    for q in Q[name]:
        s = cr.get("search", {"part": "id", "q": q, "type": "video", "order": "viewCount", "maxResults": 40, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short",
                              "publishedAfter": (now - datetime.timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ")}); ids += [i["id"]["videoId"] for i in s.get("items", [])]
    v = cr.videos(list(dict.fromkeys(ids))); subs = {}
    for k in range(0, len(cs := list({x["channel_id"] for x in v})), 50):
        for c in cr.get("channels", {"part": "statistics", "id": ",".join(cs[k:k + 50])})["items"]: subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
    for x in v: x["subs"] = subs.get(x["channel_id"], 0); x["day"] = x["views"] / age(x)
    return sorted([x for x in v if 0 < x["subs"] < 300000], key=lambda x: -x["day"])
ask = ("Watch this whole Hindi Short with sound. Be strict and concrete; never praise. Answer one JSON object only, values in simple Hindi: \"first_2_seconds\": exact words and picture; \"topic\"; \"open_question\": what the viewer waits for and at which second it is answered; "
       "\"voice\": who, tone, speed; \"picture\": real/AI/animation, how much really moves; \"seconds_per_shot\": number; \"text\": size, place; \"music\"; \"ending\"; \"why_people_stay\": one line; \"weakest_thing\": one line; \"score\": 0-10.")
def job(name):
    out = []
    try:
        head, mine = ours(name); out.append(f"OURS {name} | {head}")
        for v in mine: out.append(f"OURS {name} | {v['published'][:10]} | {v['views']} views | {v['likes']} likes | {v['seconds']}s | {v.get('id','')} | {v['title'][:90]}")
    except Exception as e: out.append(f"OURS {name} {type(e).__name__} {str(e)[:100]}")  # noqa: BLE001,E701
    try:
        top = market(name)
        for v in top[:14]: out.append(f"THEIRS {name} | {v['day']:.0f}/day | {v['views']} | subs {v['subs']} | {v['seconds']}s | {v['id']} | {v['channel']} | {v['title'][:90]}")
    except Exception as e: return out + [f"THEIRS {name} {type(e).__name__} {str(e)[:100]}"]  # noqa: BLE001,E701
    seen = set(); pick = []
    for v in top:
        if v["channel_id"] not in seen and 12 <= v["seconds"] <= 100: seen.add(v["channel_id"]); pick.append(v)
    watch = [("THEM", v["id"]) for v in pick[:3]] + [("US", v["id"]) for v in mine if v.get("id") and v["seconds"] <= 180][:1]
    for who, vid in watch:
        for n in range(2):
            try:
                out.append(f"SAW {name} {who} {vid} " + json.dumps(video_watch.ask(video_watch.youtube_part(vid), video_watch.keys(name)[:1], models=("gemini-flash-lite-latest",), prompt=ask, pause=4), ensure_ascii=False)); break
            except Exception as e: err = f"SAW {name} {who} {vid} {type(e).__name__} {str(e)[:80]}"; time.sleep(8)  # noqa: BLE001,E701
        else: out.append(err)
    return out
last = (Path(__file__).resolve().parent / "daily" / "run.txt").read_text().strip().splitlines()[-1]
if " SEARCH " in last:          # one look at a subject: "date SEARCH days | words | words"; nothing else is read or watched
    days, *words = [x.strip() for x in last.split(" SEARCH ")[1].split("|")]; ids = []
    for q in words:
        for o in ("viewCount", "date"):
            r = cr.get("search", {"part": "id", "q": q, "type": "video", "order": o, "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi", "publishedAfter": (now - datetime.timedelta(days=int(days))).strftime("%Y-%m-%dT%H:%M:%SZ")}); ids += [i["id"]["videoId"] for i in r.get("items", [])]
    v = cr.videos(list(dict.fromkeys(ids))); subs = {}
    for k in range(0, len(cs := list({x["channel_id"] for x in v})), 50):
        for c in cr.get("channels", {"part": "statistics", "id": ",".join(cs[k:k + 50])})["items"]: subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
    for x in sorted(v, key=lambda x: -x["views"]): print(f"FOUND {x['views']} | {x['published'][:10]} | subs {subs.get(x['channel_id'], 0)} | {x['seconds']}s | {x['id']} | {x['channel'][:30]} | {x['title'][:90]}")
    print("OURS units", dict(cr.UNITS)); sys.exit()
with ThreadPoolExecutor(3) as p:
    for o in p.map(job, Q): print("\n".join(o), flush=True)
print("OURS units", dict(cr.UNITS))
