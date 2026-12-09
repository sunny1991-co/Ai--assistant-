"""Themed, moving festival backgrounds (owner: "background bhi usi video ke according ho,
rotating wala ya usse bhi achha"). Drawn in code with numpy + Pillow, no downloads,
no image model, so every festival has a background even before any artwork exists.

Layers, back to front (each moves at its own speed, which gives depth):
  1. deep gradient in the theme's colours + slow drifting glow
  2. big outer mandala ring turning one way (slow)
  3. inner chakra (from rashifal_3d.chakra) turning the other way
  4. the theme's own element: moon / sun / diyas / eclipse disk / sacred glyph
  5. optional deity artwork with a slow camera move (studio/assets/festival/<theme>.jpg)
  6. falling or rising particles of the theme (bel leaves, petals, sparkles, kites ...)
  7. soft light sweep
Text and pictures of the video go on top of this (festival_video.py).
"""
from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import rashifal_3d as r3

FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
ASSETS = Path(__file__).with_name("assets") / "festival"
FPS = 30

# theme: deep colour, glow colour, chakra colour, glyph, element, particle kind, particle colour
THEMES = {
    "shiv":      dict(deep="#06122e", glow="#3d6fd6", ring="#9fc4ff", glyph="ॐ", element="crescent", parts="leaf", pc="#6fbf5a"),
    "vishnu":    dict(deep="#1d1204", glow="#e8a91c", ring="#ffd86b", glyph="ॐ", element="halo", parts="leaf", pc="#5fae4a"),
    "krishna":   dict(deep="#03201f", glow="#1f8f8a", ring="#7fe0d0", glyph="ॐ", element="feather", parts="petal", pc="#f6c94a"),
    "ram":       dict(deep="#2a0f02", glow="#e0661a", ring="#ffb46b", glyph="राम", element="sun", parts="petal", pc="#ffb03a"),
    "hanuman":   dict(deep="#2b0a02", glow="#e2541a", ring="#ff9a52", glyph="ॐ", element="halo", parts="petal", pc="#ff7a2a"),
    "devi":      dict(deep="#2a0208", glow="#d4243f", ring="#ffb0a0", glyph="ॐ", element="lotus", parts="petal", pc="#ff4d6d"),
    "ganesh":    dict(deep="#2a1102", glow="#f08a1c", ring="#ffd08a", glyph="श्री", element="halo", parts="sparkle", pc="#ffcf6b"),
    "lakshmi":   dict(deep="#241500", glow="#f2b51c", ring="#ffe38a", glyph="श्री", element="lotus", parts="sparkle", pc="#ffd95a"),
    "saraswati": dict(deep="#1c1a05", glow="#e9d24a", ring="#fff3b0", glyph="ॐ", element="lotus", parts="petal", pc="#fff6c8"),
    "diwali":    dict(deep="#120714", glow="#c2561b", ring="#ffc36b", glyph="श्री", element="diyas", parts="sparkle", pc="#ffd27a"),
    "holi":      dict(deep="#16062a", glow="#d63aa0", ring="#ffd0f0", glyph="ॐ", element="halo", parts="colour", pc="#ff5fb0"),
    "chandra":   dict(deep="#050b1f", glow="#5a6fb0", ring="#dfe6ff", glyph="ॐ", element="moon", parts="star", pc="#f1f4ff"),
    "surya":     dict(deep="#2b1100", glow="#ff8a1c", ring="#ffd35a", glyph="ॐ", element="sun", parts="kite", pc="#ff5a5a"),
    "pitru":     dict(deep="#08070d", glow="#7a5a2a", ring="#d9b87a", glyph="ॐ", element="diyas", parts="ember", pc="#ffb04a"),
    "ganga":     dict(deep="#021a26", glow="#2a9ac0", ring="#b8f0ff", glyph="ॐ", element="waves", parts="diya_float", pc="#ffc46b"),
    "guru":      dict(deep="#1c1404", glow="#d2a13a", ring="#ffe7a8", glyph="ॐ", element="halo", parts="petal", pc="#ffe08a"),
    "jagannath": dict(deep="#200606", glow="#d0342a", ring="#ffd26b", glyph="ॐ", element="halo", parts="petal", pc="#ffcc33"),
    "rakhi":     dict(deep="#24061a", glow="#e04a8a", ring="#ffd27a", glyph="श्री", element="halo", parts="sparkle", pc="#ffd27a"),
    "buddha":    dict(deep="#14120a", glow="#c9a24a", ring="#f3e2b0", glyph="", element="lotus", parts="petal", pc="#f6e0b8"),
    "mahavir":   dict(deep="#141006", glow="#c9a24a", ring="#f3e2b0", glyph="", element="halo", parts="petal", pc="#f6e0b8"),
    "prakash":   dict(deep="#0d0d18", glow="#d8b45a", ring="#fff0c0", glyph="", element="halo", parts="star", pc="#fff3cf"),
    "grahan":    dict(deep="#020206", glow="#3a2a5a", ring="#bfb0ff", glyph="", element="eclipse", parts="star", pc="#e8e6ff"),
}


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32)


