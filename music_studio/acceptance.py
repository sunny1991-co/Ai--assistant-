"""Run only against an authorized live ACE-Step server. Requires ffmpeg/ffprobe."""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from pathlib import Path
from ace_client import AceClient, build_auto_request, build_request, PRESETS

def inspect_audio(path, target):
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]))
    streams = [s for s in info["streams"] if s["codec_type"] == "audio"]
    duration = float(info["format"]["duration"])
    if not streams or streams[0]["codec_name"] != "mp3" or not math.isfinite(duration) or abs(duration-target)>max(5, target*.2):
        raise RuntimeError("Unexpected audio format or duration")
    decoded = subprocess.run(["ffmpeg", "-v", "info", "-xerror", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, check=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", decoded.stderr)
    if not m or float(m.group(1)) < -45:
        raise RuntimeError("Audio is silent or too quiet")
    return {"duration_seconds": duration, "codec": streams[0]["codec_name"], "sample_rate": streams[0]["sample_rate"], "mean_dbfs": float(m.group(1)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "decode_passed": True}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--topic", default="हनुमान जी पर अटूट विश्वास")
    p.add_argument("--lyrics", type=Path, help="Use reviewed lyrics instead of automatic sample mode")
    p.add_argument("--genre", choices=PRESETS, default="bhakti")
    p.add_argument("--duration", type=int, default=60)
    p.add_argument("--out", default="music_acceptance")
    args = p.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    report = {"technical_passed": False, "human_review": "pending", "publish_ready": False, "topic": args.topic, "genre": args.genre}
    try:
        client = AceClient(os.environ["ACE_STEP_URL"], os.environ.get("ACE_STEP_API_KEY"))
        if client.request("/health").get("status") != "ok":
            raise RuntimeError("ACE server not healthy")
        params = (build_request(args.genre, args.lyrics.read_text(encoding='utf8'), args.duration)
                  if args.lyrics else build_auto_request(args.genre, args.topic, args.duration))
        (out/"request.json").write_text(json.dumps(params, ensure_ascii=False, indent=2), encoding="utf8")
        song = out/"song.mp3"
        client.compose(params, str(song), timeout=1800)
        metadata = client.last_song or {}
        (out/"song_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf8")
        lyrics = metadata.get("lyrics") or params.get("lyrics")
        if isinstance(lyrics, str) and lyrics.strip():
            (out/"generated_lyrics.txt").write_text(lyrics, encoding="utf8")
            report["lyrics_available_for_review"] = True
        else:
            report["lyrics_available_for_review"] = False
        report.update(inspect_audio(song, args.duration))
        report["technical_passed"] = True
    finally:
        (out/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print("Real audio passed technical checks. Native pronunciation, lyric originality, melody and vocal balance still need listening review.")

if __name__ == "__main__":
    main()
