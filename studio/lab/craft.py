"""How the model channel makes its films: shot by shot, only the craft (camera, light, movement, sound, telling), never its words or pictures to copy."""
import json,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import video_watch
JOBS=[(v,a,a+50) for v,a in (("vRaUvlebMkA",0),("vRaUvlebMkA",420),("jTJfm-e7WoY",0),("jTJfm-e7WoY",300),("EH8rYPDqUfM",0),("EH8rYPDqUfM",300))]
ASK=('You are a film editor studying craft. Watch this part with sound. Count carefully, do not praise, say "unsure" when unsure. One JSON object only: '
'"shots": [{"from":"m:ss","seconds":n,"size":"wide/medium/close/detail/aerial","camera":"still/push in/pull out/pan/tilt/track/handheld","what_moves":"what really moves inside the picture, or nothing","light":"few words","people":n}] for every shot, '
'"average_shot_seconds": n, "share_with_real_movement_inside": percent, "order_of_sizes": one line, "colour_look": one line, "transitions": one line, "voice": {"speed":..,"pauses":..,"emotion":..}, "music": one line with where it rises or stops, '
'"sound_effects": list, "text_on_screen": one line, "how_it_hooks": one line, "how_curiosity_is_kept": one line, "weaknesses_seen": list of concrete picture or story faults with time')
def go(j):
    v,a,b=j; p={**video_watch.youtube_part(v),"video_metadata":{"start_offset":f"{a}s","end_offset":f"{b}s"}}
    try: return j,video_watch.ask(p,video_watch.keys("quiz")[:1],models=("gemini-3-flash-preview","gemini-flash-lite-latest"),prompt=ASK,pause=5)
    except Exception as e: return j,{"error":f"{type(e).__name__} {str(e)[:150]}"}
with ThreadPoolExecutor(3) as e:
    for j,r in e.map(go,JOBS): print("CRAFT",*j,json.dumps(r,ensure_ascii=False),flush=True)
