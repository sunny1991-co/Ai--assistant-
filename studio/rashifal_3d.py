"""Rashifal sign scenes with a turning 3D planet: each sign shows its ruling graha (its own texture, light and,
for शनि, rings) slowly rotating in a starfield, with the sign's symbol, name and main reading on screen.
Everything is drawn here with numpy + Pillow (no image model, no downloads) and piped to ffmpeg."""
import math
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 1080, 1920, 25
CENTER, RADIUS = (540, 610), 300
TILT = math.radians(18)          # axis tilt toward the viewer, so the turn reads as 3D

# Colours per graha (traditional sign lords, see panchang.LORD).
LOOK = {
    "सूर्य": dict(base=("#ff9d1c", "#ffd35a", "#c2410c"), kind="sun", glow="#ffb347"),
    "चंद्र": dict(base=("#9a9a9a", "#d8d8d4", "#5f5f5f"), kind="craters", glow="#dfe6ff"),
    "मंगल": dict(base=("#b9461c", "#e07a4a", "#5e2210"), kind="rock", glow="#ff7a4d"),
    "बुध": dict(base=("#8a8177", "#bdb3a2", "#4d4740"), kind="craters", glow="#c9c2b5"),
    "गुरु": dict(base=("#c98f5f", "#f0dcc0", "#8a4b2a"), kind="bands", glow="#f3c98f"),
    "शुक्र": dict(base=("#d9b65f", "#f6e7b8", "#a8823a"), kind="clouds", glow="#ffe8a3"),
    "शनि": dict(base=("#d6b26e", "#f2e2b0", "#a07a3c"), kind="bands", glow="#f0d79a", ring=True),
}

def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32)

def _noise(h, w, rng, octaves=5):
    """Smooth noise that wraps around in longitude (so the turning seam never shows)."""
    lat = np.linspace(-1, 1, h)[:, None]
    lon = np.linspace(0, 2 * np.pi, w, endpoint=False)[None, :]
    out = np.zeros((h, w), np.float32)
    for o in range(octaves):
        for _ in range(4):
            k = int(rng.integers(1, 3 + 3 * o))
            f = rng.uniform(.8, 2.5) * (o + 1)
            out += (np.sin(k * lon + rng.uniform(0, 6.3)) * np.cos(f * lat * np.pi + rng.uniform(0, 6.3))) / (o + 1)
    out -= out.min()
    return out / max(out.max(), 1e-6)

def texture(graha, seed=0, h=256, w=512):
    """Equirectangular texture (h×w×3, 0–255) for one graha."""
    look = LOOK[graha]
    rng = np.random.default_rng(seed)
    a, b, c = (_rgb(x) for x in look["base"])
    n = _noise(h, w, rng)
    lat = np.linspace(-1, 1, h)[:, None] * np.ones((1, w))
    kind = look["kind"]
    if kind == "bands":
        wob = (n - .5) * .35
        t = (np.sin((lat + wob) * (11 if graha == "गुरु" else 8) * np.pi) + 1) / 2
        col = a * (1 - t)[..., None] + b * t[..., None]
        col = col * (1 - .35 * (np.abs(lat) > .8)[..., None]) + c * .35 * (np.abs(lat) > .8)[..., None]
        if graha == "गुरु":   # the great red spot
            yy, xx = np.mgrid[0:h, 0:w]
            spot = np.exp(-(((xx - w * .3) / (w * .05)) ** 2 + ((yy - h * .62) / (h * .045)) ** 2))
            col = col * (1 - spot[..., None]) + np.array([190, 90, 60], np.float32) * spot[..., None]
    elif kind == "clouds":
        t = _noise(h, w, rng, 6)
        swirl = (np.sin(lat * 6 + t * 5) + 1) / 2
        col = a * (1 - swirl)[..., None] + b * swirl[..., None]
    elif kind == "sun":
        t = _noise(h, w, rng, 6) ** 1.5
        col = a * (1 - t)[..., None] + b * t[..., None]
    else:   # rock / craters
        col = a * (1 - n)[..., None] + b * n[..., None]
        dark = _noise(h, w, rng, 3) > .62
        col = np.where(dark[..., None], col * .6 + c * .4, col)
        if kind == "craters" or kind == "rock":
            yy, xx = np.mgrid[0:h, 0:w]
            for _ in range(28 if kind == "craters" else 10):
                cx, cy, r = rng.uniform(0, w), rng.uniform(h * .1, h * .9), rng.uniform(4, 16)
                dx = np.minimum(np.abs(xx - cx), w - np.abs(xx - cx))
                d = np.sqrt((dx / 2) ** 2 + (yy - cy) ** 2) / r      # longitude is stretched ×2 in the map
                col = col * (1 - .35 * (d < 1)[..., None]) + c * .35 * (d < 1)[..., None]
                col = col + 25 * ((d > 1) & (d < 1.25))[..., None]
    return np.clip(col, 0, 255).astype(np.float32)

