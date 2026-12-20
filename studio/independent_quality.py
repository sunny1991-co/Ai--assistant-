"""Caption, thumbnail and delivery checks for the independent studios."""
import json
from pathlib import Path
import re
import subprocess

def ass_time(seconds):
    centis = max(0, round(seconds * 100))
    hours, rem = divmod(centis, 360000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02}:{secs:02}.{cs:02}"

def write_captions(path, text, duration, width, height, channel="sanatan"):
    # Small phrase groups, not word-level alignment. Leave room for Shorts UI.
    words = re.sub(r"[{}\\\r\n]", " ", text).split()
    big = height > width and channel != "makeover"
    # Owner (20 Dec, review of similar channels): their Shorts show big white and yellow words at the bottom
    # that change every 2–3 s with the voice; ours were one small line. Vertical bhakti Shorts: 2–3 words a card.
    limit_words, limit_chars = (3, 18) if big else (5, 32) if height > width else (9, 62)
    # Makeover: never start a new clause mid-caption, so a line never reads like "से और भी तंग लगने".
    clauses = [c.split() for c in re.split(r"(?<=[,।!?])\s+", " ".join(words))] if channel == "makeover" else [words]
    chunks = []
    for clause in clauses:
        chunk, start = [], len(chunks)
        for word in clause:
            if chunk and (len(chunk) >= limit_words or len(" ".join(chunk + [word])) > limit_chars):
                chunks.append(chunk)
                chunk = []
            chunk.append(word)
        if chunk:
            if channel == "makeover" and len(chunk) == 1 and len(chunks) > start and len(chunks[-1]) > 2:
                chunk = [chunks[-1].pop()] + chunk  # no one-word orphan at the end of a clause
            chunks.append(chunk)
    if not chunks:
        raise ValueError("Empty caption")
    size = round(width * (.11 if big else .055 if height > width else .037))
    margin = round(height * ((.13 if channel == "makeover" else .24) if height > width else .055))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans Devanagari,{size},&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,3,5,0,2,50,100,{margin},1
Style: Big,Noto Sans Devanagari,{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,2,60,60,{margin},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    elapsed = 0
    for i, c in enumerate(chunks):
        end = duration if i == len(chunks)-1 else elapsed + duration * len(c) / len(words)
        if big:   # white and yellow cards in turn, thick black outline, no box
            colour = "" if i % 2 == 0 else r"{\c&H0000D7FF&}"
            header += f"Dialogue: 0,{ass_time(elapsed)},{ass_time(end)},Big,,0,0,0,,{colour}{' '.join(c)}\n"
        else:
            header += f"Dialogue: 0,{ass_time(elapsed)},{ass_time(end)},Default,,0,0,0,,{' '.join(c)}\n"
        elapsed = end
    Path(path).write_text(header, encoding="utf-8")

def finish_audio(src, dst, channel):
    if channel == "katha":
        return finish_katha_audio(src, dst)
    if channel == "makeover":
        return finish_makeover_audio(src, dst)
    if channel == "rashifal":
        return finish_rashifal_audio(src, dst)
    return _finish_pad(src, dst, channel)

RASHIFAL_BED, RASHIFAL_OM = 0.06, 0.062   # owner: ॐ about 15 dB under the voice, music softly behind, voice clear

def finish_rashifal_audio(src, dst, hum=2.0, bed_level=None, om_level=None, chimes_at=()):
    """Rashifal: the voice is levelled first and stays in front. Behind it, very softly, the bansuri-veena +
    tanpura bed (dipping further while the narrator speaks) and a chanted ॐ with a temple bell in the hum-only
    opening and closing seconds. Background levels are fixed after levelling, so they never rise over the voice.
    Everything is synthesized here."""
    import tempfile
    import music_bed
    bed_level = RASHIFAL_BED if bed_level is None else bed_level
    om_level = RASHIFAL_OM if om_level is None else om_level
    duration = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(src)]))
    with tempfile.TemporaryDirectory() as tmp:
        # the hook speaks from the first frame, so the ॐ and bell close the Short only
        bed = music_bed.rashifal_bed(Path(tmp) / "bed.wav", duration + 1, om_at=(max(0, duration - hum),), chimes_at=chimes_at)
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(src),"-i",str(bed),
                        "-filter_complex","[0:a]aformat=channel_layouts=stereo,"   # owner: casual, like talking to a friend (no hall echo)
                        "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,asplit[v][sc];"
                        "[1:a]asplit[b0][o0];"
                        f"[b0]pan=stereo|c0=c0|c1=c0,volume={bed_level}[b];"
                        f"[o0]pan=stereo|c0=c1|c1=c1,volume={om_level}[om];"
                        "[b][sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=700[bd];"
                        "[v][bd][om]amix=inputs=3:duration=first:normalize=0,"
                        "loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000,alimiter=limit=0.82:level=disabled[a]",
                        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000",
                        "-shortest","-movflags","+faststart",str(dst)],check=True)   # ends with the last frame

