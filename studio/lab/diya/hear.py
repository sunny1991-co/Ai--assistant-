"""The diya Short, heard and watched by the light Gemini model (the better one's requests of the day are used up)."""
import base64, json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import full_review, video_watch

LIGHT = ("gemini-flash-lite-latest",)
key = video_watch.keys("sanatan")[:1]
video = Path(__file__).with_name("short.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-b:a", "128k", "/tmp/a.mp3"], check=True)
sound = {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(Path("/tmp/a.mp3").read_bytes()).decode()}}
# the sound alone first: it cannot read the words off the captions
print("SOUND", json.dumps(video_watch.ask(sound, key, models=LIGHT, prompt=(
    'Listen to this whole Hindi audio. Answer only with one JSON object: "lines": every spoken line exactly as heard with start seconds, '
    '"speaker": who seems to speak (child, woman, man; natural or robotic), "unclear_or_cut": any word that is cut, distorted, too fast or hidden by '
    'music or rain, with seconds, "music_and_effects": what else is heard, "balance": is the voice clearly above the music, "score": 1-10. '
    'Do not guess; write "पता नहीं" when you cannot tell.')), ensure_ascii=False, indent=1), flush=True)
f = video_watch.upload(video, key[0])
try:
    print("WHOLE", json.dumps(video_watch.ask({"file_data": {"mime_type": "video/mp4", "file_uri": f["uri"]}}, key, models=LIGHT,
                                              prompt=full_review.our_prompt()), ensure_ascii=False, indent=1))
finally:
    video_watch.forget(f, key[0])