def _gradient(theme, w, h):
    th = THEMES[theme]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w * .75)) ** 2 + ((yy - h * .42) / (h * .6)) ** 2).clip(0, 1)[..., None]
    rgb = _rgb(th["glow"]) * .75 * (1 - r) ** 2.2 + _rgb(th["deep"]) * (1 - (1 - r) ** 2.2)
    return Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert("RGBA")


def _outer_ring(color, size):
    """A lace ring of small arcs and dots - the slow outer layer."""
    im = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(im)
    c = tuple(int(v) for v in _rgb(color)) + (120,)
    cx = cy = size / 2
    for k in range(36):
        a = 2 * math.pi * k / 36
        for rr, s in ((size * .46, size * .018), (size * .40, size * .010)):
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            d.ellipse((x - s, y - s, x + s, y + s), outline=c, width=max(2, size // 500))
        x0, y0 = cx + size * .43 * math.cos(a), cy + size * .43 * math.sin(a)
        x1, y1 = cx + size * .43 * math.cos(a + math.pi / 36), cy + size * .43 * math.sin(a + math.pi / 36)
        d.line((x0, y0, x1, y1), fill=c, width=max(2, size // 600))
    d.ellipse((cx - size * .485, cy - size * .485, cx + size * .485, cy + size * .485), outline=c, width=max(2, size // 400))
    return im.filter(ImageFilter.GaussianBlur(1.2))


def _glyph(text, color, size):
    if not text:
        return None
    font = ImageFont.truetype(FONT, size)
    box = font.getbbox(text)
    im = Image.new("RGBA", (box[2] - box[0] + 80, box[3] - box[1] + 80))
    ImageDraw.Draw(im).text((40 - box[0], 40 - box[1]), text, font=font, fill=tuple(int(v) for v in _rgb(color)) + (235,))
    glow = im.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", im.size)
    out.alpha_composite(glow)
    out.alpha_composite(glow)
    out.alpha_composite(im)
    return out


@lru_cache(maxsize=64)
def _disc(size, color, blur=0, alpha=255):
    """A filled circle; a blurred one gets a margin so the glow never shows a square edge.
    Cached: callers that draw on it must .copy() first."""
    pad = int(blur * 2.5)
    im = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), tuple(int(v) for v in _rgb(color)) + (0,))
    ImageDraw.Draw(im).ellipse((pad, pad, pad + size - 1, pad + size - 1), fill=tuple(int(v) for v in _rgb(color)) + (alpha,))
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def _diya(w):
    """A small clay lamp with a flame (flame drawn separately so it can flicker)."""
    h = int(w * .45)
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.pieslice((0, -h, w - 1, h - 1), 0, 180, fill=(176, 82, 32, 255))
    d.arc((0, -h, w - 1, h - 1), 0, 180, fill=(255, 196, 110, 255), width=max(2, w // 30))
    return im


@lru_cache(maxsize=256)
def _blob(r, col):
    """A soft cloud of Holi colour (cached by size and colour)."""
    pad = r
    blob = Image.new("RGBA", (r * 2 + 2 * pad, r * 2 + 2 * pad), col + (0,))
    ImageDraw.Draw(blob).ellipse((pad, pad, pad + r * 2 - 1, pad + r * 2 - 1), fill=col + (70,))
    return blob.filter(ImageFilter.GaussianBlur(max(1, r / 3)))


class Particles:
    def __init__(self, kind, color, w, h, seed=0, n=46):
        rng = np.random.default_rng(seed)
        self.kind, self.w, self.h = kind, w, h
        self.p = [(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(.5, 1.4), rng.uniform(0, 6.3),
                   rng.uniform(25, 70)) for _ in range(n)]
        base = tuple(int(v) for v in _rgb(color))
        s = 64
        if kind in ("leaf", "petal"):
            sp = Image.new("RGBA", (s, s))
            ImageDraw.Draw(sp).ellipse((s * .3, 4, s * .7, s - 4), fill=base + (220,))
            if kind == "leaf":
                ImageDraw.Draw(sp).line((s / 2, 6, s / 2, s - 6), fill=(30, 80, 30, 200), width=2)
        elif kind == "kite":
            sp = Image.new("RGBA", (s, s))
            ImageDraw.Draw(sp).polygon([(s / 2, 2), (s - 6, s / 2), (s / 2, s - 2), (6, s / 2)], fill=base + (230,))
            ImageDraw.Draw(sp).line((s / 2, 2, s / 2, s - 2), fill=(255, 255, 255, 160), width=2)
        elif kind == "colour":
            sp = None
            self.cols = [(255, 64, 160), (64, 200, 255), (255, 214, 40), (120, 255, 120), (190, 90, 255)]
        else:  # sparkle / star / ember / diya_float
            sp = _disc(28, color, blur=5).copy()
            core = _disc(10, "#ffffff")
            sp.alpha_composite(core, ((sp.width - core.width) // 2, (sp.height - core.height) // 2))
        self.sprite = sp

    def draw(self, im, t):
        for i, (x, y, v, ph, sz) in enumerate(self.p):
            if self.kind in ("leaf", "petal"):   # fall and sway
                px, py = x + 40 * math.sin(t * .8 * v + ph), (y + 60 * v * t) % (self.h + 80) - 80
            elif self.kind in ("ember", "diya_float", "sparkle"):  # rise slowly
                px, py = x + 20 * math.sin(t * .6 + ph), (y - 45 * v * t) % (self.h + 80) - 40
            elif self.kind == "kite":
                px, py = (x + 50 * v * t) % (self.w + 80) - 80, y * .5 + 30 * math.sin(t * .7 + ph)
            else:                                # twinkle in place
                px, py = x, y
            if self.kind == "colour":
                r = int(sz * (1 + .3 * math.sin(t + ph))) // 4 * 4
                blob = _blob(r, self.cols[i % len(self.cols)])
                im.alpha_composite(blob, (max(0, int(px + 30 * math.sin(t * .4 + ph)) - blob.width // 2),
                                          max(0, int((py - 20 * t * v) % self.h) - blob.height // 2)))
                continue
            sp = self.sprite
            if self.kind in ("leaf", "petal", "kite"):
                sp = sp.rotate((t * 40 * v + ph * 57) % 360, resample=Image.BILINEAR)
            if self.kind in ("star", "sparkle"):
                a = .35 + .65 * (.5 + .5 * math.sin(t * 2.2 * v + ph))
                sp = sp.copy()
                sp.putalpha(sp.getchannel("A").point(lambda q, a=a: int(q * a)))
            im.alpha_composite(sp, (int(px), int(py)))


class Background:
    """make(t) -> RGB frame of the theme's moving background, w x h (9:16 or 16:9)."""

    def __init__(self, theme, w=1080, h=1920, seed=0, art=None):
        if theme not in THEMES:
            theme = "vishnu"
        self.theme, self.w, self.h = theme, w, h
        th = THEMES[theme]
        self.base = _gradient(theme, w, h)
        big = int(max(w, h) * .95)
        # the two turning rings are rotated at half size and scaled up once per frame (4x cheaper)
        self.outer = _outer_ring(th["ring"], big).resize((big // 2,) * 2, Image.LANCZOS)
        idx = sorted(THEMES).index(theme)
        ch = r3.chakra(idx, th["ring"])
        self.inner = ch.resize((int(min(w, h) * 1.25) // 2,) * 2, Image.LANCZOS)
        self.center = (w // 2, int(h * (.42 if h > w else .5)))
        band = Image.new("L", (w + 1200, h), 0)
        ImageDraw.Draw(band).polygon([(800, 0), (960, 0), (560, h), (400, h)], fill=38)
        self.sweep = Image.new("RGBA", band.size, (255, 236, 190, 0))
        self.sweep.putalpha(band.filter(ImageFilter.GaussianBlur(60)))
        self.glyph = _glyph(th["glyph"], th["ring"], int(min(w, h) * .22))
        self.parts = Particles(th["parts"], th["pc"], w, h, seed=seed + idx)
        self.element = th["element"]
        self.art = None
        path = Path(art) if art else ASSETS / f"{theme}.jpg"
        if path.exists():
            a = Image.open(path).convert("RGBA")
            k = max(w * 1.15 / a.width, h * 1.15 / a.height)
            self.art = a.resize((int(a.width * k), int(a.height * k)), Image.LANCZOS)
            mask = Image.new("L", self.art.size, 0)
            ImageDraw.Draw(mask).ellipse((self.art.width * .08, self.art.height * .08,
                                          self.art.width * .92, self.art.height * .92), fill=210)
            self.art.putalpha(mask.filter(ImageFilter.GaussianBlur(min(self.art.size) // 10)))
        self._diya = _diya(int(min(w, h) * .11))
        self._flame = _disc(int(min(w, h) * .05), "#ffcf5a", blur=6)

    def _paste_center(self, im, layer, dy=0):
        im.alpha_composite(layer, (self.center[0] - layer.width // 2, self.center[1] - layer.height // 2 + dy))

    def _element(self, im, t):
        w, h, (cx, cy) = self.w, self.h, self.center
        m = int(min(w, h) * .30)
        if self.element in ("moon", "crescent"):
            moon = _disc(m, "#f4f1e6").copy()
            if self.element == "crescent":
                ImageDraw.Draw(moon).ellipse((m * .28, -m * .05, m * 1.2, m * .95), fill=(0, 0, 0, 0))
            halo = _disc(int(m * 1.8), "#dfe6ff", blur=40, alpha=90)
            im.alpha_composite(halo, (cx - halo.width // 2, int(h * .16) - halo.height // 2 + int(10 * math.sin(t * .5))))
            im.alpha_composite(moon, (cx - m // 2, int(h * .16) - m // 2 + int(10 * math.sin(t * .5))))
        elif self.element == "sun":
            glow = _disc(int(m * 2.2), "#ffb347", blur=60, alpha=int(110 + 40 * math.sin(t * 1.3)))
            self._paste_center(im, glow, dy=-int(h * .02))
            self._paste_center(im, _disc(int(m * .9), "#ffd35a", blur=3), dy=-int(h * .02))
        elif self.element == "eclipse":
            sun = _disc(m, "#ffe9a8", blur=2)
            corona = _disc(int(m * 1.6), "#fff1c8", blur=30, alpha=120)
            self._paste_center(im, corona)
            self._paste_center(im, sun)
            k = (t % 12) / 12                       # the shadow crosses the disc every 12 s
            shadow = _disc(int(m * 1.02), "#030308")
            im.alpha_composite(shadow, (int(cx - m * 1.6 + k * m * 3.2) - shadow.width // 2, cy - shadow.height // 2))
        elif self.element == "diyas":
            n = 7
            y = int(h * (.86 if h > w else .82))
            for i in range(n):
                x = int(w * (i + .5) / n)
                fl = self._flame.resize((self._flame.width, int(self._flame.height * (1.1 + .25 * math.sin(t * 9 + i)))))
                im.alpha_composite(fl, (x - fl.width // 2, y - fl.height - self._diya.height // 3))
                im.alpha_composite(self._diya, (x - self._diya.width // 2, y - self._diya.height // 2))
        elif self.element == "lotus":
            lotus = r3._lotus(int(min(w, h) * .42))
            self._paste_center(im, lotus, dy=int(h * (.20 if h > w else .18)))
        elif self.element == "waves":
            band = Image.new("RGBA", (w, int(h * .2)))
            d = ImageDraw.Draw(band)
            for k in range(4):
                pts = [(x, band.height * (.3 + .15 * k) + 14 * math.sin(x / 70 + t * (1 + k * .3) + k))
                       for x in range(0, w + 20, 20)]
                d.line(pts, fill=(184, 240, 255, 110 - 20 * k), width=4)
            im.alpha_composite(band, (0, int(h * .78)))
        elif self.element == "feather":
            eye = _disc(int(m * .5), "#1a3fa8").copy()
            eye.alpha_composite(_disc(int(m * .3), "#22c3b0"), (int(m * .1), int(m * .1)))
            ring = _disc(int(m * .7), "#d7b13a", blur=8, alpha=160)
            self._paste_center(im, ring)
            self._paste_center(im, eye)
        else:  # halo
            halo = _disc(int(m * 1.7), THEMES[self.theme]["ring"], blur=50, alpha=int(70 + 30 * math.sin(t * 1.1)))
            self._paste_center(im, halo)

    def make(self, t):
        im = self.base.copy()
        half = Image.new("RGBA", (self.w // 2, self.h // 2))
        cx, cy = self.center[0] // 2, self.center[1] // 2
        for layer, deg in ((self.outer, -2.2 * t), (self.inner, r3.CHAKRA_SPEED * t)):
            turned = layer.rotate(deg, resample=Image.BILINEAR)
            half.alpha_composite(turned, (max(0, cx - turned.width // 2), max(0, cy - turned.height // 2)),
                                 (max(0, turned.width // 2 - cx), max(0, turned.height // 2 - cy)))
        im.alpha_composite(half.resize((self.w, self.h), Image.BILINEAR))
        self._element(im, t)
        if self.art is not None:
            z = 1 + .04 * math.sin(t / 6)
            a = self.art.resize((int(self.art.width * z), int(self.art.height * z)), Image.BILINEAR)
            im.alpha_composite(a, ((self.w - a.width) // 2 + int(14 * math.sin(t / 5)), (self.h - a.height) // 2))
        if self.glyph is not None and self.art is None and self.element not in ("eclipse",):
            g = self.glyph
            s = 1 + .04 * math.sin(t * 1.4)
            g = g.resize((int(g.width * s), int(g.height * s)), Image.BILINEAR)
            self._paste_center(im, g)
        self.parts.draw(im, t)
        sweep = (t % 9) / 9                       # a soft light band crosses every 9 s
        x = int(-self.w * .5 + sweep * self.w * 2)  # where the band's top edge is on screen
        src_x = 800 - x                           # the band image has it at x=800
        if 0 <= src_x <= self.sweep.width - self.w:
            im.alpha_composite(self.sweep, (0, 0), (src_x, 0, src_x + self.w, self.h))
        elif src_x < 0 and -src_x < self.w:
            im.alpha_composite(self.sweep, (-src_x, 0), (0, 0, self.w + src_x, self.h))
        return im.convert("RGB")


def render(theme, seconds, dst, w=1080, h=1920, fps=FPS, art=None):
    """A silent mp4 of the moving background (preview, tests, or a base layer)."""
    bg = Background(theme, w, h, art=art)
    frames = int(seconds * fps)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-frames:v", str(frames),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", str(dst)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            proc.stdin.write(bg.make(i / fps).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"ffmpeg failed while rendering {dst}")
    return dst


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("theme")
    ap.add_argument("--seconds", type=float, default=6)
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--out", default="bg.mp4")
    a = ap.parse_args()
    render(a.theme, a.seconds, a.out, *((1920, 1080) if a.wide else (1080, 1920)))
