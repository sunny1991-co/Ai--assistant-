"""Read only: one channel the owner sent, its numbers and its best and newest Shorts watched whole.  python studio/lab/onechannel.py"""
import json, sys, time, statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
HANDLE = "@vichitra4u"
ASK = ('Watch this Short from the first to the last second. Answer one JSON object only, short simple English: "subject"; "first_words": exact opening sentence in its own language; "first_2_seconds": what is seen; "language"; '
       '"made": "real footage"/"stock footage"/"AI video clips"/"3D animation"/"still pictures moved"/"mix"; "voice": who speaks, human or machine-like, on screen or behind; "characters": list; "clips": number of shots; "longest_clip_seconds"; "real_motion_percent"; '
       '"story": the course in three sentences; "ending"; "loops": true/false; "text_on_screen"; "music_and_sounds"; "why_watched": 2 reasons; "faults": up to 3 with seconds; "true_facts": does anything sound false; "watermark"; "picture_quality": 1-10; "total": 1-10.')
CREDITS = "MRRN_iPhu6I,TkgID59s8cI,lEuiUpnBmZY,iHJfBOKLvaE"      # empty = the whole look at HANDLE
if CREDITS:
    for x in cr.get("videos", {"part": "snippet,contentDetails,status", "id": CREDITS})["items"]:
        print("CREDIT", x["id"], "licensedContent", x["contentDetails"].get("licensedContent"), x["status"].get("license"), "|", x["snippet"]["description"][:1500].replace("\n", " / "), flush=True)
    sys.exit(0)
c = cr.get("channels", {"part": "snippet,statistics,contentDetails", "forHandle": HANDLE})["items"][0]; s = c["statistics"]
print("CHANNEL", c["id"], c["snippet"]["title"], "| since", c["snippet"]["publishedAt"][:10], "|", c["snippet"].get("country"), "| subs", s.get("subscriberCount"), "| views", s.get("viewCount"), "| videos", s.get("videoCount"), "|", c["snippet"]["description"][:300].replace("\n", " "), flush=True)
ids, tok = [], None
for _ in range(6):
    q = {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50}
    if tok: q["pageToken"] = tok
    r = cr.get("playlistItems", q); ids += [i["contentDetails"]["videoId"] for i in r["items"]]; tok = r.get("nextPageToken")
    if not tok: break
v = []
for i in range(0, len(ids), 50): v += cr.videos(ids[i:i + 50])
v.sort(key=lambda x: x["published"], reverse=True); w = [x["views"] for x in v]
print("SAMPLE", len(v), "median", statistics.median(w), "last 20 median", statistics.median(w[:20]), "over 1 lakh", sum(x >= 1e5 for x in w), "over 10 lakh", sum(x >= 1e6 for x in w), flush=True)
top = sorted(v, key=lambda x: -x["views"])[:12]
for tag, l in (("TOP", top), ("NEW", v[:20])):
    for x in l: print(tag, x["views"], x["published"][:10], f"{x['seconds']}s", x["id"], x["title"][:90], flush=True)
def see(x):
    for n in range(2):
        try: return f"SAW {x['id']} {x['views']} " + json.dumps(video_watch.ask(video_watch.youtube_part(x["id"]), video_watch.keys("khoj")[:1], models=("gemini-flash-lite-latest",), prompt=ASK, pause=4), ensure_ascii=False)
        except Exception as e: err = f"SAW {x['id']} {type(e).__name__} {str(e)[:80]}"; time.sleep(6)  # noqa: BLE001,E701
    return err
pick = {x["id"]: x for x in top[:4] + v[:2]}.values()
with ThreadPoolExecutor(3) as p:
    for line in p.map(see, pick): print(line, flush=True)
