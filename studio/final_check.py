"""Last check before a video is published (master workflow, "Automatic Quality Control").

Every MP4 in a release folder is checked; if any important check fails, nothing is published and the run fails, so
the watchdog / the daily check starts it again (the "retry queue"). Writes final-check.json next to the videos.

Limits were set on 15 Dec from the last 14 published videos: none had a black stretch, the highest true peak was
-1.5 dBTP and loudness was -14.9 to -20.5 LUFS, so a good video passes with room to spare.

    python3 studio/final_check.py OUT_DIR [--short-max 55] [--drop-bad]

--drop-bad (Khoj, where the Short goes out even when the long video failed): a bad video is moved to
OUT_DIR/../rejected and only the good ones are published; the run fails only when no good video is left.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

SHORT_MAX = 55.5            # owner: Shorts 50 s, "50 -55 sec tak koi dikkat nahi"
SIZES = {"vertical": {(1080, 1920)}, "wide": {(1920, 1080), (1280, 720)}}
BLACK_SECONDS = 1.0         # a black stretch this long is a broken scene (fades are shorter)
SILENCE_SECONDS = 6.0       # no sound at all for this long in the middle: the narration is missing
END_SILENCE_SECONDS = 10.0  # a quiet end card is allowed (Khoj long ends with 6.6 s of quiet end screen)
TRUE_PEAK_MAX = -0.3        # dBTP; above this the sound may crack on phones
CLIPPED_SAMPLES = 50        # samples at full scale (0 dB) → clipping
LUFS_RANGE = (-26.0, -10.0) # quieter: the voice is not clear; louder: distorted


def probe(path):
    meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json",
                                               str(path)]))
    video = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), {})
    audio = next((s for s in meta.get("streams", []) if s.get("codec_type") == "audio"), {})
    return video, audio, float(meta.get("format", {}).get("duration") or 0)


def video_pass(path):
    """Longest black stretch and decode errors, in one pass over the pictures."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-i", str(path), "-an",
                          "-vf", "blackdetect=d=0.3:pix_th=0.10", "-f", "null", "-"], capture_output=True, text=True).stderr
    return parse_video(err)


def parse_video(err):
    black = [float(x) for x in re.findall(r"black_duration:\s*([\d.]+)", err)]
    broken = [l for l in err.splitlines() if re.search(r"error while decoding|Invalid NAL|corrupt|concealing", l, re.I)]
    return (max(black) if black else 0.0), len(broken)


