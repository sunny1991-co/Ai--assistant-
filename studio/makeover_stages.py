"""Room makeover from ONE room: the finished room is generated once, the worn "before" is made from that same
picture (image-to-image), and every step in between reveals the new room area by area. Windows, doors and the
camera therefore never move between scenes. Ends with a before→after wipe and a labelled split screen."""
import base64
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

STAGES = ("before", "walls", "floor", "furniture", "after")
REVEAL_SECONDS = 4.0          # 2.4 s wipe + 1.6 s split screen
WIPE = 2.4
BEFORE_LOOK = ("the same room before renovation, exactly the same walls, windows, doors, ceiling and camera position, "
               "badly worn and neglected: peeling damp-stained paint, cracked dull floor tiles, old broken furniture, "
               "faded torn curtains, clutter and boxes, dusty bare tube light, dim gloomy light")

def stage_mask(width, height, stage):
    """Soft-edged mask (L): 255 where the new room already shows. walls/ceiling first, then floor, then furniture."""
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", (width, height), 0)
    if stage == "before":
        return m
    if stage == "after":
        return Image.new("L", (width, height), 255)
    d = ImageDraw.Draw(m)
    d.rectangle((0, 0, width, int(height * .45)), fill=255)                       # walls and ceiling
    if stage in ("floor", "furniture"):
        d.rectangle((0, int(height * .72), width, height), fill=255)              # floor
    if stage == "furniture":
        d.rectangle((int(width * .08), int(height * .40), int(width * .92), height), fill=255)
    return m.filter(ImageFilter.GaussianBlur(max(width, height) / 25))

def compose(before, after, stage, dst):
    from PIL import Image
    with Image.open(before) as b, Image.open(after) as a:
        a = a.convert("RGB")
        b = b.convert("RGB").resize(a.size, Image.LANCZOS)
        Image.composite(a, b, stage_mask(a.width, a.height, stage)).save(dst, quality=93)
    return dst

def _img2img(source, prompt, dst):
    """Cloudflare Workers AI Stable Diffusion img2img: keeps the room's geometry, changes its condition."""
    acc, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    if not (acc and tok):
        raise RuntimeError("Cloudflare keys missing")
    from PIL import Image
    import io
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/runwayml/stable-diffusion-v1-5-img2img"
    last = None
    for size, extra in ((768, {"width": 768, "height": 768}), (512, {})):   # second try: the model's plain defaults
        with Image.open(source) as im:
            buf = io.BytesIO()
            im.convert("RGB").resize((size, size), Image.LANCZOS).save(buf, "PNG")
        body = {"prompt": prompt, "image": list(buf.getvalue()), "strength": 0.62, "num_steps": 20, "guidance": 7.5,
                "negative_prompt": "different room, new windows, moved door, people, text, watermark, cartoon", **extra}
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + tok})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data, kind = r.read(), r.headers.get("Content-Type", "")
            break
        except urllib.error.HTTPError as e:
            last = RuntimeError(f"img2img HTTP {e.code}: " + e.read()[:200].decode("utf-8", "replace"))
            print(last, flush=True)
    else:
        raise last
    if "json" in kind:                                    # some models wrap the picture in JSON
        data = base64.b64decode(json.loads(data)["result"]["image"])
    with Image.open(io.BytesIO(data)) as im:
        im.convert("RGB").save(dst, quality=93)
    return dst

def valid(p, fmt):
    lines = p.get(fmt) or []
    stages = [l.get("stage") for l in lines]
    return (isinstance(p.get("after_image"), str) and 20 <= len(p["after_image"]) <= 900 and len(lines) >= 4
            and all(s in STAGES for s in stages) and stages[0] == "before" and stages[-1] == "after"
            and all(STAGES.index(a) <= STAGES.index(b) for a, b in zip(stages, stages[1:])))

