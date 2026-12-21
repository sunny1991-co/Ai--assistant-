"""Sheets for the review before a video goes public (owner, 21 Dec: "koi bhi video public karne se phele khud puri
ache se check karoge"). For every video of a folder: a contact sheet of the whole video (a Short every 2 s, a long
video every 8 s), its first 3 seconds large (the hook), the Short's YouTube overlay zones marked, and the sound
measures of final_check.py. The reviewer looks at every sheet; studio/channel/REVIEW.md says what to look for.

    python studio/review_sheet.py <folder with .mp4> <out folder>
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import final_check  # noqa: E402

# Shorts: the YouTube app covers the top (title bar, about 7 %), the bottom (channel, caption, about 22 %) and the
# right (buttons, about 13 %); text there is hidden on a phone.
SHORT_ZONES = ((0, 0, 1, .07), (0, .78, 1, 1), (.87, .35, 1, .78))


def frames(video, out_png, every, width, cols):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-vf",
                    f"fps=1/{every},scale={width}:-1,tile={cols}x50:padding=4:color=white", "-frames:v", "1", out_png],
                   check=True)


def hook(video, out_png, short):
    w = 360 if short else 640
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-t", "3.2", "-i", video, "-vf",
                    f"fps=1,scale={w}:-1,tile=4x1:padding=4:color=white", "-frames:v", "1", out_png], check=True)


def zones(png, short):
    """Red outlines where the YouTube app covers a Short (each tile of the hook sheet)."""
    if not short:
        return
    from PIL import Image, ImageDraw
    im = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(im)
    tw = (im.width - 4 * 3) // 4
    for k in range(4):
        x0 = k * (tw + 4)
        for a, b, c, e in SHORT_ZONES:
            d.rectangle((x0 + a * tw, b * im.height, x0 + c * tw - 1, e * im.height - 1), outline=(255, 0, 0), width=3)
    im.save(png)


def sheet(video, out):
    name = os.path.splitext(os.path.basename(video))[0]
    v = final_check.probe(video)[0]
    short = name.startswith("short") or (v.get("height") or 0) > (v.get("width") or 0)
    whole = os.path.join(out, f"{name}-whole.png")
    first = os.path.join(out, f"{name}-hook.png")
    frames(video, whole, 2 if short else 8, 180 if short else 320, 10 if short else 6)
    hook(video, first, short)
    zones(first, short)
    result = final_check.check(video, short_max=179.5)
    return {"video": os.path.basename(video), "short": short, "whole": whole, "hook": first,
            "passed": result.get("ok"), "checks": result.get("checks"), "measured": result.get("measured")}


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    src, out = argv[0], argv[1]
    os.makedirs(out, exist_ok=True)
    rows = [sheet(os.path.join(src, f), out) for f in sorted(os.listdir(src)) if f.endswith(".mp4")]
    with open(os.path.join(out, "review.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        bad = [k for k, ok in (r["checks"] or {}).items() if not ok]
        print(f"{r['video']}: {'✔' if r['passed'] else '✖ ' + ', '.join(bad)}  {r['measured']}\n  {r['whole']}\n  {r['hook']}")
    return rows


if __name__ == "__main__":
    main()
