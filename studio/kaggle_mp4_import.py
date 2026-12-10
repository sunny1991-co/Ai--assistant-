"""Import a specific saved Kaggle notebook version, never start GPU compute."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

def validate_ref(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/[1-9][0-9]*", value):
        raise ValueError("Specify owner/notebook/version (numeric version required)")
    return value

def run(args, timeout=120):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed (exit {result.returncode})")
    return result.stdout

def inspect_video(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-show_streams",
                           "-show_format", "-of", "json", str(path)]))
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if not video or int(video["width"]) <= 0 or int(video["height"]) <= 0:
        raise ValueError("No valid video stream")
    seconds = float(data["format"]["duration"])
    if not 0 < seconds <= 900:
        raise ValueError("Video duration outside supported range (0–900s)")
    run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], 600)
    return {"duration_seconds": round(seconds, 3), "width": video["width"],
            "height": video["height"], "codec": video["codec_name"],
            "audio": any(s["codec_type"] == "audio" for s in data["streams"]),
            "bytes": path.stat().st_size, "decode_ok": True}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    ref = validate_ref(args.version)
    if not (os.getenv("KAGGLE_API_TOKEN") or
            (os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))):
        raise SystemExit("Kaggle credentials missing; no requests made.")
    args.output.mkdir(parents=True, exist_ok=False)
    # Versioned retrieval prevents silently downloading an unspecified latest run.
    run(["kaggle", "kernels", "output", ref, "-p", str(args.output),
         "--file-pattern", r".*\.mp4$", "-q"], 600)
    videos = sorted(p for p in args.output.rglob("*.mp4")
                    if p.is_file() and not p.is_symlink()
                    and p.resolve().is_relative_to(args.output.resolve()))
    if not videos or len(videos) > 20:
        raise RuntimeError("Expected 1–20 MP4 files")
    result = {"source": ref, "new_gpu_job": False, "render_performance_measured": False,
              "visual_quality_reviewed": False, "videos": [
                  {"file": str(v.relative_to(args.output)), **inspect_video(v)} for v in videos]}
    (args.output / "verification.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
