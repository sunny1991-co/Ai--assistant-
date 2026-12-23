"""Watch the winning videos of channels like ours before making our own (owner, 23 Dec: "sabse pahle unki video ko observe
karna ki voice kaisi, background kaisa, kis prakar likh rahe hain … uske baad apni videos banao").

Gemini watches each public YouTube video itself, with its sound; nothing is downloaded. Each channel uses its own Gemini
key. What was seen is kept in studio/channel/winners/<channel>.json; video_gate.py holds every new video against it.

    python studio/winners.py sanatan|khoj|quiz OUT_DIR
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import video_watch  # noqa: E402

FOLDER = HERE / "channel" / "winners"
FRESH_DAYS = 14           # watched again after two weeks: what wins changes
GAP = 20                  # seconds between videos (free tier: tokens per minute)
MODELS = ("gemini-flash-lite-latest", "gemini-flash-latest")   # the light one first: the better one's few daily requests
                                                               # are kept for judging our own videos
# (video id, what it is, views a day when chosen). All from the 22-23 Dec scans: channels under 60,000 subscribers.
WATCH = {
    "sanatan": (("g6wsToWj0Xg", "बाल हनुमान status", 167472), ("VJVF43ORe3Y", "राशिफल, 23 s", 60000),
                ("EgbLqkOhaY8", "राशि और इष्ट देव", 111620), ("_N0W_ET7ifU", "महाभारत कथा", 852860)),
    "khoj": (("IvFyHI31nGE", "इतिहास का रहस्य", 397111), ("uqrgOHA0HyE", "विज्ञान: क्यों", 1292485),
             ("DNFNb5XJ44w", "What if", 799976), ("E0Fd_FjNkgQ", "What if, 31 s", 776881)),
    "quiz": (("8bxLMxU1hHI", "GK सवाल", 155307), ("3rkF3WhKlds", "Maths trick", 131854),
             ("Rt_pjm8sU5E", "Top 20 GK", 145052), ("bxPQ0U8jASw", "IAS सवाल, 6 s", 367706)),
}
FIELDS = {
    "first_second": "what is seen and heard in the very first second",
    "hook": "the exact first spoken or written words, and why a viewer stops scrolling",
    "voice": "none / man / woman / child; human or AI-sounding; pace; emotion; how loud against the music",
    "music_and_effects": "music style, when it changes, sound effects and on what moment",
    "background": "what is behind the main thing; real footage, AI pictures, 3D animation or plain colour; bright or dark",
    "motion": "does every picture really move, or are they still pictures with zoom",
    "seconds_per_shot": "average seconds between picture changes (a number)",
    "text_writing": "how words are written: how many words at once, size against the screen, colour, outline or box, where "
                    "on the screen, does it change word by word with the voice",
    "story": "the beats with their times",
    "ending": "the last words or picture, does it loop",
    "seconds": "length in seconds (a number)",
    "copy_this": "3 concrete things a creator should learn from it",
    "beat_this": "2-3 weak things we could do better",
}
PROMPT = ("Watch this whole video from the first to the last second, with its sound. A creator wants to make a better, "
          "original video of the same kind. Answer only with one JSON object with exactly these keys:\n"
          + "\n".join(f'"{k}": {v}' for k, v in FIELDS.items())
          + "\nWrite in simple Hindi (Devanagari); numbers as numbers. Do not guess: what cannot be seen or heard is \"पता नहीं\".")


def watch(channel, keys, ask=None, gap=GAP):
    ask = ask or video_watch.ask
    seen = {}
    for n, (vid, what, views) in enumerate(WATCH[channel]):
        if n and gap:
            time.sleep(gap)
        try:
            seen[vid] = dict(ask(video_watch.youtube_part(vid), keys, models=MODELS, prompt=PROMPT), what=what, views_a_day=views)
        except Exception as exc:  # noqa: BLE001
            seen[vid] = {"error": f"{type(exc).__name__}: {str(exc)[:120]}", "what": what, "views_a_day": views}
        print(f"{channel} {vid}: {'not watched: ' + seen[vid]['error'] if 'error' in seen[vid] else 'watched'}", flush=True)
    return {"watched": time.strftime("%Y-%m-%d", time.gmtime()), "videos": seen}


def standard(channel):
    """What was really seen in this channel's winners, as lines for the judge; "" when nothing was watched."""
    try:
        videos = json.loads((FOLDER / f"{channel}.json").read_text(encoding="utf-8"))["videos"].values()
    except (OSError, ValueError, KeyError):
        return ""
    keep = ("first_second", "voice", "music_and_effects", "background", "motion", "seconds_per_shot", "text_writing", "seconds")
    return "\n".join(f"- {v['what']} ({v['views_a_day']} views a day): " + "; ".join(f"{k}: {v[k]}" for k in keep if v.get(k))
                     for v in videos if "error" not in v)


if __name__ == "__main__":
    name, folder = sys.argv[1], Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    own = video_watch.keys(name if name != "quiz" else None)
    (folder / f"winners-{name}.json").write_text(json.dumps(watch(name, own), ensure_ascii=False, indent=1), encoding="utf-8")
# 23 Dec: notes are read from the log
