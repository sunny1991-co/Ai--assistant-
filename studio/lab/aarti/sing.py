"""Test only: an original Ganesh aarti (our own words, kept exactly) sung by ACE-Step on Kaggle's free GPU, then heard.  python studio/lab/aarti/sing.py STUDIO_OF_MAIN OUT"""
import base64, json, os, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import gpu_clip, music_studio as ms, video_watch
here, out = Path(__file__).parent, Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
lyrics = (here / "bol.txt").read_text(encoding="utf-8").strip()
print("HEARD problems", ms.check_lyrics(lyrics), ms.duration_for(lyrics), flush=True)
caption = ("clear Hindi pronunciation, powerful warm male lead singer, call and response with a joyful congregation, " + ms.STYLES["aarti"])
rep = gpu_clip.run([("song", b"", caption)], f"sanatan-aarti-{os.environ['GITHUB_RUN_ID']}", out / "kaggle", time.monotonic() + ms.WAIT_MINUTES * 60,
                   source=ms.kernel_source(caption, lyrics, ms.duration_for(lyrics)), what="songs")
raw = next(iter(sorted((out / "kaggle").glob("song.*"))), None)
print("HEARD kaggle", rep.get("state"), str(rep.get("error", ""))[:300], flush=True)
if not raw:
    sys.exit(1)
print("HEARD sound", ms.finish(raw, out / "aarti.mp3"), flush=True)
part = {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode((out / "aarti.mp3").read_bytes()).decode()}}
ask = ("Listen to this whole sung Hindi aarti. Do not guess from what an aarti usually says; write what is really sung. Answer JSON only: {\"sung\": [\"each line in Devanagari as really heard, with start second\"], \"singer\": \"man/woman/choir, quality\", "
       "\"instruments\": \"\", \"unclear_or_wrong_words\": [\"line and second\"], \"noise_or_glitches\": \"\", \"ending\": \"natural or cut\", \"score_like_real_aarti\": 0-10, \"why\": \"\"}")
try:
    print("HEARD", json.dumps(video_watch.ask(part, video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), prompt=ask), ensure_ascii=False))
except Exception as exc:  # noqa: BLE001
    print("HEARD gemini", type(exc).__name__)
