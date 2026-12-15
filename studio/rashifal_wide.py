"""Owner (15 Dec): "koi bhi short video 50 second se jyada na ho" + chose "Lambi + 50 sec Short".

The full 12-sign Rashifal (about 3 minutes) is no longer a Short: it becomes a 16:9 long video. The same vertical
scenes play in the middle (nothing re-rendered, the same voice), over a blurred, darkened enlargement of themselves.
The left panel holds today's panchang; the right panel lists the 12 signs and lights up the one being read.
The "3 lucky signs" Short (at most 50 s) stays vertical."""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import rashifal

W, H = 1920, 1080
MIDDLE = 608                     # the 1080x1920 video at full height
SIDE = (W - MIDDLE) // 2         # 656 px on each side
GOLD, WHITE, DIM = (255, 214, 120, 255), (255, 255, 255, 255), (255, 255, 255, 170)


def _text(d, cx, y, text, size, fill, stroke=3):
    font = rashifal._font(size)
    while size > 22 and d.textlength(text, font=font) > SIDE - 90:
        size -= 2
        font = rashifal._font(size)
    d.text((cx, y), text, font=font, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=(0, 0, 0, 200))


def panel(info, current=None):
    """The two side panels (RGBA, transparent in the middle). current: a sign, "birthday" or None."""
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle((36, 110, SIDE - 36, H - 110), 34, fill=(12, 6, 32, 165), outline=(255, 214, 120, 110), width=2)
    cx = SIDE // 2
    _text(d, cx, 200, "आज का राशिफल", 68, GOLD, 4)
    _text(d, cx, 300, info["label"], 46, WHITE)
    _text(d, cx, 370, info["vaar"], 42, WHITE)
    _text(d, cx, 490, f"{info['paksha']} {info['tithi']}", 38, DIM)
    _text(d, cx, 560, f"{info['nakshatra']} नक्षत्र", 38, DIM)
    _text(d, cx, 630, f"चंद्रमा {info['moon_sign']} राशि में", 38, DIM)
    _text(d, cx, 860, "अपनी राशि आने तक रुकिए", 36, GOLD)
    _text(d, cx, 915, "आख़िर तक देखिए", 32, DIM, 2)

    x0 = W - SIDE
    d.rounded_rectangle((x0 + 36, 110, W - 36, H - 110), 34, fill=(12, 6, 32, 165), outline=(255, 214, 120, 110), width=2)
    _text(d, x0 + SIDE // 2, 175, "सभी 12 राशियाँ", 46, GOLD)
    col = (SIDE - 72 - 30) // 2
    for i, sign in enumerate(rashifal.SIGNS):
        x = x0 + 36 + 10 + (i // 6) * (col + 10)
        y = 240 + (i % 6) * 100
        on = sign == current
        d.rounded_rectangle((x, y, x + col, y + 82), 22, fill=(255, 205, 95, 240) if on else (255, 255, 255, 28),
                            outline=(255, 235, 170, 255) if on else None, width=3)
        _text(d, x + col // 2, y + 41, sign, 40 if on else 36, (40, 15, 5, 255) if on else WHITE, 0 if on else 2)
    on = current == "birthday"
    d.rounded_rectangle((x0 + 46, 860, W - 46, 940), 22, fill=(255, 205, 95, 240) if on else (255, 255, 255, 28))
    _text(d, x0 + SIDE // 2, 900, "जन्मदिन विशेष", 38, (40, 15, 5, 255) if on else WHITE, 0 if on else 2)
    return im


def _who(line):
    return line.get("sign") if line["kind"] == "sign" else "birthday" if line["kind"] == "birthday" else None


def widen(vertical, dst, lines, info, work):
    """vertical: the finished 1080x1920 Rashifal (voice, music); lines: its scenes with their "slot" seconds.
    Writes the 1920x1080 long video with the same sound."""
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    spans = []                                      # [(who, seconds)], neighbours with the same highlight joined
    for line in lines:
        who = _who(line)
        if spans and spans[-1][0] == who:
            spans[-1] = (who, spans[-1][1] + line["slot"])
        else:
            spans.append((who, line["slot"]))
    made, rows = {}, []
    for who, seconds in spans:
        if who not in made:
            made[who] = work / f"wide-panel-{len(made):02d}.png"
            panel(info, who).save(made[who])
        rows.append(f"file '{made[who].resolve()}'\nduration {seconds:.3f}\n")
    rows.append(f"file '{made[spans[-1][0]].resolve()}'\n")      # the concat demuxer needs the last one again
    (work / "wide-panels.txt").write_text("".join(rows), encoding="utf-8")
    # The panels stay one frame each: overlay holds a panel until the next one. ("fps=30" here made ffmpeg queue
    # a minute of full-size RGBA frames, ~14 GB, and killed the GitHub runner on 15 Dec.)
    graph = (f"[0:v]split[a][b];[a]scale={W}:-2,crop={W}:{H},boxblur=28:2,eq=brightness=-0.18:saturation=0.85[bg];"
             f"[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0[m];[1:v]format=rgba[p];"
             f"[m][p]overlay=0:0:shortest=0:eof_action=repeat,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(vertical), "-f", "concat", "-safe", "0",
                    "-i", str(work / "wide-panels.txt"), "-filter_complex", graph, "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30", "-c:a", "copy",
                    "-shortest", "-movflags", "+faststart", str(dst)], check=True)
    return dst


def thumbnail(vertical_jpg, dst, info):
    """16:9 thumbnail from the day's vertical one: blurred background, the vertical card in the middle, big text."""
    src = Image.open(vertical_jpg).convert("RGB")
    bg = src.resize((W, round(src.height * W / src.width))).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(30))
    bg = Image.eval(bg, lambda v: int(v * 0.6))
    fg = src.resize((round(src.width * H / src.height), H))
    bg.paste(fg, ((W - fg.width) // 2, 0))
    im = bg.convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    _text(d, SIDE // 2, 420, "आज का", 96, GOLD, 6)
    _text(d, SIDE // 2, 560, "राशिफल", 120, GOLD, 7)
    _text(d, W - SIDE // 2, 420, info["label"], 64, WHITE, 5)
    _text(d, W - SIDE // 2, 530, "सभी 12 राशियाँ", 64, WHITE, 5)
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(dst, quality=92)
    return dst
