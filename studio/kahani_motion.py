"""Kahani scenes that move (owner: "thoda realistic chale… logon ka attraction ho"), on the CPU, no Kaggle.

Each still (Cloudflare FLUX) gets a depth map (Depth Anything V2 Small, ONNX, Apache-2.0; or an estimated one
when the model is not there). A frame then moves the camera through the picture: near pixels shift and grow more
than far ones (a "3D photo"), the near subject breathes and sways a little, and the scene's own atmosphere
(diya sparks, snow, rain, smoke, petals) drifts over it. Every frame is a pure function of its time.
"""
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
MARGIN = 1.14            # the picture is a little larger than the frame, so the camera has room to move
MODEL = os.environ.get("KAHANI_DEPTH_MODEL", str(Path.home() / ".cache" / "kahani" / "depth-anything-v2-small.onnx"))
LAST_DEPTH = None        # "depth-anything-v2-small" or "estimated" (for quality.json)


# ---------- picture and depth ----------

def cover(im, w, h):
    """Scale to fill w×h and crop the centre."""
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def estimated_depth(h, w):
    """Without the model: the lower and central part of a portrait scene is usually nearer."""
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    d = 0.25 + 0.55 * y ** 1.4 + 0.2 * np.exp(-(x ** 2) / 0.18) * np.exp(-((y - .62) ** 2) / 0.08)
    return np.clip(d, 0, 1).astype(np.float32)


_SESSION = None


def _session():
    global _SESSION
    if _SESSION is None:
        import onnxruntime as ort
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = int(os.environ.get("OMP_NUM_THREADS", "2"))
        _SESSION = ort.InferenceSession(MODEL, opts, providers=["CPUExecutionProvider"])
    return _SESSION


