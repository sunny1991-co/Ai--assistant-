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

def _art_parts(path, c1, c2):
    """The deep-space glow and the feathered artwork as separate layers, so the turning chakra goes between them."""
    from PIL import ImageOps
    art = ImageOps.fit(Image.open(path).convert("RGB"), (1180, 1180), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (1180, 1180), 0)
    ImageDraw.Draw(mask).ellipse((40, 40, 1140, 1140), fill=255)
    art.putalpha(mask.filter(ImageFilter.GaussianBlur(90)))
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / 800) ** 2 + ((yy - 700) / 1100) ** 2).clip(0, 1)[..., None]
    lk = look()                                            # the day's light round each sign (changes daily)
    deep = _rgb(c1) * .4 + _rgb(lk["centre"]) * .2 + _rgb("#04061a") * .4   # each sign's own deep colour, not one navy
    light = _rgb(c2) * .65 + _rgb(lk["glow"]) * .35
    glow = Image.fromarray((light * .6 * (1 - r) ** 2 + deep * (1 - (1 - r) ** 2)).clip(0, 255).astype(np.uint8))
    return glow.convert("RGBA"), art, ((W - 1180) // 2, 90)

# Each sign's own turning chakra behind its artwork (owner: "background different, ghumta hua sa lage"):
# its colour, the number of light rays and petals, and the turning direction all differ from sign to sign.
CHAKRA = 1700
CHAKRA_AT = (540, 900)       # owner: the turning chakra reaches low, the text sits over it
CHAKRA_SPEED = 6.0          # degrees per second

def chakra(index, color):
    """A glowing mandala (rays, a petal ring, a circle of twelve dots) in the sign's colour, RGBA, CHAKRA px square.
    Once a day is set (set_day), its rays, petals and turning direction change by date too, and the day's glow
    colour is mixed into the sign's own (owner: "background har din alag")."""
    n = DAY["n"]
    n_rays, n_petals = 12 + 4 * ((index + n) % 4), 8 + 2 * ((index + 3 * n) % 5)
    if n:
        color = "#%02x%02x%02x" % tuple(int(a * .7 + b * .3) for a, b in zip(_rgb(color), _rgb(look()["glow"])))
    yy, xx = np.mgrid[0:CHAKRA, 0:CHAKRA].astype(np.float32)
    x, y = (xx - CHAKRA / 2) / (CHAKRA / 2), (yy - CHAKRA / 2) / (CHAKRA / 2)
    r, th = np.sqrt(x * x + y * y), np.arctan2(y, x)
    fade = np.clip(1.15 - r, 0, 1)
    rays = ((.5 + .5 * np.cos(n_rays * th)) ** 8) * np.exp(-r * 1.4) * (r > .1) * fade
    petal_r = .40 + .07 * np.cos(n_petals * th)
    lines = np.exp(-((r - petal_r) / .008) ** 2) + .8 * np.exp(-((r - .52) / .005) ** 2) + .6 * np.exp(-((r - .30) / .005) ** 2)
    dots = np.zeros_like(r)
    for k in range(12):
        a = 2 * np.pi * k / 12
        dots += np.exp(-(((x - .58 * np.cos(a)) ** 2 + (y - .58 * np.sin(a)) ** 2) / .00012))
    light = np.clip(_rgb(color) * .6 + 255 * .4, 0, 255)
    gold = _rgb("#ffd27a")
    a_rays, a_lines = np.clip(rays * 200, 0, 190), np.clip((lines + dots) * 230 * fade, 0, 235)
    alpha = np.clip(a_rays + a_lines, 0, 255)
    w = (a_lines / np.maximum(alpha, 1))[..., None]
    rgb = light * (1 - w) + gold * w
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")

def chakra_frame(img, t, index):
    small = img.resize((CHAKRA // 2, CHAKRA // 2), Image.BILINEAR) if img.width == CHAKRA else img
    turned = small.rotate((1 if (index + DAY["n"]) % 2 == 0 else -1) * CHAKRA_SPEED * t, resample=Image.BILINEAR)
    return turned.resize((CHAKRA, CHAKRA), Image.BILINEAR)

# Twelve different camera moves, one per sign (module 19): (zoom from, to, pan x from, to, pan y from, to, roll° from, to).
# They are 2.5D moves on the artwork with parallax layers, not a full 3D camera.
MOVES = {
    "dolly-in":     (1.00, 1.10, 0, 0, 0, 0, 0, 0),
    "dolly-out":    (1.10, 1.00, 0, 0, 0, 0, 0, 0),
    "crane-up":     (1.08, 1.08, 0, 0, 55, -55, 0, 0),
    "track-right":  (1.08, 1.08, -35, 35, 0, 0, 0, 0),
    "hero-low":     (1.02, 1.10, 0, 0, 70, 10, 0, 0),
    "orbit-sway":   (1.10, 1.10, -8, 8, 0, 0, -1.8, 1.8),
    "macro-wide":   (1.24, 1.02, 0, 0, -60, 0, 0, 0),
    "crane-down":   (1.08, 1.08, 0, 0, -55, 55, 0, 0),
    "track-left":   (1.08, 1.08, 35, -35, 0, 0, 0, 0),
    "dolly-roll":   (1.06, 1.12, 0, 0, 0, 0, 0, 1.4),
    "crane-track":  (1.09, 1.09, -28, 28, 40, -40, 0, 0),
    "orbit-dolly":  (1.07, 1.12, 6, -6, 0, 0, 1.4, -1.4),
}
MOVE_ORDER = tuple(MOVES)

def _ease(k):
    return k * k * (3 - 2 * k)

PUNCH, PUNCH_IN, PUNCH_OUT = 0.05, 0.3, 1.2


def _punch(t, starts):
    """19 Dec review: the winners change the picture every 2.5-3 s, ours once per sign. A short 5 % push-in on each
    text reveal gives the picture a visible beat every 3-4 s, with no new art. 1.0 away from the reveals."""
    bump = 0.0
    for s in starts:
        if s <= 0 or t < s:
            continue
        u = t - s
        if u < PUNCH_IN:
            bump = max(bump, _ease(u / PUNCH_IN))
        elif u < PUNCH_IN + PUNCH_OUT:
            bump = max(bump, 1 - _ease((u - PUNCH_IN) / PUNCH_OUT))
    return 1 + PUNCH * bump


# 20 Dec review (Gemini watched both): theirs change the picture every 2-3 s, our full Rashifal every ~10 s. Each
# sign's art is cut into framings every ~2.5 s (whole, then closer on its left, right, top), with no new art.
CUT_EVERY = 2.5
BEATS = ((1.0, 0, 0), (1.14, -90, -60), (1.1, 90, 40), (1.18, 0, -110))   # zoom × , dx, dy (clamped by _camera)


def _beat(t, seconds, every=CUT_EVERY):
    """(zoom factor, dx, dy) of the shot on screen t s into a segment of `seconds`: evenly spaced cuts of ~every s."""
    n = max(1, round(seconds / every))
    return BEATS[min(n - 1, max(0, int(t / (seconds / n)))) % len(BEATS)]


def _camera(layer, t, seconds, move, punch=1.0, beat=(1.0, 0, 0)):
    """Zoom, pan and a slight roll in one affine step; pans are clamped so no empty edge is ever shown."""
    if isinstance(move, str):
        move = MOVES[move]
    move = tuple(move) + (0,) * (8 - len(move))
    z0, z1, dx0, dx1, dy0, dy1, r0, r1 = move
    k = _ease(min(max(t / max(seconds, 1e-6), 0), 1))
    z, dx, dy, rot = ((z0 + (z1 - z0) * k) * punch * beat[0], dx0 + (dx1 - dx0) * k + beat[1],
                      dy0 + (dy1 - dy0) * k + beat[2], math.radians(r0 + (r1 - r0) * k))
    c, sn = math.cos(rot), math.sin(rot)
    lw, lh = layer.size
    mx = max(0.0, (lw - (W * c + H * abs(sn)) / z) / 2)
    my = max(0.0, (lh - (H * c + W * abs(sn)) / z) / 2)
    dx, dy = max(-mx, min(mx, dx)), max(-my, min(my, dy))
    cx, cy = lw / 2 + dx, lh / 2 + dy
    a, b, d, e = c / z, -sn / z, sn / z, c / z
    return layer.transform((W, H), Image.AFFINE, (a, b, cx - a * W / 2 - b * H / 2, d, e, cy - d * W / 2 - e * H / 2),
                           Image.BILINEAR)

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

class Reveal:
    """Text that appears when the voice reaches it: a 0.35 s fade with a small rise, then one gold shimmer sweep."""
    FADE, SHINE = 0.35, 0.9

    def __init__(self, layer, start):
        self.start = start
        box = layer.getbbox() or (0, 0, 1, 1)
        self.box = box
        self.rgba = np.asarray(layer.crop(box), np.float32)
        self.static = layer.crop(box)
        h, w = self.rgba.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        self.diag = xx + yy * .5
        self.span = w + h * .5

    def draw(self, im, t):
        k = (t - self.start) / self.FADE
        if k <= 0:
            return
        x0, y0 = self.box[:2]
        if k >= 1 and t - self.start >= self.SHINE:
            im.alpha_composite(self.static, (x0, y0))
            return
        arr = self.rgba.copy()
        if k < 1:
            arr[..., 3] *= _ease(k)
        s = (t - self.start) / self.SHINE
        if s < 1:
            band = np.exp(-((self.diag - (-120 + s * (self.span + 240))) / 55) ** 2)[..., None]
            arr[..., :3] = arr[..., :3] * (1 - .65 * band) + np.array((255, 236, 170)) * .65 * band
        im.alpha_composite(Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA"), (x0, y0 + int(24 * (1 - _ease(min(k, 1))))))

def _reveals(overlay):
    if isinstance(overlay, Image.Image):
        return [Reveal(overlay, 0.0)]
    return [Reveal(layer, start) for layer, start in overlay]

def _bokeh(seed, n=9):
    """Near, out-of-focus light (depth of field): a few big soft gold discs drifting slowly."""
    rng = np.random.default_rng(seed + 19)
    sprite = Image.new("RGBA", (160, 160))
    ImageDraw.Draw(sprite).ellipse((30, 30, 130, 130), fill=(255, 210, 140, 60))
    sprite = sprite.filter(ImageFilter.GaussianBlur(14))
    pts = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(8, 22), rng.uniform(0, 6.3)) for _ in range(n)]

    def draw(im, t):
        for x, y, v, ph in pts:
            im.alpha_composite(sprite, (int(x + 30 * math.sin(t * .15 + ph)) - 80, int((y - v * t) % (H + 160)) - 160))
    return draw

def _sky(t):
    """Stars, smoke and particles on one clock for the whole video, so the sky keeps flowing across scene cuts."""
    return int(100 + 90 * math.sin(t / 23)), int(100 + 90 * math.cos(t / 31)), int(200 + 180 * math.sin(t / 17))

_SKY = {}
def _sky_layers():
    if not _SKY:
        k = DAY["n"] % 97                     # the stars, smoke and gold dust lie differently each day
        _SKY.update(stars=_stars(k).filter(ImageFilter.GaussianBlur(.7)), smoke=_smoke(k), parts=Particles(k), bokeh=_bokeh(k))
    return _SKY

# Owner: "background aur thumbnail har baar alag bane" — the day's look: the wheel's sky colours, the glow and the
# wheel's starting turn change with the date (yesterday always had another), the sky's stars and smoke too.
# Look 0 is the original violet and saffron.
LOOKS = (dict(centre="#5a2296", edge="#0a0624", glow="#ff8a2a", rays=(255, 196, 110)),
         dict(centre="#0f5a78", edge="#04101f", glow="#ffb347", rays=(255, 214, 140)),
         dict(centre="#7a1f3d", edge="#14040c", glow="#ffcf5a", rays=(255, 200, 120)),
         dict(centre="#1f6b4a", edge="#03140d", glow="#ffd27a", rays=(240, 220, 150)),
         dict(centre="#8a3b0a", edge="#1a0702", glow="#ffe08a", rays=(255, 226, 160)),
         dict(centre="#2b3a8c", edge="#05071c", glow="#ff9f5a", rays=(255, 190, 130)))
DAY = {"n": 0}

def set_day(day):
    """Use this date's look (a date, 'YYYY-MM-DD' or a day number) for everything drawn after it."""
    from datetime import date
    n = date.fromisoformat(day).toordinal() if isinstance(day, str) else day.toordinal() if hasattr(day, "toordinal") else int(day)
    if n != DAY["n"]:
        DAY["n"] = n
        _SKY.clear()
        _WHEEL.clear()
        _DESIGN.clear()
    return look()

def look():
    n = DAY["n"]
    return LOOKS[(n + n // len(LOOKS)) % len(LOOKS)]     # colours and designs do not always pair the same way

# The graha (owner: "animated grah, ghumte hue lage"): one full turn in about 8 s, a gentle float, and a small
# moon circling it, passing behind and in front.
PLANET_R = (150, 118)      # plain / ringed (शनि's rings need room)
PLANET_AT = (790, 440)
SPIN, MOON_SPIN, ORBIT = .12, .2, .09   # turns per second

def planet_center(t):
    return PLANET_AT[0], int(round(PLANET_AT[1] + 8 * math.sin(2 * math.pi * t / 4.0)))

def moon_position(planet, pc, t, index=0):
    """Where the little moon is: an ellipse around the graha, tilted; behind it in the far half of the orbit."""
    a = 2 * math.pi * (ORBIT * t + index / 12)
    x = pc[0] + 1.55 * planet.r * math.cos(a)
    y = pc[1] + .38 * planet.r * math.sin(a) - .18 * planet.r * math.cos(a)
    return int(round(x)), int(round(y)), math.sin(a) > 0

class ClipArt:
    """A real-motion GPU clip of the sign's picture, playing where the still picture sat (same feathered circle):
    motion-interpolated to 30 fps and slowed a little, then held on its last frame while the camera keeps moving."""
    SIZE, SLOW = 720, 1.25

    def __init__(self, path):
        n = self.SIZE
        raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path), "-vf",
                              f"setpts={self.SLOW}*PTS,minterpolate=fps={FPS30}:mi_mode=mci,"
                              f"crop='min(iw,ih)':'min(iw,ih)',scale={n}:{n}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        self.frames = np.frombuffer(raw, np.uint8).reshape(-1, n, n, 3)
        if not len(self.frames):
            raise ValueError("empty clip")
        mask = Image.new("L", (1180, 1180), 0)
        ImageDraw.Draw(mask).ellipse((40, 40, 1140, 1140), fill=255)
        self.mask = mask.filter(ImageFilter.GaussianBlur(90))

    def art(self, t):
        k = min(len(self.frames) - 1, int(round(t * FPS30)))
        im = Image.fromarray(self.frames[k]).resize((1180, 1180), Image.BILINEAR).convert("RGBA")
        im.putalpha(self.mask)
        return im

class DepthArt:
    """The sign's still picture seen through a real-looking camera (depth_camera): near parts slide against far
    ones while the shot moves. Used when no GPU clip came; same feathered circle as the still. None if the depth
    model is not available (then the still picture moves with the plain camera, as before)."""

    @classmethod
    def make(cls, path, seconds, index):
        try:
            import depth_camera
            if not depth_camera.available():
                return None
            return cls(path, seconds, depth_camera.shot_for(index, DAY["n"]))
        except Exception as exc:  # noqa: BLE001 — never stops the video
            print(f"Depth camera not used ({type(exc).__name__})", flush=True)
            return None

    def __init__(self, path, seconds, shot):
        import depth_camera
        from PIL import ImageOps
        img = ImageOps.fit(Image.open(path).convert("RGB"), (1180, 1180), Image.LANCZOS)
        self.shot = depth_camera.Shot(img, (1180, 1180), shot, depth_camera.depth(img))
        self.seconds = max(seconds, 1e-6)
        mask = Image.new("L", (1180, 1180), 0)
        ImageDraw.Draw(mask).ellipse((40, 40, 1140, 1140), fill=255)
        self.mask = mask.filter(ImageFilter.GaussianBlur(90))

    def art(self, t):
        im = self.shot.frame(t / self.seconds).convert("RGBA")
        im.putalpha(self.mask)
        return im

SWITCH_FADE = 0.5           # seconds the sign's second picture takes to fade in
BIG_R = (230, 170)          # the ruling graha as the second picture: plain / ringed

def sign_segment(art, c1, c2, graha, overlay, audio, seconds, dst, index=0, t0=0.0, move=None, clip=None, switches=()):
    """One sign: artwork with its own camera move, the shared sky (stars, smoke, particles, near bokeh) flowing on the
    video clock t0 + t, the ruling graha turning in 3D in the upper right, and text revealed with the voice.
    switches (seconds): there the picture changes, in turn, to a second one (the ruling graha large in the centre over
    its glow and the turning chakra) and back (owner, 22 Dec: one picture held 10–16 s on every sign). overlay: an RGBA image, or [(layer, start seconds)].
    Exactly seconds × 30 frames."""
    glow, art_rgba, art_at = _art_parts(art, c1, c2) if art else (background(c1, c2, graha, index).convert("RGBA"), None, None)
    try:
        moving = ClipArt(clip) if clip and art_rgba is not None else None
    except Exception as exc:  # noqa: BLE001 — a broken clip never stops the video: the still picture is used
        print(f"GPU clip not used ({type(exc).__name__}); the picture moves with the camera only", flush=True)
        moving = None
    if moving is None and art_rgba is not None:          # no GPU clip: the depth camera gives the still real 3D motion
        moving = DepthArt.make(art, seconds, index)
    wheel = chakra(index, c2).resize((CHAKRA // 2, CHAKRA // 2), Image.LANCZOS)
    sky = _sky_layers()
    planet = Planet(graha, radius=PLANET_R[1] if LOOK[graha].get("ring") else PLANET_R[0], seed=index)
    ring = rings(planet)
    moon = None if graha == "चंद्र" else Planet("चंद्र", radius=26, seed=index + 7)   # a small moon circling the graha
    hr = int(planet.r * 2)
    halo = Image.new("RGBA", (2 * hr, 2 * hr))
    ImageDraw.Draw(halo).ellipse((hr * .2, hr * .2, hr * 1.8, hr * 1.8), fill=tuple(int(v) for v in _rgb(LOOK[graha]["glow"])) + (90,))
    halo = halo.filter(ImageFilter.GaussianBlur(hr * .25))
    move = move or MOVE_ORDER[index % len(MOVE_ORDER)]
    texts = _reveals(overlay)
    starts = [r.start for r in texts]
    frames = round(seconds * FPS30)
    big = second_glow = None
    switches = [x for x in (switches or ()) if 0 < x < seconds]
    if switches:
        big = Planet(graha, radius=BIG_R[1] if LOOK[graha].get("ring") else BIG_R[0], seed=index + 3)
        big_ring = rings(big)
        second_glow = background(c1, c2, graha, index + 5).convert("RGBA")
        br = int(big.r * 2.6)
        big_halo = Image.new("RGBA", (2 * br, 2 * br))
        ImageDraw.Draw(big_halo).ellipse((br * .25, br * .25, br * 1.75, br * 1.75),
                                         fill=tuple(int(v) for v in _rgb(LOOK[graha]["glow"])) + (110,))
        big_halo = big_halo.filter(ImageFilter.GaussianBlur(br * .22))
    BIG_AT = (540, 720)

    def second(t):
        """The second picture: the ruling graha large and turning, its glow, and the chakra turning behind it."""
        layer = second_glow.copy()
        turning = chakra_frame(wheel, t, index)
        layer.alpha_composite(turning, (CHAKRA_AT[0] - CHAKRA // 2, CHAKRA_AT[1] - CHAKRA // 2))
        layer.alpha_composite(big_halo, (BIG_AT[0] - big_halo.width // 2, BIG_AT[1] - big_halo.height // 2))
        if big_ring:
            layer.alpha_composite(big_ring[0], (BIG_AT[0] - big_ring[0].width // 2, BIG_AT[1] - big_ring[0].height // 2))
        layer.alpha_composite(big.frame(t, SPIN), (BIG_AT[0] - big.size // 2, BIG_AT[1] - big.size // 2))
        if big_ring:
            layer.alpha_composite(big_ring[1], (BIG_AT[0] - big_ring[1].width // 2, BIG_AT[1] - big_ring[1].height // 2))
        return _camera(layer.convert("RGB"), t, seconds, "dolly-in", _punch(t, starts)).convert("RGBA")

    def make(t):
        g = t0 + t
        passed = [x for x in switches if x <= t]
        on_second = len(passed) % 2 == 1                   # pictures alternate: artwork, graha, artwork...
        k = min(1.0, (t - passed[-1]) / SWITCH_FADE) if passed else 1.0
        now, before = (second, first) if on_second else (first, second)
        if k >= 1.0:
            return finish(now(t), t, g, small=not on_second)
        im = Image.blend(before(t), now(t), k)
        return finish(im, t, g, small=True)

    def first(t):
        layer = glow.copy()
        turning = chakra_frame(wheel, t, index)
        at = (CHAKRA_AT[0] - CHAKRA // 2, CHAKRA_AT[1] - CHAKRA // 2)
        layer.alpha_composite(turning, at)
        if art_rgba is not None:
            layer.alpha_composite(moving.art(t) if moving else art_rgba, art_at)
            faint = turning.copy()
            faint.putalpha(turning.getchannel("A").point(lambda v: int(v * .32)))
            layer.alpha_composite(faint, at)        # a soft glow of the chakra over the artwork too
        return _camera(layer.convert("RGB"), t, seconds, move, _punch(t, starts), _beat(t, seconds)).convert("RGBA")

    def finish(im, t, g, small=True):
        sx, sy, sm = _sky(g)
        im.alpha_composite(sky["stars"].crop((sx, sy, sx + W, sy + H)))
        im.alpha_composite(sky["smoke"].crop((0, sm, W, sm + H)))
        if not small:      # the second picture is the graha itself: no small one in the corner
            sky["parts"].draw(im, g)
            sky["bokeh"](im, g)
            for r in texts:
                r.draw(im, t)
            return _flash(im.convert("RGB"), t, seconds)
        pc = planet_center(t)
        im.alpha_composite(halo, (pc[0] - halo.width // 2, pc[1] - halo.height // 2))
        mx, my, front_moon = moon_position(planet, pc, t, index)
        if moon and not front_moon:
            im.alpha_composite(moon.frame(t, MOON_SPIN), (mx - moon.size // 2, my - moon.size // 2))
        if ring:
            back, front = ring
            im.alpha_composite(back, (pc[0] - back.width // 2, pc[1] - back.height // 2))
        im.alpha_composite(planet.frame(t, SPIN), (pc[0] - planet.size // 2, pc[1] - planet.size // 2))
        if ring:
            im.alpha_composite(front, (pc[0] - front.width // 2, pc[1] - front.height // 2))
        if moon and front_moon:
            im.alpha_composite(moon.frame(t, MOON_SPIN), (mx - moon.size // 2, my - moon.size // 2))
        sky["parts"].draw(im, g)
        sky["bokeh"](im, g)
        for r in texts:
            r.draw(im, t)
        return _flash(im.convert("RGB"), t, seconds)
    return _encode(frames, seconds, audio, dst, make)

# ---------- birthday special (module 25): lotus, diya, falling petals, stars and divine light ----------
def _petal(w, h, color):
    """A shaded petal: deep at the base, light toward the tip, a soft central vein and a thin gold rim."""
    yy, xx = np.mgrid[0:h, 0:w]
    u, v = (xx - (w - 1) / 2) / (w / 2), (yy - (h - 1) / 2) / (h / 2)
    r = u ** 2 + v ** 2
    inside = np.clip((1 - r) * min(w, h) / 3, 0, 1)
    tip = (1 - (yy / (h - 1))) ** .8                       # 1 at the tip (top), 0 at the base
    base = np.array(color[:3], np.float32)
    rgb = base * (.55 + .45 * tip[..., None]) + (255 - base) * (.3 * tip ** 3)[..., None]
    rgb = rgb + np.exp(-(u / .12) ** 2)[..., None] * 30 * tip[..., None]
    rim = np.clip(1 - np.abs(r - .9) / .1, 0, 1) * .5
    rgb = rgb * (1 - rim[..., None]) + np.array((255, 214, 140)) * rim[..., None]
    side = (.85 + .15 * u)[..., None]                       # light from the upper left
    a = inside * color[3]
    return Image.fromarray(np.dstack([(rgb * side).clip(0, 255), a]).astype(np.uint8), "RGBA")

def _lotus(size=520):
    """A pink-gold lotus drawn from rotated petals (back row, then front row), lit from above."""
    im = Image.new("RGBA", (size, size))
    cx, cy = size // 2, int(size * .62)
    for ring, (n, pw, ph, col, spread) in enumerate(((9, 90, 230, (214, 96, 140, 255), 160), (7, 96, 240, (240, 140, 170, 255), 120),
                                                    (5, 100, 220, (255, 190, 200, 255), 70))):
        k0 = size / 520
        pw, ph = int(pw * k0), int(ph * k0)
        petal = _petal(pw, ph, col)
        for k in range(n):
            ang = -spread / 2 + spread * k / max(n - 1, 1)
            rp = petal.rotate(-ang, expand=True, resample=Image.BICUBIC)
            r = math.radians(ang)
            x = cx + math.sin(r) * ph * .42 - rp.width / 2
            y = cy - math.cos(r) * ph * .42 - rp.height / 2 + ring * 12 * k0
            im.alpha_composite(rp, (int(x), int(y)))
    return im

_BDAY = {}
def _birthday_layers():
    if not _BDAY:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / 900) ** 2 + ((yy - 780) / 1200) ** 2).clip(0, 1)[..., None]
        bg = _rgb("#b0467a") * .7 * (1 - r) ** 1.8 + _rgb("#12041a") * (1 - (1 - r) ** 1.8)
        ang = np.arctan2(xx - W / 2, yy + 300)                       # light rays from above the top edge
        rays = (np.cos(ang * 22) * .5 + .5) ** 6 * np.clip(1 - yy / 1300, 0, 1)
        bg = bg + rays[..., None] * np.array((255, 214, 150)) * .18
        _BDAY["bg"] = Image.fromarray(bg.clip(0, 255).astype(np.uint8)).convert("RGBA")
        lotus = _lotus(620)
        glow = Image.new("RGBA", (W, H))
        ImageDraw.Draw(glow).ellipse((W / 2 - 340, 480, W / 2 + 340, 1060), fill=(255, 190, 120, 120))
        _BDAY["glow"] = glow.filter(ImageFilter.GaussianBlur(80))
        _BDAY["lotus"] = lotus
        bowl = Image.new("RGBA", (220, 110))
        bd = ImageDraw.Draw(bowl)
        bd.pieslice((0, -110, 219, 109), 0, 180, fill=(176, 98, 40, 255))
        bd.ellipse((0, -14, 219, 26), fill=(236, 170, 70, 255))
        _BDAY["bowl"] = bowl
        _BDAY["petals"] = [_petal(34, 22, (255, 150, 180, 235)).rotate(a, expand=True) for a in (0, 45, 90, 135)]
        rng = np.random.default_rng(5)
        _BDAY["fall"] = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(60, 140), rng.uniform(0, 6.3), int(rng.integers(4)))
                         for _ in range(38)]
    return _BDAY

def birthday_frame(t, t0=0.0):
    b = _birthday_layers()
    sky = _sky_layers()
    g = t0 + t
    im = b["bg"].copy()
    sx, sy, _ = _sky(g)
    im.alpha_composite(sky["stars"].crop((sx, sy, sx + W, sy + H)))
    pulse = .85 + .15 * math.sin(g * 2.1)
    glow = b["glow"].copy()
    glow.putalpha(glow.getchannel("A").point(lambda a: int(a * pulse)))
    im.alpha_composite(glow)
    lotus = b["lotus"]
    im.alpha_composite(lotus, (W // 2 - lotus.width // 2, 470))
    im.alpha_composite(b["bowl"], (W // 2 - 110, 820))
    flick = 1 + .08 * math.sin(g * 13) + .05 * math.sin(g * 29)
    fh, fw = int(84 * flick), 38
    flame = Image.new("RGBA", (200, 260))
    fd = ImageDraw.Draw(flame)
    fd.ellipse((100 - 70, 130 - 70, 100 + 70, 130 + 70), fill=(255, 170, 60, 90))
    flame = flame.filter(ImageFilter.GaussianBlur(22))
    fd = ImageDraw.Draw(flame)
    fd.polygon([(100, 130 - fh), (100 - fw / 2, 130), (100 + fw / 2, 130)], fill=(255, 196, 70, 255))
    fd.ellipse((100 - fw / 2, 130 - fw / 2 - 6, 100 + fw / 2, 130 + fw / 2 - 6), fill=(255, 196, 70, 255))
    fd.ellipse((100 - 8, 130 - 30, 100 + 8, 130 + 2), fill=(255, 250, 220, 255))
    im.alpha_composite(flame, (W // 2 - 100, 820 - 130 + 4))
    for x, y, v, ph, k in b["fall"]:
        p = b["petals"][(k + int(g * 2)) % 4]
        im.alpha_composite(p, (int(x + 40 * math.sin(g * .7 + ph)) % W, int((y + v * g) % (H + 60)) - 60))
    sky["parts"].draw(im, g)
    return im

def birthday_segment(overlay, audio, seconds, dst, t0=0.0):
    texts = _reveals(overlay)
    frames = round(seconds * FPS30)

    def make(t):
        im = birthday_frame(t, t0)
        for r in texts:
            r.draw(im, t)
        return _flash(im.convert("RGB"), t, seconds)
    return _encode(frames, seconds, audio, dst, make)

# ---------- hook and close (owner: "motion wala bnao, bhagwan ki photo kam karo"): the turning zodiac wheel ----------
WHEEL_AT, WHEEL_R = (540, 890), 500     # owner: big, reaching low; the text sits over it
SYMBOL_FONT = "/usr/share/fonts/truetype/noto/NotoSansSymbols-Bold.ttf"
SIGN_SYMBOLS = "♈♉♊♋♌♍♎♏♐♑♒♓"
_WHEEL = {}

def _wheel_layers():
    """Deep night sky, a gold ring of the 12 rashi symbols, an inner ring of ticks and a glowing sun at the centre."""
    if _WHEEL:
        return _WHEEL
    from PIL import ImageFont
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - WHEEL_AT[0]) / 1000) ** 2 + ((yy - WHEEL_AT[1]) / 1250) ** 2).clip(0, 1)[..., None]
    k = (1 - r) ** 1.6
    lk = look()
    bg = _rgb(lk["centre"]) * k + _rgb(lk["edge"]) * (1 - k)          # brighter at the centre (owner: "aakarshit")
    bg = bg + _rgb(lk["glow"]) * (np.clip(1 - r * 2.2, 0, 1) ** 2) * .35   # warm glow round the sun
    _WHEEL["bg"] = Image.fromarray(bg.clip(0, 255).astype(np.uint8)).convert("RGBA")
    s, R = 2, WHEEL_R
    size = 2 * (R + 30)
    ring = Image.new("RGBA", (size * s, size * s))
    d = ImageDraw.Draw(ring)
    c = size * s / 2
    gold, soft = (255, 205, 110, 255), (255, 205, 110, 120)
    import rashifal
    band = Image.new("RGBA", (size * s, size * s))
    bd = ImageDraw.Draw(band)
    for i, sign in enumerate(rashifal.SIGNS):                 # each rashi's own colour in its slice of the ring
        col = tuple(int(v) for v in _rgb(rashifal.COLORS[sign][1])) + (190,)
        bd.pieslice((c - R * s, c - R * s, c + R * s, c + R * s), i * 30 - 105, i * 30 - 75, fill=col)
    bd.ellipse((c - (R - 120) * s, c - (R - 120) * s, c + (R - 120) * s, c + (R - 120) * s), fill=(0, 0, 0, 0))
    ring.alpha_composite(band)
    d = ImageDraw.Draw(ring)
    for rad, width, col in ((R, 9, gold), (R - 120, 6, gold), (R - 24, 2, soft), (R - 96, 2, soft)):
        d.ellipse((c - rad * s, c - rad * s, c + rad * s, c + rad * s), outline=col, width=width * s)
    font = ImageFont.truetype(SYMBOL_FONT, 72 * s)
    for i, sym in enumerate(SIGN_SYMBOLS):
        a = math.radians(i * 30 - 90)
        b = math.radians(i * 30 - 75)                         # dividers between the signs
        d.line((c + (R - 120) * s * math.cos(b), c + (R - 120) * s * math.sin(b), c + R * s * math.cos(b), c + R * s * math.sin(b)),
               fill=soft, width=3 * s)
        x, y = c + (R - 60) * s * math.cos(a), c + (R - 60) * s * math.sin(a)
        d.text((x, y), sym, font=font, fill=(255, 226, 150, 255), anchor="mm", stroke_width=2 * s, stroke_fill=(90, 30, 0, 255))
    _WHEEL["ring"] = ring.resize((size, size), Image.LANCZOS)
    ticks = Image.new("RGBA", (size * s, size * s))
    d = ImageDraw.Draw(ticks)
    for i in range(72):
        a = math.radians(i * 5)
        r0 = (R - 172 if i % 6 == 0 else R - 154) * s
        d.line((c + r0 * math.cos(a), c + r0 * math.sin(a), c + (R - 140) * s * math.cos(a), c + (R - 140) * s * math.sin(a)),
               fill=(255, 215, 140, 200 if i % 6 == 0 else 110), width=3 * s)
    _WHEEL["ticks"] = ticks.resize((size, size), Image.LANCZOS)
    glow = Image.new("RGBA", (size, size))
    ImageDraw.Draw(glow).ellipse((size / 2 - R - 10, size / 2 - R - 10, size / 2 + R + 10, size / 2 + R + 10), outline=(255, 170, 70, 150), width=40)
    _WHEEL["ring_glow"] = glow.filter(ImageFilter.GaussianBlur(30))
    _WHEEL["sun"] = Planet("सूर्य", radius=170, seed=3)
    hr = 390
    halo = Image.new("RGBA", (2 * hr, 2 * hr))
    ImageDraw.Draw(halo).ellipse((hr * .25, hr * .25, hr * 1.75, hr * 1.75), fill=(255, 170, 60, 150))
    _WHEEL["halo"] = halo.filter(ImageFilter.GaussianBlur(70))
    n = 1900                                                  # soft gold sunburst behind the wheel, turning slowly
    rays = Image.new("RGBA", (n // 2, n // 2))
    rd = ImageDraw.Draw(rays)
    for i in range(24):
        rd.pieslice((0, 0, n // 2, n // 2), i * 15, i * 15 + 6, fill=look()["rays"] + (46,))
    _WHEEL["rays"] = rays.filter(ImageFilter.GaussianBlur(6)).resize((n // 3, n // 3), Image.LANCZOS)   # turned small, then enlarged
    return _WHEEL

def _orbit(t, rx, ry, speed, phase):
    a = 2 * math.pi * (speed * t + phase)
    return (WHEEL_AT[0] + rx * math.cos(a), WHEEL_AT[1] + ry * math.sin(a) - .25 * ry * math.cos(a)), math.sin(a) > 0

def _orbiters(grahas):
    """The moon and today's grahas with it, small and turning, each on its own orbit round the sun."""
    names = ["चंद्र"] + [g for g in grahas if g in LOOK and g not in ("चंद्र", "सूर्य")]
    return [(Planet(g, radius=38 if g == "चंद्र" else 30, seed=11 + i), 265 + 36 * i, 72 + 12 * i, .11 - .02 * i, i / 3)
            for i, g in enumerate(names[:3])]

def wheel_frame(t, t0=0.0, grahas=(), index=0, orbiters=None):
    w = _wheel_layers()
    sky = _sky_layers()
    g = t0 + t
    im = w["bg"].copy()
    sx, sy, sm = _sky(g)
    im.alpha_composite(sky["stars"].crop((sx, sy, sx + W, sy + H)))
    im.alpha_composite(sky["smoke"].crop((0, sm, W, sm + H)))
    turn = 1 if index == 0 else -1
    rays = w["rays"].rotate(turn * 3 * t, resample=Image.BILINEAR).resize((1900, 1900), Image.BILINEAR)
    im.alpha_composite(rays, (WHEEL_AT[0] - rays.width // 2, WHEEL_AT[1] - rays.height // 2))
    ring = w["ring"]
    at = (WHEEL_AT[0] - ring.width // 2, WHEEL_AT[1] - ring.height // 2)
    pulse = .75 + .25 * math.sin(g * 1.7)
    rg = w["ring_glow"].copy()
    rg.putalpha(rg.getchannel("A").point(lambda a: int(a * pulse)))
    im.alpha_composite(rg, at)
    start = (DAY["n"] % 12) * 30                                   # a different rashi at the top each day
    im.alpha_composite(ring.rotate(turn * 7 * t + start, resample=Image.BICUBIC), at)
    im.alpha_composite(w["ticks"].rotate(-turn * 14 * t, resample=Image.BICUBIC), at)
    halo = w["halo"].copy()
    halo.putalpha(halo.getchannel("A").point(lambda a: int(a * (.8 + .2 * math.sin(g * 2.3)))))
    im.alpha_composite(halo, (WHEEL_AT[0] - halo.width // 2, WHEEL_AT[1] - halo.height // 2))
    orbiters = _orbiters(grahas) if orbiters is None else orbiters
    placed = []
    for planet, rx, ry, speed, phase in orbiters:
        (x, y), front = _orbit(t, rx, ry, speed, phase + index * .17)
        placed.append((planet.frame(t, MOON_SPIN), int(x) - planet.size // 2, int(y) - planet.size // 2, front))
    for p, x, y, front in placed:
        if not front:
            im.alpha_composite(p, (x, y))
    sun = w["sun"]
    im.alpha_composite(sun.frame(t, SPIN), (WHEEL_AT[0] - sun.size // 2, WHEEL_AT[1] - sun.size // 2))
    for p, x, y, front in placed:
        if front:
            im.alpha_composite(p, (x, y))
    sky["parts"].draw(im, g)
    sky["bokeh"](im, g)
    return im

def wheel_segment(overlay, audio, seconds, dst, t0=0.0, grahas=(), index=0, switches=()):
    """Hook (index 0) and close (index 1): the zodiac wheel turning, the sun spinning, the moon and today's grahas
    circling it, the shared sky flowing, and the text revealed with the voice. switches (seconds): there the scene
    changes to another design and back. Exactly seconds × 30 frames."""
    texts = _reveals(overlay)
    orbiters = _orbiters(grahas)
    frames = round(seconds * FPS30)
    switches = [x for x in (switches or ()) if 0 < x < seconds]

    def make(t):
        passed = [x for x in switches if x <= t]
        other = len(passed) % 2 == 1
        im = day_frame(t, t0, grahas, index, orbiters, other=other)
        k = min(1.0, (t - passed[-1]) / SWITCH_FADE) if passed else 1.0
        if k < 1.0:
            im = Image.blend(day_frame(t, t0, grahas, index, orbiters, other=not other), im, k)
        for r in texts:
            r.draw(im, t)
        return _flash(im.convert("RGB"), t, seconds)
    return _encode(frames, seconds, audio, dst, make)

def still_segment(image, audio, seconds, dst, index=0):
    """Hook and close: the owner's cover (with its text) on a slow zoom, gold particles and soft light cuts."""
    layer = Image.open(image).convert("RGB")
    parts = Particles(100 + index, 45)
    frames = round(seconds * FPS30)
    move = (1.00, 1.05) if index == 0 else (1.05, 1.00)

    def make(t):
        im = _camera(layer, t, seconds, move).convert("RGBA")
        parts.draw(im, t)
        return _flash(im.convert("RGB"), t, seconds)
    return _encode(frames, seconds, audio, dst, make)


# Owner: "design bhi change karo, sirf colour hi nahi" — the opening, the close and the thumbnail take one of four
# different scenes by date (yesterday always had another): the zodiac wheel, the big moon in today's rashi, the
# twelve rashis with today's favoured ones glowing, and today's grahas in a row. All from the computed sky.
DESIGNS = ("wheel", "moon", "grid", "planets", "kundli", "mandala")
_DESIGN = {}
MIDDLE = (470, 1180)    # the scene's own space: the text sits above and below it

def design():
    return DESIGNS[DAY["n"] % len(DESIGNS)] if DAY["n"] > 0 else "wheel"

def _today():
    if "p" not in _DESIGN:
        from datetime import date
        import panchang
        _DESIGN["p"] = panchang.compute(date.fromordinal(DAY["n"]).isoformat())
    return _DESIGN["p"]

def _font(path, size):
    from PIL import ImageFont
    return ImageFont.truetype(path, size)

def _backdrop(t, g, index):
    """The day's sky colours, stars, smoke and slow rays (shared by every design)."""
    w, sky = _wheel_layers(), _sky_layers()
    im = w["bg"].copy()
    sx, sy, sm = _sky(g)
    im.alpha_composite(sky["stars"].crop((sx, sy, sx + W, sy + H)))
    im.alpha_composite(sky["smoke"].crop((0, sm, W, sm + H)))
    rays = w["rays"].rotate((1 if index == 0 else -1) * 3 * t, resample=Image.BILINEAR).resize((1900, 1900), Image.BILINEAR)
    im.alpha_composite(rays, (WHEEL_AT[0] - rays.width // 2, WHEEL_AT[1] - rays.height // 2))
    return im

def _finish(im, g):
    sky = _sky_layers()
    sky["parts"].draw(im, g)
    sky["bokeh"](im, g)
    return im

def _moon_layers():
    if "moon" in _DESIGN:
        return _DESIGN["moon"]
    import rashifal
    p = _today()
    glow = Image.new("RGBA", (W, H))                 # today's moon rashi in a golden disc beside the moon
    rashifal._medallion(glow, SIGN_SYMBOLS[rashifal.SIGNS.index(p["moon_sign"])], 840, 1040, rad=100, size=130)
    hr = 420
    halo = Image.new("RGBA", (2 * hr, 2 * hr))
    ImageDraw.Draw(halo).ellipse((hr * .3, hr * .3, hr * 1.7, hr * 1.7), fill=(220, 230, 255, 120))
    import panchang
    _DESIGN["moon"] = dict(symbol=glow, halo=halo.filter(ImageFilter.GaussianBlur(60)), planet=Planet("चंद्र", radius=200, seed=5),
                           nak=panchang.NAKSHATRAS.index(p["nakshatra"]))
    return _DESIGN["moon"]

def moon_frame(t, g, index):
    """The big moon, turning, before today's moon rashi; the 27 nakshatras round it, today's shining."""
    L = _moon_layers()
    im = _backdrop(t, g, index)
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy, rx, ry = 500, 800, 430, 300
    for k in range(27):
        a = 2 * math.pi * (k / 27 + .012 * t) - math.pi / 2
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        if k == L["nak"]:
            r = 17 + 4 * math.sin(g * 3)
            d.ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), fill=(255, 220, 120, 70))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 236, 170, 255))
        else:
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 225, 160, 200))
    halo = L["halo"]
    im.alpha_composite(halo, (cx - halo.width // 2, cy - halo.height // 2))
    m = L["planet"]
    im.alpha_composite(m.frame(t, MOON_SPIN), (cx - m.size // 2, int(cy - m.size // 2 + 10 * math.sin(2 * math.pi * t / 5))))
    im.alpha_composite(L["symbol"], (0, int(6 * math.sin(g * 1.7))))
    return _finish(im, g)

GRID_AT = [(x, 530 + 185 * r) for r in range(4) for x in (210, 540, 870)]

def _grid_layers():
    if "grid" in _DESIGN:
        return _DESIGN["grid"]
    import rashifal
    p = _today()
    best = rashifal.close_line(p)[1]
    medals = Image.new("RGBA", (W, H))
    for k, (x, y) in enumerate(GRID_AT):
        rashifal._medallion(medals, SIGN_SYMBOLS[k], x, y, rad=74, size=96)
    glow = Image.new("RGBA", (W, H))
    gd = ImageDraw.Draw(glow)
    for s in best:
        x, y = GRID_AT[rashifal.SIGNS.index(s)]
        gd.ellipse((x - 112, y - 112, x + 112, y + 112), fill=(255, 190, 70, 230))
    _DESIGN["grid"] = dict(medals=medals, glow=glow.filter(ImageFilter.GaussianBlur(26)), best=best)
    return _DESIGN["grid"]

def grid_frame(t, g, index):
    """The twelve rashis; today's favoured ones glow — a "?" over them in the opening, their names at the close."""
    import rashifal
    L = _grid_layers()
    im = _backdrop(t, g, index)
    glow = L["glow"].copy()
    glow.putalpha(glow.getchannel("A").point(lambda a: int(a * (.55 + .45 * math.sin(g * 2.6)))))
    im.alpha_composite(glow)
    im.alpha_composite(L["medals"])
    d = ImageDraw.Draw(im, "RGBA")
    for s in L["best"]:
        x, y = GRID_AT[rashifal.SIGNS.index(s)]
        if index == 0:
            bob = 6 * math.sin(g * 3 + x / 90)
            d.ellipse((x + 30, y - 104 + bob, x + 104, y - 30 + bob), fill=(170, 20, 10, 240), outline=(255, 215, 120, 255), width=4)
            d.text((x + 67, y - 70 + bob), "?", font=_font(rashifal.FONT, 56), fill="#fff27a", anchor="mm",
                   stroke_width=2, stroke_fill="#5a0a00")
        else:
            d.text((x, y + 96), s, font=_font(rashifal.FONT, 30), fill="#fff27a", anchor="mm", stroke_width=3, stroke_fill="#2a0a00")
    return _finish(im, g)

def _planet_layers():
    if "planets" in _DESIGN:
        return _DESIGN["planets"]
    import panchang
    p = _today()
    row = []
    for k, gname in enumerate(panchang.PLANETS):
        a = math.radians(205 + k * 130 / 6)                  # on the arc drawn behind them
        x = int(ARC[0] + ARC[2] * math.cos(a))
        y = int(ARC[1] + ARC[3] * math.sin(a))
        r = 74 if gname == "सूर्य" else 66 if gname == "चंद्र" else 54
        row.append((gname, x, int(y), Planet(gname, radius=r, seed=21 + k), p["signs"][gname]))
    halo = Image.new("RGBA", (300, 300))
    ImageDraw.Draw(halo).ellipse((50, 50, 250, 250), fill=(225, 235, 255, 150))
    _DESIGN["halo"] = halo.filter(ImageFilter.GaussianBlur(30))
    _DESIGN["planets"] = row
    return row

ARC = (540, 1080, 430, 420)    # centre and radii of the grahas' arc

def planets_frame(t, g, index):
    """Today's seven grahas in an arc, each turning, with the rashi it stands in; the moon shines brightest."""
    import rashifal
    im = _backdrop(t, g, index)
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy, rx, ry = ARC
    for k, (w, a) in enumerate(((10, 40), (3, 170))):
        d.arc((cx - rx, cy - ry, cx + rx, cy + ry), 195, 345, fill=(255, 205, 110, a), width=w)
    name, small = _font(rashifal.FONT, 30), _font(rashifal.FONT, 26)
    for k, (gname, x, y, planet, sign) in enumerate(_planet_layers()):
        y += int(8 * math.sin(2 * math.pi * t / 4 + k))
        if gname == "चंद्र":
            halo = _DESIGN["halo"].copy()
            halo.putalpha(halo.getchannel("A").point(lambda a: int(a * (.7 + .3 * math.sin(g * 2.5)))))
            im.alpha_composite(halo, (x - 150, y - 150))
        im.alpha_composite(planet.frame(t, SPIN if gname == "सूर्य" else MOON_SPIN), (x - planet.size // 2, y - planet.size // 2))
        d = ImageDraw.Draw(im, "RGBA")
        d.text((x, y + planet.r + 28), gname, font=name, fill="#ffe3a3", anchor="mm", stroke_width=3, stroke_fill="#1a0800")
        d.text((x, y + planet.r + 62), sign, font=small, fill="#fff27a" if gname == "चंद्र" else "white", anchor="mm",
               stroke_width=3, stroke_fill="#1a0800")
    return _finish(im, g)

KUNDLI_AT, KUNDLI_S = (540, 830), 680
# North-Indian chart: where each house's centre lies, as a share of the square (house 1 at the top centre)
HOUSE_AT = ((.5, .27), (.25, .1), (.1, .25), (.27, .5), (.1, .75), (.25, .9), (.5, .73), (.75, .9), (.9, .75), (.73, .5),
            (.9, .25), (.75, .1))
SHORT = {"सूर्य": "सू", "चंद्र": "चं", "मंगल": "मं", "बुध": "बु", "गुरु": "गु", "शुक्र": "शु", "शनि": "श"}

def _kundli_layers():
    if "kundli" in _DESIGN:
        return _DESIGN["kundli"]
    import rashifal, panchang
    p = _today()
    S, (cx, cy) = KUNDLI_S, KUNDLI_AT
    x0, y0 = cx - S // 2, cy - S // 2
    pt = lambda fx, fy: (x0 + fx * S, y0 + fy * S)
    lines = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(lines)
    d.rectangle((x0 - 14, y0 - 14, x0 + S + 14, y0 + S + 14), fill=(20, 6, 30, 150))
    for col, w in (((255, 190, 80, 90), 14), ((255, 220, 140, 255), 5)):
        d.rectangle((x0, y0, x0 + S, y0 + S), outline=col, width=w)
        d.line(pt(0, 0) + pt(1, 1), fill=col, width=w)
        d.line(pt(1, 0) + pt(0, 1), fill=col, width=w)
        d.polygon(pt(.5, 0) + pt(1, .5) + pt(.5, 1) + pt(0, .5), outline=col, width=w)
    lines = lines.filter(ImageFilter.GaussianBlur(.6))
    first = rashifal.SIGNS.index(p["moon_sign"])           # चंद्र कुंडली: the moon's rashi is the first house
    signs = [(first + h) % 12 for h in range(12)]
    homes = {}
    for gname in panchang.PLANETS:
        homes.setdefault((rashifal.SIGNS.index(p["signs"][gname]) - first) % 12, []).append(gname)
    nums = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(nums)
    for h, (fx, fy) in enumerate(HOUSE_AT):
        x, y = pt(fx, fy)
        d.text((x, y + (34 if h in (0, 3, 6, 9) else 0) - (0 if h in (0, 3, 6, 9) else 26)), str(signs[h] + 1),
               font=_font(rashifal.FONT, 34), fill=(255, 226, 160, 210), anchor="mm")
    hg = Image.new("RGBA", (260, 260))
    ImageDraw.Draw(hg).ellipse((40, 40, 220, 220), fill=(255, 200, 90, 170))
    _DESIGN["kundli"] = dict(lines=lines, nums=nums, homes=homes, pt=pt, glow=hg.filter(ImageFilter.GaussianBlur(35)))
    return _DESIGN["kundli"]

def kundli_frame(t, g, index):
    """Today's चंद्र कुंडली: the moon's rashi as the first house, each graha in the house of the rashi it stands in
    (computed), the grahas appearing one by one, the moon's house glowing."""
    import rashifal
    L = _kundli_layers()
    im = _backdrop(t, g, index)
    glow = L["glow"].copy()
    glow.putalpha(glow.getchannel("A").point(lambda a: int(a * (.6 + .4 * math.sin(g * 2.2)))))
    x, y = L["pt"](*HOUSE_AT[0])
    im.alpha_composite(glow, (int(x) - 130, int(y) - 130))
    im.alpha_composite(L["lines"])
    im.alpha_composite(L["nums"])
    d = ImageDraw.Draw(im, "RGBA")
    d.text((KUNDLI_AT[0], KUNDLI_AT[1] - KUNDLI_S // 2 - 40), "आज की चंद्र कुंडली", font=_font(rashifal.FONT, 32),
           fill="#ffe3a3", anchor="mm", stroke_width=3, stroke_fill="#1a0800")
    font = _font(rashifal.FONT, 46)
    k = 0
    for h, names in sorted(L["homes"].items()):
        hx, hy = L["pt"](*HOUSE_AT[h])
        for j, gname in enumerate(names):
            show = min(1.0, max(0.0, (t - .25 * k) / .4)) if index == 0 else 1.0
            k += 1
            if show <= 0:
                continue
            yy = hy + (j - (len(names) - 1) / 2) * 44 - (12 if h in (0, 3, 6, 9) else -8)
            col = (255, 242, 122) if gname == "चंद्र" else (255, 255, 255)
            d.text((hx, yy + 10 * (1 - show)), SHORT[gname], font=font, fill=col + (int(255 * show),), anchor="mm",
                   stroke_width=3, stroke_fill=(30, 8, 0, int(255 * show)))
    return _finish(im, g)

def _mandala_layers():
    if "mandala" in _DESIGN:
        return _DESIGN["mandala"]
    import rashifal
    p = _today()
    def ring(size, petals, r0, r1, width, col):
        s = 2
        im = Image.new("RGBA", (size * s, size * s))
        d = ImageDraw.Draw(im)
        c = size * s / 2
        for i in range(petals):
            a = 2 * math.pi * i / petals
            pts = []
            for k in range(25):            # a pointed petal from r0 out to r1
                u = k / 24
                pts.append((u, math.sin(math.pi * u) * math.pi / petals * .9))
            outline = [(c + s * (r0 + (r1 - r0) * u) * math.cos(a + sp), c + s * (r0 + (r1 - r0) * u) * math.sin(a + sp)) for u, sp in pts]
            outline += [(c + s * (r0 + (r1 - r0) * u) * math.cos(a - sp), c + s * (r0 + (r1 - r0) * u) * math.sin(a - sp)) for u, sp in reversed(pts)]
            d.polygon(outline, fill=col[:3] + (40,), outline=col, width=width * s)
        for rr in (r0, r1 + 12):
            d.ellipse((c - rr * s, c - rr * s, c + rr * s, c + rr * s), outline=col, width=2 * s)
        return im.resize((size, size), Image.LANCZOS)
    outer = ring(900, 24, 250, 420, 3, (255, 210, 120, 220))
    inner = ring(900, 12, 140, 250, 3, (255, 180, 90, 240))
    dots = Image.new("RGBA", (900, 900))
    d = ImageDraw.Draw(dots)
    for i in range(48):
        a = 2 * math.pi * i / 48
        x, y = 450 + 438 * math.cos(a), 450 + 438 * math.sin(a)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 226, 150, 220))
    centre = Image.new("RGBA", (W, H))
    # 23 Dec review: the moon rashi's glyph alone at the centre of the opening and closing cards made other signs feel
    # left out ("सिर्फ़ वृषभ का चिह्न"); ॐ belongs to every viewer.
    rashifal._medallion(centre, "ॐ", 540, 830, rad=120, size=130, font=rashifal.FONT)
    glow = outer.filter(ImageFilter.GaussianBlur(14))
    _DESIGN["mandala"] = dict(outer=outer, inner=inner, dots=dots, centre=centre, glow=glow)
    return _DESIGN["mandala"]

def mandala_frame(t, g, index):
    """A golden lotus mandala turning (two rings, opposite ways) round ॐ."""
    L = _mandala_layers()
    im = _backdrop(t, g, index)
    at = (540 - 450, 830 - 450)
    glow = L["glow"].copy()                         # nearly round: it pulses instead of turning (faster)
    glow.putalpha(glow.getchannel("A").point(lambda a: int(a * (.6 + .4 * math.sin(g * 1.8)))))
    im.alpha_composite(glow, at)
    im.alpha_composite(L["dots"].rotate(-2 * t, resample=Image.BILINEAR), at)
    im.alpha_composite(L["outer"].rotate(4 * t, resample=Image.BILINEAR), at)
    im.alpha_composite(L["inner"].rotate(-7 * t, resample=Image.BILINEAR), at)
    im.alpha_composite(L["centre"], (0, int(5 * math.sin(g * 1.6))))
    return _finish(im, g)

def _frame_layer():
    """A thin double gold border with corner diamonds and a soft vignette over every design (a finished look)."""
    if "frame" in _WHEEL:
        return _WHEEL["frame"]
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
    a = (np.clip(r - .72, 0, 1) / .5) ** 1.5 * 170
    vig = np.zeros((H, W, 4), np.uint8)
    vig[..., 3] = a.clip(0, 255).astype(np.uint8)
    im = Image.fromarray(vig, "RGBA")
    d = ImageDraw.Draw(im)
    gold = (255, 210, 120, 230)
    for m, w in ((22, 4), (34, 2)):
        d.rectangle((m, m, W - m, H - m), outline=gold, width=w)
    for cx, cy in ((28, 28), (W - 28, 28), (28, H - 28), (W - 28, H - 28)):
        d.polygon(((cx, cy - 16), (cx + 16, cy), (cx, cy + 16), (cx - 16, cy)), fill=(255, 226, 150, 255))
    _WHEEL["frame"] = im
    return im

OTHER_DESIGN = {"wheel": "planets"}   # the close's second picture: another design than today's (owner, 22 Dec)

def day_frame(t, t0=0.0, grahas=(), index=0, orbiters=None, other=False):
    """The opening / close scene in today's design (the wheel when no date is set), in the gold frame.
    other: a different design, for a second picture part-way through a long close."""
    kind = design()
    if other:
        kind = OTHER_DESIGN.get(kind, "wheel")
    if kind == "wheel":
        im = wheel_frame(t, t0, grahas, index, orbiters)
    else:
        im = {"moon": moon_frame, "grid": grid_frame, "planets": planets_frame, "kundli": kundli_frame,
              "mandala": mandala_frame}[kind](t, t0 + t, index)
    im.alpha_composite(_frame_layer())
    return im
