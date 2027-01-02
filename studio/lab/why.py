"""Read only (owner, 25 Dec): why people subscribe to small channels with few videos: their biggest Short and ours watched whole, and every upload of two channels in order.  python studio/lab/why.py"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
V = {"sanatan": ["PKwR1rsstlg", "sHd2lilLC_U", "FzQvFz1Hl5I", "gxSmaTZz6iY"], "khoj": ["KNOAi5adrdI", "lKkkz6FYcko", "f1ud5yFOYHw", "H5OIEIoyGJ8"], "quiz": ["iwMLddw-nv8", "RnwUtR4BNxE", "HmxWe3-G8m8", "sb5bdSlP2Jw"]}
LIST = ["UCk_Q1sKby8oobREQxUYb88g"]
ASK = ('Watch this whole Short with sound to the last second. You advise a tiny channel that gets views too rarely and hardly any subscribers. Be strict, concrete, never praise. One JSON object only, values in short simple English: "first_3_seconds": what is seen and the exact first words; "question_opened": what the viewer must know; '
       '"answered_at_second"; "beats": list of at most 10 {"sec","what new thing happens"}; "seconds_between_new_things"; "made": real footage / AI clips that move / still pictures; "voice"; "subscribe_ask": exact words and second, or "none"; "reason_to_come_back": next part, series name, same characters, a promise, or "none"; '
       '"for_whom": which viewer feels meant; "why_share"; "weakest"; "scores": {"hook","story","pictures","sound","reason_to_subscribe"} each 1-10.')
def see(a):
    g, i = a; err = ""
    for n in range(3):
        try: return f"SAW {g} {i} " + json.dumps(video_watch.ask(video_watch.youtube_part(i), video_watch.keys(g)[:1], models=("gemini-flash-lite-latest",), prompt=ASK, pause=4), ensure_ascii=False)
        except Exception as e: err = f"SAW {g} {i} {type(e).__name__} {str(e)[:80]}"; time.sleep(12)  # noqa: BLE001,E701
    return err
seeds = {v["id"]: v for v in cr.videos([i for l in V.values() for i in l])}
for i, v in seeds.items(): print(f"VIDEO {i} | {v['views']} | {v['seconds']}s | {v['published'][:10]} | {v['channel']} | {v['title'][:90]} || {v['description'][:200]!r}")
for i in ("PKwR1rsstlg", "sHd2lilLC_U", "KNOAi5adrdI", "RnwUtR4BNxE", "iwMLddw-nv8"):
    c = cr.get("channels", {"part": "contentDetails,snippet", "id": seeds[i]["channel_id"]})["items"][0]; print("ABOUT", c["snippet"]["title"], repr(c["snippet"]["description"][:250]))
    r = cr.get("playlistItems", {"part": "contentDetails", "playlistId": c["contentDetails"]["relatedPlaylists"]["uploads"], "maxResults": 50})["items"]
    for v in sorted(cr.videos([x["contentDetails"]["videoId"] for x in r]), key=lambda x: x["published"]): print(f"  UP | {v['published'][:16]} | {v['views']} | {v['seconds']}s | {v['title'][:85]}")
def job(g): return [see((g, i)) for i in V[g]]
with ThreadPoolExecutor(3) as p:
    for r in p.map(job, V): print("\n".join(r), flush=True)