class Planet:
    """Precomputed sphere geometry; frame(t) returns an RGBA image of the turning planet."""
    def __init__(self, graha, radius=RADIUS, seed=0):
        self.look = LOOK[graha]
        self.tex = texture(graha, seed)
        self.r = radius
        size = 2 * radius + 2
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        x, y = (xx - size / 2) / radius, (yy - size / 2) / radius
        rr = x ** 2 + y ** 2
        self.alpha = np.clip((1 - np.sqrt(rr)) * radius, 0, 1)
        z = np.sqrt(np.clip(1 - rr, 0, 1))
        # tilt the axis toward the viewer
        y2 = y * math.cos(TILT) - z * math.sin(TILT)
        z2 = y * math.sin(TILT) + z * math.cos(TILT)
        self.lat = np.arcsin(np.clip(-y2, -1, 1))
        self.lon = np.arctan2(x, z2)
        light = np.array([-.55, -.45, .7])
        light /= np.linalg.norm(light)
        lam = np.clip(x * light[0] + y * light[1] + z * light[2], 0, 1)
        if self.look["kind"] == "sun":
            self.shade = (.85 + .25 * z)[..., None]          # glowing: limb darkening only
        else:
            self.shade = (.12 + 1.0 * lam ** .9)[..., None]
        self.rim = (np.clip(1 - z, 0, 1) ** 3)[..., None] * _rgb(self.look["glow"]) * .55
        h, w, _ = self.tex.shape
        self.ty = ((.5 - self.lat / np.pi) * (h - 1)).astype(np.int32)
        self.size = size

    def frame(self, t, turns_per_second=0.035):
        h, w, _ = self.tex.shape
        u = (self.lon / (2 * np.pi) + .5 + t * turns_per_second) % 1.0
        tx = (u * w).astype(np.int32) % w
        col = self.tex[self.ty, tx] * self.shade + self.rim
        rgba = np.concatenate([np.clip(col, 0, 255), self.alpha[..., None] * 255], -1)
        return Image.fromarray(rgba.astype(np.uint8), "RGBA")

def _ring_layers(planet, size):
    """शनि's rings, split into the half behind the planet and the half in front."""
    k, rx, ry, cx, cy = 2, planet.r * 1.95, planet.r * .55, size[0] / 2, size[1] / 2
    ring = Image.new("RGBA", (size[0] * k, size[1] * k))
    d = ImageDraw.Draw(ring)
    for i, (scale, col, width) in enumerate(((1.0, (236, 214, 160, 210), 26), (.86, (200, 170, 110, 190), 20), (.74, (240, 225, 185, 160), 12))):
        d.ellipse((k * (cx - rx * scale), k * (cy - ry * scale), k * (cx + rx * scale), k * (cy + ry * scale)), outline=col, width=width * k)
    ring = ring.resize(size, Image.LANCZOS).rotate(-12, resample=Image.BICUBIC)
    back, front = ring.copy(), ring.copy()
    mask_top = Image.new("L", size, 0)
    ImageDraw.Draw(mask_top).rectangle((0, 0, size[0], size[1] / 2), fill=255)
    back.putalpha(Image.composite(back.getchannel("A"), Image.new("L", size, 0), mask_top))
    front.putalpha(Image.composite(Image.new("L", size, 0), front.getchannel("A"), mask_top))
    return back, front

def radius(graha):
    return 240 if LOOK[graha].get("ring") else RADIUS      # शनि is smaller so its rings fit the frame

def rings(planet):
    return _ring_layers(planet, (int(planet.r * 4.4), int(planet.r * 2.2))) if planet.look.get("ring") else None

