"""Test only: Gemini's light model listens to the sound of a lab Short.  python studio/lab/hear.py FILE.mp3 [sanatan|khoj|quiz]"""
import base64, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import video_watch
part = {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(Path(sys.argv[1]).read_bytes()).decode()}}
print("HEARD", sys.argv[1], json.dumps(video_watch.ask(part, video_watch.keys(sys.argv[2] if len(sys.argv) > 2 else "sanatan")[:1], models=("gemini-flash-lite-latest", "gemini-3-flash-preview"), prompt=(
    'Listen to this whole Hindi audio of a Short. Answer only with one JSON object, not a list: "text": the whole speech from the first to the last second as ONE string, exactly as heard, every small word (write a missing word as missing, never complete a sentence by guess); '
    '"wrong_or_unclear": any word mispronounced, cut, too fast or hidden by music, with seconds; "voice": natural or robotic, feeling, pace; '
    '"music_and_effects"; "score": 1-10. Do not guess.')), ensure_ascii=False))