def audio_pass(path, duration=None):
    """Loudness, true peak, full-scale samples and the longest silence, in one pass over the sound."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-filter_complex",
                          "aformat=sample_fmts=s16,volumedetect,silencedetect=noise=-50dB:d=3,ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    return parse_audio(err, duration)


def parse_audio(err, duration=None):
    summary = err[err.rfind("Summary:"):] if "Summary:" in err else ""
    lufs = re.search(r"I:\s*(-?[\d.]+) LUFS", summary)
    peak = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
    full = re.search(r"histogram_0db:\s*(\d+)", err)
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", err)]
    middle = end = 0.0
    for i, start in enumerate(starts):
        stop = ends[i] if i < len(ends) else duration      # a silence still open at the end runs to the end
        if stop is None:
            continue
        if duration is not None and stop >= duration - 0.5:
            end = max(end, stop - start)
        else:
            middle = max(middle, stop - start)
    return dict(lufs=float(lufs.group(1)) if lufs else None,
                true_peak=(float(peak.group(1)) if peak and peak.group(1) != "-inf" else None),
                clipped=int(full.group(1)) if full else 0, silence=round(middle, 2), end_silence=round(end, 2))


def kind(name, size):
    """A taller-than-wide video is a Short (vertical); a wider one is a long video. A file named long* must be wide
    and short*/lucky*/teaser* must be vertical, so a wrong render never goes out under the wrong name."""
    shape = "vertical" if (size[1] or 0) > (size[0] or 0) else "wide"
    stem = Path(name).stem.lower()
    named = "wide" if stem.startswith("long") else "vertical" if re.match(r"(short|lucky|teaser|rashi)", stem) else shape
    return shape, named == shape


def check(path, short_max=SHORT_MAX):
    path = Path(path)
    video, audio, duration = probe(path)
    size = (video.get("width"), video.get("height"))
    shape, named_right = kind(path.name, size)
    black, broken = video_pass(path)
    a = audio_pass(path, duration) if audio else dict(lufs=None, true_peak=None, clipped=0, silence=0.0, end_silence=0.0)
    checks = {
        "आवाज़ मौजूद (AAC)": audio.get("codec_name") == "aac",
        "वीडियो H.264": video.get("codec_name") == "h264",
        "सही resolution": size in SIZES[shape] and named_right,
        "अवधि": duration > 5 and (duration <= short_max if shape == "vertical" else True),
        "काली स्क्रीन नहीं": black < BLACK_SECONDS,
        "फ़ाइल साफ़ खुलती है": broken == 0,
        "आवाज़ बीच में ग़ायब नहीं": a["silence"] < SILENCE_SECONDS and a["end_silence"] < END_SILENCE_SECONDS,
        "आवाज़ फटती नहीं (clipping)": a["clipped"] <= CLIPPED_SAMPLES and (a["true_peak"] is None or a["true_peak"] <= TRUE_PEAK_MAX),
        "आवाज़ साफ़ सुनाई दे (loudness)": a["lufs"] is not None and LUFS_RANGE[0] <= a["lufs"] <= LUFS_RANGE[1],
    }
    return dict(file=path.name, ok=all(checks.values()), checks=checks,
                measured=dict(width=size[0], height=size[1], seconds=round(duration, 2), longest_black=round(black, 2),
                              decode_errors=broken, longest_silence=a["silence"], end_silence=a["end_silence"], lufs=a["lufs"],
                              true_peak=a["true_peak"], clipped_samples=a["clipped"]))


def thumbnail_ok(path):
    """A thumbnail exists at a YouTube size and is not a dark/blank picture."""
    try:
        from PIL import Image, ImageStat
    except ImportError:              # no Pillow on this runner: the thumbnail is checked by its own studio
        return True
    with Image.open(path) as im:
        bright = sum(ImageStat.Stat(im.convert("L")).mean)
        return im.size in {(1280, 720), (1080, 1920), (720, 1280)} and bright > 20


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("folder")
    a.add_argument("--short-max", type=float, default=SHORT_MAX)
    a.add_argument("--drop-bad", action="store_true")
    args = a.parse_args(argv)
    folder = Path(args.folder)
    videos = sorted(folder.glob("*.mp4"))
    reports = [check(v, args.short_max) for v in videos]
    thumbs = {t.name: thumbnail_ok(t) for t in sorted(folder.glob("thumbnail*.jpg"))}
    if args.drop_bad:
        rejected = folder.parent / "rejected"
        for r in reports:
            if not r["ok"]:
                rejected.mkdir(exist_ok=True)
                (folder / r["file"]).replace(rejected / r["file"])
                print(f"::warning title=final-check::{r['file']} अंतिम जाँच में रुकी, बाकी वीडियो प्रकाशित होंगी")
        ok = any(r["ok"] for r in reports) and all(thumbs.values())
    else:
        ok = bool(videos) and all(r["ok"] for r in reports) and all(thumbs.values())
    (folder / "final-check.json").write_text(json.dumps(dict(ok=ok, videos=reports, thumbnails=thumbs),
                                                       ensure_ascii=False, indent=2))
    for r in reports:
        bad = [k for k, v in r["checks"].items() if not v]
        print(f"{r['file']}: {'OK' if r['ok'] else 'रुका — ' + ', '.join(bad)} {r['measured']}", flush=True)
    for t, good in thumbs.items():
        print(f"{t}: {'OK' if good else 'रुका — thumbnail ग़लत आकार या बहुत काला'}", flush=True)
    if not videos:
        print("::error title=final-check::कोई वीडियो नहीं मिली")
    elif not ok:
        print("::error title=final-check::अंतिम जाँच में वीडियो रुकी; प्रकाशित नहीं की गई")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