def build(work, p, fmt, lines, style, providers, log=print):
    """Returns scene lines whose images are the staged pictures of one room, or None to use the old path."""
    import media
    if not valid(p, fmt):
        log("Makeover stages missing in the plan; using one picture per scene.")
        return None
    img = Path(work) / "img"
    img.mkdir(parents=True, exist_ok=True)
    after_prompt = p["continuity"] + ". " + p["after_image"] + (". Wide-angle lens from the far corner, camera pulled far back, "
                   "the complete room floor to ceiling and wall to wall, bright warm finished interior")
    after = Path(media.image_file(str(work), after_prompt))
    if not after.exists():
        providers.make_images(work, [{"image": after_prompt}], style)
    # The source of the before picture is in its file name, so a cached fallback is never blended as one room.
    before, same_room = img / "mk-before-i2i.jpg", True
    if not before.exists():
        try:
            _img2img(after, "photorealistic photo, " + BEFORE_LOOK + ", " + p["continuity"], before)
            log("Before picture made from the same room (img2img).")
        except Exception as exc:   # model unavailable: stay honest, a separate picture of the old room
            log(f"img2img unavailable ({exc}); separate before picture.")
            prompt = p["continuity"] + ". " + BEFORE_LOOK + ". Wide-angle lens from the far corner, camera pulled far back"
            providers.make_images(work, [{"image": prompt}], style)
            before, same_room = Path(media.image_file(str(work), prompt)), False
    out = []
    for line in lines:
        stage = line["stage"]
        if not same_room and stage not in ("before", "after"):
            stage = "before"           # never blend two different rooms
        compose(before, after, stage, img / f"mk-{stage}.jpg")   # always rebuilt: cheap and never stale
        out.append(dict(line, image="@mk-" + stage))
    return out

def _label(draw, xy, text, font):
    x, y = xy
    box = draw.textbbox((x, y), text, font=font, anchor="mm")
    draw.rounded_rectangle((box[0] - 24, box[1] - 14, box[2] + 24, box[3] + 14), radius=18, fill=(0, 0, 0, 170))
    draw.text((x, y), text, font=font, fill="white", anchor="mm")

def reveal_clip(work, before, after, dst, width, height, fps, run, font):
    """Wipe from the old room to the new one, then both side by side with पहले | बाद में."""
    from PIL import Image, ImageDraw, ImageFont
    work = Path(work)
    frames = {}
    for name, src in (("b", before), ("a", after)):
        with Image.open(src) as im:
            im = im.convert("RGB")
            k = max(width / im.width, height / im.height)
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
            l, t = (im.width - width) // 2, (im.height - height) // 2
            frames[name] = im.crop((l, t, l + width, t + height))
            frames[name].save(work / f"reveal-{name}.png")
    split = Image.new("RGB", (width, height))
    half = width // 2
    split.paste(frames["b"].crop((width // 4, 0, width // 4 + half, height)), (0, 0))
    split.paste(frames["a"].crop((width // 4, 0, width // 4 + half, height)), (half, 0))
    over = Image.new("RGBA", split.size)
    d = ImageDraw.Draw(over)
    d.rectangle((half - 4, 0, half + 4, height), fill=(255, 255, 255, 255))
    f = ImageFont.truetype(font, max(40, width // 16))
    _label(d, (half // 2, int(height * .12)), "पहले", f)
    _label(d, (half + half // 2, int(height * .12)), "बाद में", f)
    Image.alpha_composite(split.convert("RGBA"), over).convert("RGB").save(work / "reveal-split.png")
    wipe = work / "reveal-wipe.mp4"
    run("-loop", "1", "-framerate", str(fps), "-i", work / "reveal-b.png", "-loop", "1", "-framerate", str(fps), "-i", work / "reveal-a.png",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-filter_complex", f"[0:v]format=yuv444p[b];[1:v]format=yuv444p[a];[b][a]blend="
        + ":".join(f"{c}_expr='if(lt(abs(X-W*min(T/{WIPE - .2:.2f},1)),5),{line},if(lt(X,W*min(T/{WIPE - .2:.2f},1)),B,A))'"
                   for c, line in (("c0", 255), ("c1", 128), ("c2", 128))) + ",format=yuv420p[v]",
        "-map", "[v]", "-map", "2:a", "-t", f"{WIPE:.2f}", "-r", str(fps),
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", wipe)
    hold = work / "reveal-hold.mp4"
    run("-loop", "1", "-framerate", str(fps), "-i", work / "reveal-split.png", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-vf", "format=yuv420p", "-t", f"{REVEAL_SECONDS - WIPE:.2f}", "-r", str(fps),
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", hold)
    return [wipe, hold]