def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of a finished file, measured by ffmpeg's EBU R128 meter."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-filter_complex", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    return parse_loudness(err)

def parse_loudness(text):
    import re
    summary = text[text.rfind("Summary:"):]
    lufs = re.search(r"I:\s*(-?[\d.]+) LUFS", summary)
    peak = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
    return (float(lufs.group(1)) if lufs else None, float(peak.group(1)) if peak else None)

def finish_makeover_audio(src, dst):
    """Makeover: original upbeat groove (soft beat + pluck) that dips under the voice and rises in the gaps and the reveal."""
    import tempfile
    import music_bed
    duration = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(src)]))
    with tempfile.TemporaryDirectory() as tmp:
        bed = music_bed.make_upbeat(Path(tmp) / "bed.wav", duration + 1)
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(src),"-i",str(bed),
                        "-filter_complex","[0:a]aformat=channel_layouts=stereo,asplit[v][sc];"
                        "[1:a]aformat=channel_layouts=stereo,volume=0.4[b];"
                        "[b][sc]sidechaincompress=threshold=0.03:ratio=5:attack=60:release=600[bd];"
                        "[v][bd]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
                        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000",
                        "-movflags","+faststart",str(dst)],check=True)

def finish_katha_audio(src, dst):
    """Katha: original bansuri + veena bed that dips while the narrator speaks (sidechain), over the ॐ hum.
    Levels are those of the sample the owner approved, so the music is clearly audible between sentences."""
    import tempfile
    import music_bed
    duration = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(src)]))
    layers = "+".join(f"0.012*sin(2*PI*{n}*t)*(0.5+0.5*sin(2*PI*{0.11+i*0.04}*t))" for i,n in enumerate((130.81, 196, 261.63)))
    with tempfile.TemporaryDirectory() as tmp:
        bed = music_bed.make(Path(tmp) / "bed.wav", duration + 1)
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(src),"-i",str(bed),
                        "-f","lavfi","-i",f"aevalsrc={layers}:s=48000",
                        "-filter_complex","[0:a]aformat=channel_layouts=stereo,asplit[v][sc];"
                        "[1:a]aformat=channel_layouts=stereo,volume=0.35[b];"
                        "[b][sc]sidechaincompress=threshold=0.03:ratio=4:attack=80:release=900[bd];"
                        "[2:a]aformat=channel_layouts=stereo[om];"
                        "[v][bd][om]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]",
                        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000",
                        "-movflags","+faststart",str(dst)],check=True)

def _finish_pad(src, dst, channel):
    # Original, low-volume instrumental pad. No third-party song or recording.
    notes = (196, 246.94, 293.66) if channel == "makeover" else (130.81, 196, 261.63)
    # Sanatan/Rashifal/Katha: the soft ॐ-like hum the owner chose (×1.35); makeover unchanged.
    level = 0.007 if channel == "makeover" else 0.00945
    layers = "+".join(f"{level}*sin(2*PI*{n}*t)*(0.5+0.5*sin(2*PI*{0.11+i*0.04}*t))" for i,n in enumerate(notes))
    music = f"aevalsrc={layers}:s=48000"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(src),
                    "-f","lavfi","-i",music,
                    "-filter_complex","[0:a]aformat=channel_layouts=stereo[voice];[1:a]aformat=channel_layouts=stereo[bed];[voice][bed]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=9[a]",
                    "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000",
                    "-movflags","+faststart",str(dst)],check=True)

