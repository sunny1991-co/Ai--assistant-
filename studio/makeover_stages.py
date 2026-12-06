"""Room makeover from ONE room: the finished room is generated once, the worn "before" is made from that same
picture with a Cloudflare picture-editing model when the account allows one, and every step in between reveals the new room area by area. Windows, doors and the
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
BEFORE_LOOK = ("Photo of a neglected old Indian living room, badly worn and dirty: damp stains and peeling paint, cracked dirty "
               "floor tiles, broken sagging old sofa, torn faded curtains, cardboard boxes and clutter on the floor, cobwebs, "
               "dusty bare tube light, dim gloomy light. No modern furniture, no decor, no plants")
EDIT_PROMPT = ("Turn this exact room into its old neglected state before renovation. Keep exactly the same walls, windows, doors, "
               "ceiling shape and camera position. " + BEFORE_LOOK)
FINISH = ("sofa", "rug", "carpet", "curtain", "plant", "decor", "led", "cove", "lamp", "furniture", "table", "shelf", "tv",
          "paint", "colour", "color", "wallpaper", "modern", "luxury", "cozy", "cosy", "warm", "beige", "cream", "wood", "marble")
GEOMETRY = ("window", "door", "ceiling", "camera", "corner", "wall", "arch", "lens", "view", "rectangular", "square", "room")
ROOM_VIEW = "Wide-angle lens from the far corner, camera pulled far back, the complete room floor to ceiling and wall to wall"

def geometry(continuity):
    """Only the fixed parts of the room (windows, doors, ceiling, camera) from the continuity anchor, no finishes."""
    import re
    keep = [c.strip() for c in re.split(r"[.;,]", continuity or "")
            if any(w in c.lower() for w in GEOMETRY) and not any(w in c.lower() for w in FINISH)]
    return ", ".join(x for x in keep if x)

def _cf(model, *, json_body=None, form=None, timeout=180):
    acc, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    if not (acc and tok):
        raise RuntimeError("Cloudflare keys missing")
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/{model}"
    if form is not None:
        boundary = "----naya-roop-" + os.urandom(8).hex()
        parts = []
        for name, value in form.items():
            if isinstance(value, bytes):
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{name}.png"\r\n'
                             "Content-Type: image/png\r\n\r\n".encode() + value + b"\r\n")
            else:
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        body, kind = b"".join(parts) + f"--{boundary}--\r\n".encode(), "multipart/form-data; boundary=" + boundary
    else:
        body, kind = json.dumps(json_body).encode(), "application/json"
    req = urllib.request.Request(url, body, {"Content-Type": kind, "Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data, kind = r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{model} HTTP {e.code}: " + e.read()[:200].decode("utf-8", "replace")) from None
    if "json" in kind:                                    # most models wrap the picture in JSON
        data = base64.b64decode(json.loads(data)["result"]["image"])
    return data

def _save(data, dst):
    from PIL import Image
    import io
    with Image.open(io.BytesIO(data)) as im:
        im.convert("RGB").save(dst, quality=93)
    return dst

def flux(prompt, seed, dst):
    """FLUX.1 schnell (Cloudflare's version takes no seed, so `seed` only keys the cache; the shared room description keeps them alike)."""
    return _save(_cf("black-forest-labs/flux-1-schnell", json_body={"prompt": prompt[:2000], "steps": 8}), dst)

def _png(source, size):
    from PIL import Image
    import io
    with Image.open(source) as im:
        buf = io.BytesIO()
        im.convert("RGB").resize((size, size), Image.LANCZOS).save(buf, "PNG")
    return buf.getvalue()

def edit(source, prompt, dst, log=print):
    """Edit a picture of the room with Cloudflare's picture-editing models in turn; returns the model used."""
    tries = [("black-forest-labs/flux-2-dev", dict(form={"prompt": prompt, "input_image_0": _png(source, 1024), "steps": "20"})),
             ("black-forest-labs/flux-2-klein-4b", dict(form={"prompt": prompt, "input_image_0": _png(source, 1024)})),
             ("runwayml/stable-diffusion-v1-5-img2img", dict(json_body={"prompt": "photorealistic photo, " + prompt,
              "image": list(_png(source, 512)), "strength": 0.62, "num_steps": 20, "guidance": 7.5,
              "negative_prompt": "different room, new windows, moved door, people, text, watermark, cartoon"}))]
    errors = []
    for model, kw in tries:
        try:
            _save(_cf(model, **kw), dst)
            return model
        except Exception as exc:
            errors.append(str(exc)); log(f"Picture editing not available: {exc}")
    raise RuntimeError("; ".join(errors))

def edit_from_after(source, dst, log=print):
    """The same room, made old."""
    model = edit(source, EDIT_PROMPT, dst, log)
    log(f"Before picture made from the same room with {model}.")
    return model

KEEP = ("Keep exactly the same room: same walls, windows, doors, ceiling shape, camera position, lens and everything "
        "not mentioned. Photorealistic. Only change this: ")

def valid_chain(p, fmt):
    lines = p.get(fmt) or []
    changes = [l.get("change") for l in lines]
    return (isinstance(p.get("before_image"), str) and 20 <= len(p["before_image"]) <= 900 and 5 <= len(lines) <= 8
            and changes[0] in ("", None) and all(isinstance(c, str) and 8 <= len(c) <= 300 for c in changes[1:]))

def build_chain(work, p, fmt, lines, style, log=print):
    """One real picture per step: the old room, then each step edits the previous picture with one change only,
    so the same room gets one new thing at a time. Returns scene lines, or None to use another path."""
    import hashlib
    import shutil
    if not valid_chain(p, fmt):
        return None
    img = Path(work) / "img"
    img.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(p["before_image"].encode()).hexdigest()[:8]
    first = img / f"mk-step-00-{key}.jpg"
    try:
        if not first.exists():
            flux(BEFORE_LOOK + ". " + p["before_image"] + ". " + geometry(p.get("continuity", "")) + ". " + ROOM_VIEW, 0, first)
        steps = [first]
        for k, line in enumerate(lines[1:], 1):
            key = hashlib.sha1((key + line["change"]).encode()).hexdigest()[:8]   # depends on every earlier step
            dst = img / f"mk-step-{k:02d}-{key}.jpg"
            if not dst.exists():
                model = edit(steps[-1], KEEP + line["change"], dst, log)
                log(f"Step {k}/{len(lines) - 1} made with {model}: {line['change'][:80]}")
            steps.append(dst)
    except Exception as exc:
        log(f"Step-by-step pictures stopped ({exc}); using another method.")
        return None
    shutil.copyfile(steps[0], img / "mk-before.jpg")
    shutil.copyfile(steps[-1], img / "mk-after.jpg")
    names = ["@mk-before"] + [f"@{s.stem}" for s in steps[1:-1]] + ["@mk-after"]
    return [dict(line, image=name) for line, name in zip(lines, names)]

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

def valid(p, fmt):
    lines = p.get(fmt) or []
    stages = [l.get("stage") for l in lines]
    return (isinstance(p.get("after_image"), str) and 20 <= len(p["after_image"]) <= 900 and len(lines) >= 4
            and all(s in STAGES for s in stages) and stages[0] == "before" and stages[-1] == "after"
            and all(STAGES.index(a) <= STAGES.index(b) for a, b in zip(stages, stages[1:])))

def build(work, p, fmt, lines, style, providers, log=print):
    """Returns scene lines whose images are the staged pictures of one room, or None to use the old path."""
    if not valid(p, fmt):
        log("Makeover stages missing in the plan; using one picture per scene.")
        return None
    img = Path(work) / "img"
    img.mkdir(parents=True, exist_ok=True)
    import zlib
    seed = zlib.crc32((p.get("title", "") + p["after_image"]).encode()) % 1_000_000
    room_shape = geometry(p["continuity"])
    after = img / "mk-after-source.jpg"
    if not after.exists():
        flux(style + p["after_image"] + ". " + room_shape + ". " + ROOM_VIEW + ", bright warm finished interior", seed, after)
    # The source of the before picture is in its file name, so a cached fallback is never blended as one room.
    edited, seeded = img / "mk-before-edit.jpg", img / "mk-before-seed.jpg"
    before, same_room = edited, True
    if not edited.exists():
        try:
            edit_from_after(after, edited, log)
        except Exception:   # no editing model allowed: same seed and room description, but honestly not the same room
            log("No picture-editing model allowed on this Cloudflare account; separate before picture with the same seed.")
            if not seeded.exists():
                flux(BEFORE_LOOK + ". " + room_shape + ". " + ROOM_VIEW, seed, seeded)
            before, same_room = seeded, False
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