def model_depth(im):
    """Relative depth from Depth Anything V2 Small, 1 = nearest, smoothed so the warp never tears."""
    s = _session()
    side = 518                                     # a multiple of the model's 14-pixel patches
    x = np.asarray(im.convert("RGB").resize((side, side), Image.BICUBIC), dtype=np.float32) / 255.0
    x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    out = np.squeeze(s.run(None, {s.get_inputs()[0].name: x})[0]).astype(np.float32)
    lo, hi = np.percentile(out, 2), np.percentile(out, 98)
    d = np.clip((out - lo) / max(hi - lo, 1e-6), 0, 1)
    return np.asarray(Image.fromarray((d * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC)
                      .filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) / 255.0


def depth(im):
    global LAST_DEPTH
    if Path(MODEL).exists():
        try:
            d = model_depth(im)
            LAST_DEPTH = "depth-anything-v2-small"
            return d
        except Exception as exc:  # noqa: BLE001
            print(f"Depth model failed ({str(exc)[:120]}); using estimated depth", flush=True)
    LAST_DEPTH = "estimated"
    return estimated_depth(im.height, im.width)


# ---------- the moving camera ----------

def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


STRENGTH = 1.0           # camera movement; the episode and its samples move more (owner: "camera movement")
CLOSE = (1.10, 1.18)     # the "closer" shot: a gentle push towards the character, never a tight face (owner)
CAMERAS = ("in", "right", "out", "left", "up")   # the writer's choices; "close" (a face close-up) is set by code
EXTRA = ("orbit", "crane")   # code-only shots for long scenes (owner: "camera ka angle bhi theek ho")


class Scene:
    """One still and its depth; frame(u, t) is the picture at progress u (0..1) of the scene and clock time t."""

    def __init__(self, path, camera="in", w=W, h=H):
        self.w, self.h = w, h
        self.cw, self.ch = round(w * MARGIN), round(h * MARGIN)
        pic = cover(Image.open(path), self.cw, self.ch)
        self.src8 = np.ascontiguousarray(np.asarray(pic, dtype=np.uint8))
        self.src = self.src8.astype(np.float32)
        self.d = depth(pic)
        self.camera = camera if camera in CAMERAS + EXTRA + ("close",) else "in"
        ox, oy = (self.cw - w) / 2, (self.ch - h) / 2
        # depth where each output pixel starts (the warp is small, so this is close enough)
        self.dd = self.d[int(oy):int(oy) + h, int(ox):int(ox) + w]
        self.ox, self.oy = ox, oy
        self.fx = self.fy = 0.0
        self.mouth = mouth_box(self.src8) if camera == "close" else None   # (x, y, half width, height) in the picture
        if self.camera == "close" and LAST_DEPTH == "estimated":   # no subject known: the upper middle
            self.fy = -0.12 * h
        elif self.camera == "close":                # aim at the head of the nearest subject
            thr = np.percentile(self.d, 85)
            mask = self.d >= thr
            if mask.mean() > .3:                    # a flat background: only what is nearer than it
                mask = self.d > thr
            ys, xs = np.nonzero(mask)
            if len(xs):
                hx, hy = float(np.median(xs)), float(np.percentile(ys, 35))   # the upper body, whole figure kept
                hw, hh = w / 2 / CLOSE[0], h / 2 / CLOSE[0]
                self.fx = min(max(hx, hw), self.cw - hw) - (ox + w / 2)
                self.fy = min(max(hy, hh), self.ch - hh) - (oy + h / 2)

    def frame(self, u, t, mouth=0.0):
        """Float32 RGB frame. The displacement is smooth, so it is worked out on a quarter-size grid and scaled up;
        OpenCV's remap then samples the picture (numpy does it when OpenCV is missing)."""
        e, w, h = ease(u), self.w, self.h
        zoom, px, py = 1.0, 0.0, 0.0
        if self.camera == "in":
            zoom = 1.0 + 0.07 * STRENGTH * e
        elif self.camera == "out":
            zoom = 1.0 + 0.07 * STRENGTH * (1 - e)
        elif self.camera in ("left", "right"):
            px = (1 if self.camera == "right" else -1) * (e - .5) * 90 * STRENGTH
            zoom = 1.0 + 0.04 * STRENGTH
        elif self.camera == "close":   # a slow push in on the face
            zoom = CLOSE[0] + (CLOSE[1] - CLOSE[0]) * e
        elif self.camera == "orbit":   # the camera circles a little: it looks one way while near things slide the other
            px = (e - .5) * 80 * STRENGTH
            zoom = 1.0 + 0.05 * STRENGTH * (0.5 + 0.5 * e)
        elif self.camera == "crane":   # the camera lowers: near things rise more than far ones
            py = -(e - .5) * 100 * STRENGTH
            zoom = 1.0 + 0.05 * STRENGTH
        else:  # up: the camera rises
            py = (e - .5) * 110 * STRENGTH
            zoom = 1.0 + 0.04 * STRENGTH
        g = self._grid()
        xx, yy, dd, near = g["xx"], g["yy"], g["dd"], g["near"]
        cx, cy = w / 2, h / 2
        # near pixels grow and move more than far ones: the parallax that makes depth
        z = 1.0 + (zoom - 1.0) * (0.45 + 1.1 * dd)
        if self.camera == "orbit":     # far things drift with the look, near things against it
            sx = cx + self.fx + (xx - cx) / z + self.ox + px * (0.35 - 1.1 * dd)
        else:
            sx = cx + self.fx + (xx - cx) / z + self.ox - px * (0.25 + 1.2 * dd)
        sy = cy + self.fy + (yy - cy) / z + self.oy - py * (0.25 + 1.2 * dd)
        # the subject breathes (rises a little) and sways (more at the top than at the feet)
        sy -= near * 3.5 * math.sin(2 * math.pi * t / 3.4) * (1 - yy / h)
        sx -= near * 3.0 * math.sin(2 * math.pi * t / 4.6 + 1.0) * (1 - yy / h)
        try:
            import cv2
        except ImportError:
            cv2 = None
        if g["step"] != 1:
            sx, sy = ((cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR) if cv2 is not None
                       else _up(a, w, h)) for a in (sx, sy))
        dark = None
        if mouth > 0.02 and self.mouth is not None:
            sy, dark = self._speak(sx.astype(np.float32), sy.astype(np.float32), mouth)
        if cv2 is None:
            out = _bilinear(self.src, sx, sy)
        else:
            out = cv2.remap(self.src8, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        if dark is not None:
            y0, y1, x0, x1, m = dark
            out[y0:y1, x0:x1] *= (1 - m)[..., None]
        return out

    def _speak(self, sx, sy, amount):
        """Light lip-sync: the jaw below the lips drops with the voice's loudness and the gap between the lips
        darkens. Worked out in picture coordinates, so it follows every camera move."""
        mx, my, mw, mh = self.mouth
        drop = amount * 0.55 * mh                           # at most about 6% of the face height
        # only output pixels whose picture position is near the mouth
        near = (np.abs(sx - mx) < mw * 1.6) & (sy > my - mh) & (sy < my + 3.2 * mh)
        ys, xs = np.nonzero(near)
        if not len(xs):
            return sy, None
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        px, py = sx[y0:y1, x0:x1], sy[y0:y1, x0:x1]
        across = np.exp(-((px - mx) / (0.75 * mw)) ** 2)
        below = np.clip((py - my) / (0.35 * mh), 0, 1) * np.clip(1 - (py - my) / (3.0 * mh), 0, 1)
        sy = sy.copy()
        sy[y0:y1, x0:x1] = py - drop * across * np.minimum(below * 1.6, 1.0)
        gap = np.exp(-((px - mx) / (0.55 * mw)) ** 2 - ((py - my - drop * .45) / (max(drop, 1.0) * .55)) ** 2)
        return sy, (y0, y1, x0, x1, (0.45 * amount * gap).astype(np.float32))

    def _grid(self):
        if not hasattr(self, "_g"):
            step = 4 if self.w >= 400 else 1
            gw, gh = self.w // step, self.h // step
            yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
            xx, yy = xx * self.w / gw, yy * self.h / gh
            dd = np.asarray(Image.fromarray((self.dd * 255).astype(np.uint8)).resize((gw, gh), Image.BILINEAR),
                            dtype=np.float32) / 255.0
            self._g = dict(step=step, xx=xx, yy=yy, dd=dd, near=np.clip((dd - .62) / .3, 0, 1))
        return self._g


def mouth_box(rgb):
    """The lips of the largest frontal face, or None (a side view, a lion's face, a back view: then there is no
    lip-sync and the scene stays as it is). OpenCV's bundled Haar detectors: the face, then two eyes in its upper
    half (so it is really frontal) and the mouth in its lower part."""
    try:
        import cv2
    except ImportError:
        return None
    gray = cv2.cvtColor(cv2.resize(rgb, (rgb.shape[1] // 2, rgb.shape[0] // 2)), cv2.COLOR_RGB2GRAY)
    cascade = lambda name: cv2.CascadeClassifier(cv2.data.haarcascades + name)   # noqa: E731
    faces = cascade("haarcascade_frontalface_default.xml").detectMultiScale(gray, 1.1, 6, minSize=(36, 36))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    eyes = cascade("haarcascade_eye.xml").detectMultiScale(gray[y:y + h // 2, x:x + w], 1.1, 5, minSize=(w // 10, w // 10))
    if len(eyes) < 2:
        return None
    top = y + int(h * .55)
    lips = cascade("haarcascade_smile.xml").detectMultiScale(gray[top:y + h, x:x + w], 1.15, 12,
                                                              minSize=(w // 5, h // 12))
    if len(lips) == 0:
        return None
    lx, ly, lw, lh = max(lips, key=lambda f: f[2] * f[3])
    cx, cy = 2 * (x + lx + lw / 2), 2 * (top + ly + lh / 2)
    return (cx, cy, 2 * w * 0.22, 2 * h * 0.11)


def _up(a, w, h):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.BILINEAR), dtype=np.float32)


def _bilinear(src, sx, sy):
    h, w = src.shape[:2]
    sx = np.clip(sx, 0, w - 1.001)
    sy = np.clip(sy, 0, h - 1.001)
    x0, y0 = sx.astype(np.int32), sy.astype(np.int32)
    fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
    a, b = src[y0, x0], src[y0, x0 + 1]
    c, d = src[y0 + 1, x0], src[y0 + 1, x0 + 1]
    top = a + (b - a) * fx
    out = top + ((c + (d - c) * fx) - top) * fy
    return out


# ---------- atmosphere ----------

EFFECTS = ("diya", "snow", "rain", "smoke", "petals", "fire", "lightning", "dust", "none")


class Atmosphere:
    """The scene's weather or light, drawn over the picture: a pure function of the clock time."""

    def __init__(self, kind, w=W, h=H, seed=0):
        rng = np.random.default_rng(seed)
        self.kind = kind if kind in EFFECTS else "none"
        self.w, self.h = w, h
        n = {"snow": 90, "rain": 120, "diya": 40, "petals": 26, "smoke": 7, "fire": 90, "lightning": 60, "dust": 70}.get(self.kind, 0)
        self.seed = seed
        self.p = rng.uniform(0, 1, (n, 4)).astype(np.float32)

    def tint(self, rgb, t):
        """A diya scene flickers warmly; snow and rain are a little cooler."""
        if self.kind == "diya":
            f = 1.0 + 0.035 * math.sin(t * 9.1) * math.sin(t * 3.7 + 1.3)
            return np.clip(rgb * np.array([f * 1.03, f, f * .95], np.float32), 0, 255)
        if self.kind in ("snow", "rain"):
            return rgb * np.array([.96, .98, 1.04], np.float32)
        if self.kind == "fire":
            f = 1.0 + 0.05 * math.sin(t * 11.3) * math.sin(t * 4.1 + .7)
            return np.clip(rgb * np.array([f * 1.06, f * .98, f * .88], np.float32), 0, 255)
        if self.kind == "lightning":
            a = self.flash(t)
            cool = rgb * np.array([.9, .93, 1.05], np.float32)
            return np.clip(cool + a * (255 - cool) * .55, 0, 255) if a > 0 else cool
        return rgb

    def flash(self, t):
        """Lightning: a double flash about every 3.7 s (strength 0..1)."""
        k = (t + self.seed * .37) % 3.7
        return max(0.0, 1 - abs(k - .10) / .08) + .6 * max(0.0, 1 - abs(k - .32) / .06)

    def draw(self, im, t):
        if self.kind == "none":
            return im
        if self.kind == "smoke":                          # soft and large: drawn small, blurred, scaled up
            small = Image.new("RGBA", (self.w // 4, self.h // 4))
            d = ImageDraw.Draw(small)
            for x, y, v, ph in self.p:
                px = (x * self.w + 60 * math.sin(t * .25 + ph * 6)) / 4
                py = (self.h * (.55 + .4 * y) - ((18 + 14 * v) * t) % (self.h * .5)) / 4
                r = (120 + 140 * v) / 4
                d.ellipse((px - r, py - r, px + r, py + r), fill=(235, 235, 240, 30))
            im.alpha_composite(small.filter(ImageFilter.GaussianBlur(10)).resize(im.size, Image.BILINEAR))
            return im
        layer = Image.new("RGBA", im.size)
        d = ImageDraw.Draw(layer)
        w, h = self.w, self.h
        for x, y, v, ph in self.p:
            if self.kind == "snow":
                px = (x * w + 30 * math.sin(t * (.6 + v) + ph * 6)) % w
                py = (y * h + (60 + 90 * v) * t) % h
                r = 2 + 4 * v
                d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 255, 255, int(150 + 90 * v)))
            elif self.kind == "rain":
                px = (x * w + 120 * t) % w
                py = (y * h + (900 + 500 * v) * t) % h
                d.line((px, py, px - 8, py + 34 + 20 * v), fill=(210, 225, 255, 110), width=2)
            elif self.kind == "diya":
                px = x * w + 25 * math.sin(t * .7 + ph * 6)
                py = h - ((y * h + (40 + 60 * v) * t) % (h * .8))
                r = 2 + 3 * v
                a = int(120 + 120 * (.5 + .5 * math.sin(t * 3 + ph * 6)))
                d.ellipse((px - r * 2.5, py - r * 2.5, px + r * 2.5, py + r * 2.5), fill=(255, 150, 40, a // 4))
                d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 214, 120, a))
            elif self.kind == "fire":                  # embers rising fast from below
                px = x * w + 40 * math.sin(t * 1.3 + ph * 6)
                py = h - ((y * h + (160 + 220 * v) * t) % (h * .95))
                r = 2 + 4 * v
                a = int(140 + 110 * (.5 + .5 * math.sin(t * 6 + ph * 6)))
                d.ellipse((px - r * 2.2, py - r * 2.2, px + r * 2.2, py + r * 2.2), fill=(255, 90, 20, a // 4))
                d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 190, 80, a))
            elif self.kind == "dust":
                px = (x * w + (35 + 40 * v) * t + 30 * math.sin(t * .5 + ph * 6)) % w
                py = (y * h + 15 * math.sin(t * .4 + ph * 6)) % h
                r = 1.5 + 3 * v
                d.ellipse((px - r, py - r, px + r, py + r), fill=(225, 195, 150, int(70 + 80 * v)))
            elif self.kind == "lightning":                 # a storm: rain, and a bolt during each flash
                px = (x * w + 160 * t) % w
                py = (y * h + (1000 + 500 * v) * t) % h
                d.line((px, py, px - 10, py + 38 + 20 * v), fill=(215, 225, 255, 100), width=2)
            elif self.kind == "petals":
                px = (x * w + 50 * math.sin(t * .8 * (v + .5) + ph * 6)) % w
                py = (y * h + (70 + 60 * v) * t) % h
                a = t * 1.5 * (v + .3) + ph * 6
                dx, dy = 12 * math.cos(a), 6 * math.sin(a)
                d.ellipse((px - abs(dx) - 4, py - abs(dy) - 3, px + abs(dx) + 4, py + abs(dy) + 3), fill=(255, 120, 150, 210))
            elif self.kind == "smoke":
                px = x * w + 60 * math.sin(t * .25 + ph * 6)
                py = h * (.55 + .4 * y) - ((18 + 14 * v) * t) % (h * .5)
                r = 120 + 140 * v
                d.ellipse((px - r, py - r, px + r, py + r), fill=(235, 235, 240, 26))
        if self.kind == "lightning" and self.flash(t) > .3:
            rng = np.random.default_rng(int((t + self.seed * .37) // 3.7) + self.seed)
            bx, by = rng.uniform(.15, .85) * w, 0.0
            for _ in range(9):                            # a jagged bolt down the sky
                nx, ny = bx + rng.uniform(-70, 70), by + rng.uniform(40, 95)
                d.line((bx, by, nx, ny), fill=(235, 240, 255, 230), width=5)
                bx, by = nx, ny
        im.alpha_composite(layer)
        return im