def verify_video(path, width, height, expected_duration):
    raw = subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)])
    meta = json.loads(raw)
    video = next((s for s in meta["streams"] if s["codec_type"]=="video"),{})
    audio = next((s for s in meta["streams"] if s["codec_type"]=="audio"),{})
    duration = float(meta["format"]["duration"])
    if (video.get("width"),video.get("height")) != (width,height) or video.get("codec_name")!="h264" or audio.get("codec_name")!="aac":
        raise ValueError("Invalid video format or missing narration")
    if abs(duration-expected_duration)>max(2, expected_duration*.02):
        raise ValueError("Unexpected output duration")
    return {"width":width,"height":height,"duration_seconds":round(duration,2),"audio":audio["codec_name"],"video":video["codec_name"]}

def make_thumbnail(before, after, out, channel, text=""):
    from PIL import Image, ImageDraw, ImageFont, ImageOps, features
    if not features.check("raqm"):
        raise RuntimeError("Hindi shaping unavailable")
    font_path = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
    canvas = Image.new("RGB",(1280,720),"#101820")
    if channel=="makeover":
        for x,path in ((0,before),(640,after)):
            with Image.open(path) as im:
                canvas.paste(ImageOps.pad(im.convert("RGB"),(640,720),color="#101820"),(x,0))
        d=ImageDraw.Draw(canvas)
        d.rectangle((632,0,647,720),fill="#F5DC91")
        font=ImageFont.truetype(font_path,64)
        for x,label in ((24,"पहले"),(664,"बाद में")):
            d.rounded_rectangle((x,32,x+250,125),radius=16,fill="#101820")
            d.text((x+18,40),label,font=font,fill="white")
    else:
        from PIL import ImageFilter
        with Image.open(after) as im:
            im = im.convert("RGB")
            canvas = ImageOps.fit(im, (1280, 720)).filter(ImageFilter.GaussianBlur(30))   # no dark side bars
            front = ImageOps.contain(im, (1280, 720))
            canvas.paste(front, ((1280 - front.width) // 2, (720 - front.height) // 2))
        if text:
            thumb_text(canvas, text, font_path)
    canvas.save(out,quality=94)

def thumb_text(canvas, text, font_path):
    """19 Dec review: the hook in big words on the thumbnail (at most 3 lines, up to about 1/6 of the height each),
    bright yellow with a black edge over a dark band, readable at 320 px wide. The whole hook, never cut mid-phrase."""
    from PIL import Image, ImageDraw, ImageFont
    text = " ".join(text.split("|")[0].split())
    d = ImageDraw.Draw(canvas)
    size = 120
    while True:
        font = ImageFont.truetype(font_path, size, layout_engine=ImageFont.Layout.RAQM)
        rows, cur = [], ""
        for w in text.split():
            test = (cur + " " + w).strip()
            if d.textlength(test, font=font) <= 1180 or not cur:
                cur = test
            else:
                rows.append(cur); cur = w
        rows.append(cur)
        if len(rows) <= 3 or size <= 72:
            break
        size -= 8
    step = int(size * 1.25)
    top = 720 - 40 - step * len(rows)
    shade = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
    ImageDraw.Draw(shade).rectangle((0, top - 30, 1280, 720), fill=(0, 0, 0, 150))
    canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), shade).convert("RGB"))
    d = ImageDraw.Draw(canvas)
    for k, row in enumerate(rows):
        d.text((640, top + k * step + step // 2), row, font=font, fill="#FFD83C", anchor="mm", stroke_width=8, stroke_fill="black")
    return size

def verify_narration(path, max_silence=5):
    # Test unmixed voice, so background music cannot disguise silent narration.
    result = subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",str(path),"-map","0:a:0",
                             "-af","volumedetect,silencedetect=noise=-45dB:d=3",
                             "-f","null","-"],capture_output=True,text=True,check=True)
    peak = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?) dB",result.stderr)
    mean = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?) dB",result.stderr)
    if not peak or not mean or float(peak.group(1)) < -30 or float(mean.group(1)) < -42:
        raise ValueError("Narration missing or too quiet")
    for silence in re.findall(r"silence_duration:\s*(\d+(?:\.\d+)?)",result.stderr):
        if float(silence) > max_silence:
            raise ValueError("Unexpected silent narration interval")