def background(c1, c2, graha, seed=0):
    """Deep-space backdrop in the sign's colours with a soft glow where the planet sits."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = CENTER
    r = np.sqrt(((xx - cx) / 900) ** 2 + ((yy - cy) / 1300) ** 2).clip(0, 1)[..., None]
    neb = _noise(96, 192, rng, 4)
    neb = np.array(Image.fromarray((neb * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)[..., None] / 255
    space = _rgb("#04061a")
    tint = _rgb(c2) * .7 + _rgb(c1) * .3
    im = space * (1 - .55 * neb * (1 - r)) + tint * .55 * neb * (1 - r) ** 1.2
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).convert("RGBA")
    stars = Image.new("RGBA", (W, H))
    g = ImageDraw.Draw(stars)
    for _ in range(320):
        x, y, s = rng.uniform(0, W), rng.uniform(0, H), rng.choice((1, 1, 1.4, 2, 2.6))
        g.ellipse((x - s, y - s, x + s, y + s), fill=(255, 246, 228, int(rng.uniform(80, 230))))
    im.alpha_composite(stars.filter(ImageFilter.GaussianBlur(.6)))
    glow = Image.new("RGBA", (W, H))
    gr = RADIUS * (1.9 if LOOK[graha]["kind"] == "sun" else 1.45)
    ImageDraw.Draw(glow).ellipse((cx - gr, cy - gr, cx + gr, cy + gr), fill=tuple(int(v) for v in _rgb(LOOK[graha]["glow"])) + (120,))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
    return im

def compose(bg, planet, overlay, t, rings=None):
    im = bg.copy()
    p = planet.frame(t)
    if rings:
        back, front = rings
        ox, oy = CENTER[0] - back.width // 2, CENTER[1] - back.height // 2
        im.alpha_composite(back, (ox, oy))
    im.alpha_composite(p, (CENTER[0] - planet.size // 2, CENTER[1] - planet.size // 2))
    if rings:
        im.alpha_composite(front, (ox, oy))
    im.alpha_composite(overlay)
    return im.convert("RGB")

def render(bg, graha, overlay, audio, duration, dst, seed=0):
    """Writes one scene clip (same encoding as independent.make_scene, so the Short concatenates losslessly)."""
    planet = Planet(graha, radius=radius(graha), seed=seed)
    ring_layers = rings(planet)
    frames = max(1, round(duration * FPS))
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{frames / FPS:.3f}",
           "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-threads", "2", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", str(dst)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            proc.stdin.write(compose(bg, planet, overlay, i / FPS, ring_layers).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"ffmpeg failed while rendering {dst}")
    return dst

# ---------- 120 s Short: 30 fps segments with camera move, parallax, particles, smoke and light transitions ----------
FPS30 = 30
SAFE_X = (60, 940)      # keep text away from the Shorts like/comment column on the right
FLASH = 0.3             # seconds of soft gold light at each cut (no black frames)

def _smoke(seed):
    rng = np.random.default_rng(seed + 7)
    n = _noise(160, 90, rng, 4)
    img = Image.fromarray((n * 255).astype(np.uint8)).resize((W, H + 400), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30))
    a = (np.asarray(img, np.float32) / 255) ** 2.2 * 70
    rgba = np.zeros((H + 400, W, 4), np.uint8)
    rgba[..., :3] = (255, 236, 200)
    rgba[..., 3] = a.astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")

class Particles:
    def __init__(self, seed, n=70):
        rng = np.random.default_rng(seed + 11)
        self.x, self.y = rng.uniform(0, W, n), rng.uniform(0, H, n)
        self.v, self.s = rng.uniform(20, 70, n), rng.uniform(1.5, 4.5, n)
        self.ph = rng.uniform(0, 6.3, n)

    def draw(self, im, t):
        d = ImageDraw.Draw(im, "RGBA")
        y = (self.y - self.v * t) % H
        x = self.x + 14 * np.sin(t * .8 + self.ph)
        a = (140 + 110 * np.sin(t * 3 + self.ph)).astype(int)
        for xi, yi, si, ai in zip(x, y, self.s, a):
            d.ellipse((xi - si, yi - si, xi + si, yi + si), fill=(255, 214, 120, int(ai)))

def _stars(seed):
    rng = np.random.default_rng(seed + 3)
    im = Image.new("RGBA", (W + 200, H + 200))
    g = ImageDraw.Draw(im)
    for _ in range(260):
        x, y, s = rng.uniform(0, W + 200), rng.uniform(0, H + 200), rng.choice((1, 1.3, 1.8, 2.4))
        g.ellipse((x - s, y - s, x + s, y + s), fill=(255, 246, 228, int(rng.uniform(90, 235))))
    return im.filter(ImageFilter.GaussianBlur(.5))

def _art_layer(path, c1, c2):
    """The sign artwork (square), feathered into deep space so it has no hard edge."""
    from PIL import ImageOps
    art = Image.open(path).convert("RGB")
    size = 1180
    art = ImageOps.fit(art, (size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((40, 40, size - 40, size - 40), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(90))
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / 800) ** 2 + ((yy - 700) / 1100) ** 2).clip(0, 1)[..., None]
    glow = Image.fromarray((_rgb(c2) * .5 * (1 - r) ** 2 + _rgb("#04061a") * (1 - (1 - r) ** 2)).astype(np.uint8))
    glow.paste(art, ((W - size) // 2, 90), mask)
    return glow

MOVES = ((1.00, 1.07, 0, 0), (1.07, 1.00, 0, 0), (1.03, 1.06, -30, 30), (1.03, 1.06, 30, -30))

def _camera(layer, t, seconds, move):
    z0, z1, dx0, dx1 = move
    k = t / max(seconds, 1e-6)
    k = k * k * (3 - 2 * k)                        # ease in-out
    z, dx = z0 + (z1 - z0) * k, dx0 + (dx1 - dx0) * k
    w, h = int(W / z), int(H / z)
    x0 = int((W - w) / 2 + dx)
    y0 = int((H - h) / 2)
    return layer.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.BILINEAR)

def _flash(im, t, seconds):
    a = max(0.0, 1 - t / FLASH, 1 - (seconds - t) / FLASH)
    if a > 0:
        im = Image.blend(im, Image.new("RGB", im.size, (255, 224, 160)), .55 * a)
    return im

def _encode(frames, seconds, audio, dst, make):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS30), "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a", "-af", "apad",
           "-frames:v", str(frames), "-t", f"{frames / FPS30:.3f}",
           "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-threads", "2", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", str(dst)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            proc.stdin.write(make(i / FPS30).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"ffmpeg failed while rendering {dst}")
    return dst

def sign_segment(art, c1, c2, graha, overlay, audio, seconds, dst, index=0):
    """One sign: artwork with a camera move, stars drifting the other way (parallax), smoke, rising gold particles,
    the ruling graha turning in 3D in the upper right, and the overlay text. Exactly seconds × 30 frames."""
    layer = _art_layer(art, c1, c2) if art else background(c1, c2, graha, index).convert("RGB")
    stars, smoke, parts = _stars(index), _smoke(index), Particles(index)
    planet = Planet(graha, radius=95 if LOOK[graha].get("ring") else 115, seed=index)
    ring = rings(planet)
    pc = (820, 420)
    hr = int(planet.r * 2)
    halo = Image.new("RGBA", (2 * hr, 2 * hr))
    ImageDraw.Draw(halo).ellipse((hr * .2, hr * .2, hr * 1.8, hr * 1.8), fill=tuple(int(v) for v in _rgb(LOOK[graha]["glow"])) + (90,))
    halo = halo.filter(ImageFilter.GaussianBlur(hr * .25))
    move = MOVES[index % len(MOVES)]
    frames = round(seconds * FPS30)

    def make(t):
        im = _camera(layer, t, seconds, move).convert("RGBA")
        sx = int(100 - 100 * (move[3] - move[2]) / 60 * t / seconds) if move[2] != move[3] else 100
        im.alpha_composite(stars.crop((sx, int(100 + 25 * t / seconds), sx + W, int(100 + 25 * t / seconds) + H)))
        im.alpha_composite(smoke.crop((0, int(400 - 30 * t), W, int(400 - 30 * t) + H)))
        im.alpha_composite(halo, (pc[0] - halo.width // 2, pc[1] - halo.height // 2))
        if ring:
            back, front = ring
            im.alpha_composite(back, (pc[0] - back.width // 2, pc[1] - back.height // 2))
        im.alpha_composite(planet.frame(t, .05), (pc[0] - planet.size // 2, pc[1] - planet.size // 2))
        if ring:
            im.alpha_composite(front, (pc[0] - front.width // 2, pc[1] - front.height // 2))
        parts.draw(im, t)
        im.alpha_composite(overlay)
        return _flash(im.convert("RGB"), t, seconds)
    return _encode(frames, seconds, audio, dst, make)

def still_segment(image, audio, seconds, dst, index=0):
    """Hook and close: the owner's cover (with its text) on a slow zoom, gold particles and soft light cuts."""
    layer = Image.open(image).convert("RGB")
    parts = Particles(100 + index, 45)
    frames = round(seconds * FPS30)
    move = (1.00, 1.05, 0, 0) if index == 0 else (1.05, 1.00, 0, 0)

    def make(t):
        im = _camera(layer, t, seconds, move).convert("RGBA")
        parts.draw(im, t)
        return _flash(im.convert("RGB"), t, seconds)
    return _encode(frames, seconds, audio, dst, make)
