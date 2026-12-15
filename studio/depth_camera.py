"""Owner: "camera ka angle bhi theek ho, movement achhe se kare, realistic cinematic lage" — a real-looking camera
on a still picture: a depth map (Depth Anything V2 Small, Apache-2.0, run on the CPU with onnxruntime) tells what
is near and what is far, and every frame is warped so near things move more than far things (parallax), as with
a real camera dolly, track, crane or orbit. If the model or its runtime is not there, available() is False and
the callers keep their plain zoom-and-pan camera: a video never stops because of this.

Model: https://huggingface.co/onnx-community/depth-anything-v2-small (licence apache-2.0, checked 12 Dec 2026).
Only the Small model is Apache-2.0; the Base/Large ones are non-commercial and are never used here."""
import hashlib
import math
import os
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

MODEL_URL = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"
CACHE = Path(os.environ.get("DEPTH_CACHE", Path.home() / ".cache" / "sanatan-depth"))
SIDE = 518                      # the model's input size (a multiple of its 14 px patches)
MEAN, STD = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)
_SESSION = {}

# A camera shot: each value goes from the first number to the second over the shot, smoothly.
#   zoom: overall scale; dolly: extra scale for near things (a push-in feels 3D); x, y: where the camera looks,
#   in parts of the frame; px, py: parallax, how far near things slide against far ones (parts of the frame).
SHOTS = {
    "dolly-in":   dict(zoom=(1.06, 1.16), dolly=(0.0, 0.07), x=(0, 0), y=(0, -.01), px=(0, 0), py=(0, 0)),
    "dolly-out":  dict(zoom=(1.16, 1.06), dolly=(0.07, 0.0), x=(0, 0), y=(-.01, 0), px=(0, 0), py=(0, 0)),
    "truck-left": dict(zoom=(1.12, 1.12), dolly=(0.02, 0.02), x=(.025, -.025), y=(0, 0), px=(-.022, .022), py=(0, 0)),
    "truck-right": dict(zoom=(1.12, 1.12), dolly=(0.02, 0.02), x=(-.025, .025), y=(0, 0), px=(.022, -.022), py=(0, 0)),
    "crane-up":   dict(zoom=(1.12, 1.14), dolly=(0.02, 0.03), x=(0, 0), y=(.025, -.025), px=(0, 0), py=(.02, -.02)),
    "crane-down": dict(zoom=(1.14, 1.12), dolly=(0.03, 0.02), x=(0, 0), y=(-.025, .025), px=(0, 0), py=(-.02, .02)),
    "orbit":      dict(zoom=(1.12, 1.15), dolly=(0.02, 0.04), x=(.02, -.02), y=(0, 0), px=(.03, -.03), py=(.004, -.004)),
    "push-face":  dict(zoom=(1.08, 1.26), dolly=(0.0, 0.06), x=(0, 0), y=(0, -.06), px=(0, 0), py=(0, .01)),
    # owner (15 Dec): "3d photo par cinematic zoom, camera rotate" — the camera also turns (roll, in degrees);
    # the zoom always covers the corners a turn would show
    "roll-in":    dict(zoom=(1.12, 1.24), dolly=(0.0, 0.06), x=(0, 0), y=(0, -.01), px=(0, 0), py=(0, 0), roll=(-2.0, 1.5)),
    "orbit-roll": dict(zoom=(1.16, 1.18), dolly=(0.02, 0.04), x=(.02, -.02), y=(0, 0), px=(.03, -.03), py=(.004, -.004),
                       roll=(1.8, -1.8)),
    "spiral-out": dict(zoom=(1.26, 1.12), dolly=(0.06, 0.0), x=(0, 0), y=(-.01, 0), px=(0, 0), py=(0, 0), roll=(2.0, 0.0)),
}
ORDER = ("dolly-in", "truck-left", "roll-in", "crane-up", "orbit", "push-face", "orbit-roll", "truck-right",
         "dolly-out", "spiral-out", "crane-down")


def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)        # slow start, slow stop: no jerk at the ends of a shot


def spare_cores():
    """All cores but one: the GitHub runner's own agent needs one free, or the run is lost ("lost communication")."""
    return max(1, (os.cpu_count() or 2) - 1)


def _session():
    if "s" not in _SESSION:
        _SESSION["s"] = None
        try:
            import onnxruntime as ort
            CACHE.mkdir(parents=True, exist_ok=True)
            model = CACHE / "depth-anything-v2-small.onnx"
            if not model.exists() or model.stat().st_size < 10_000_000:
                tmp = model.with_suffix(".part")
                urllib.request.urlretrieve(MODEL_URL, tmp)
                tmp.replace(model)
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = spare_cores()
            _SESSION["s"] = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
        except Exception as exc:  # noqa: BLE001 — no depth camera: the plain camera is used
            print(f"Depth camera not available ({type(exc).__name__}); plain camera moves", flush=True)
    return _SESSION["s"]


def available():
    if os.environ.get("DEPTH_CAMERA", "").lower() in ("0", "off", "no"):
        return False
    try:
        import cv2
        cv2.setNumThreads(spare_cores())          # OpenCV's remap would otherwise take every core
    except Exception:  # noqa: BLE001
        return False
    return _session() is not None


def depth(img):
    """Depth of an RGB picture as float32 HxW in [0, 1], 1 = nearest; softened so edges stretch, never tear.
    Cached on disk by the picture's content."""
    import cv2
    rgb = np.asarray(img.convert("RGB"))
    key = hashlib.sha1(rgb.tobytes()[::97] + bytes(str(rgb.shape), "ascii")).hexdigest()[:16]
    cached = CACHE / f"{key}.npy"
    if cached.exists():
        return np.load(cached)
    x = cv2.resize(rgb, (SIDE, SIDE), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None]
    s = _session()
    out = s.run(None, {s.get_inputs()[0].name: x})[0].reshape(SIDE, SIDE)   # relative inverse depth: big = near
    lo, hi = np.percentile(out, 2), np.percentile(out, 98)
    d = np.clip((out - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)
    d = cv2.resize(d, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_CUBIC)
    k = max(3, int(min(rgb.shape[:2]) * 0.012) | 1)
    d = cv2.GaussianBlur(d, (k, k), 0)
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        np.save(cached, d)
    except OSError:
        pass
    return d


class Shot:
    """One camera shot on one picture: frame(u) for u in [0, 1] gives the picture (size w×h) as the camera sees it.
    depth_map: from depth(); without one the shot is a plain 2D move (same framing, no parallax)."""

    def __init__(self, img, size, shot="dolly-in", depth_map=None):
        import cv2
        self.cv2 = cv2
        self.w, self.h = size
        self.p = SHOTS[shot] if isinstance(shot, str) else shot
        src = img.convert("RGB")
        sw, sh = src.size
        cover = max(self.w / sw, self.h / sh)           # the picture fills the frame (no empty edge)
        self.scale = cover
        self.src = np.asarray(src)
        self.d = depth_map if depth_map is not None else np.full((sh, sw), .5, np.float32)
        self.focus = float(np.percentile(self.d, 40))   # the middle distance stays still; nearer moves more
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.ox, self.oy = xx - self.w / 2, yy - self.h / 2
        self.cx, self.cy = sw / 2, sh / 2

    def _at(self, key, u):
        a, b = self.p[key]
        return a + (b - a) * u

    def frame(self, u):
        cv2 = self.cv2
        u = _ease(u)
        zoom, dolly = self._at("zoom", u), self._at("dolly", u)
        lx, ly = self._at("x", u) * self.w, self._at("y", u) * self.h
        px, py = self._at("px", u) * self.w, self._at("py", u) * self.h
        s = self.scale * zoom
        ox, oy = self.ox, self.oy
        if "roll" in self.p:                           # the camera turns about the frame's centre
            r = math.radians(self._at("roll", u))
            ox, oy = math.cos(r) * self.ox + math.sin(r) * self.oy, -math.sin(r) * self.ox + math.cos(r) * self.oy
        # where each output pixel comes from, before parallax
        bx = self.cx + (ox - lx) / s
        by = self.cy + (oy - ly) / s
        for _ in range(2):          # look the depth up where the pixel really comes from (twice is enough)
            dd = cv2.remap(self.d, bx.astype(np.float32), by.astype(np.float32), cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_REFLECT) - self.focus
            g = 1 + dolly * dd * 2                     # near things grow more on a push-in
            mx = self.cx + ((ox - lx) / (s * g)) - px * dd * 2 / s
            my = self.cy + ((oy - ly) / (s * g)) - py * dd * 2 / s
            bx, by = mx, my
        self._maps = (mx.astype(np.float32), my.astype(np.float32))
        out = cv2.remap(self.src, self._maps[0], self._maps[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return Image.fromarray(out)


class FocusShot(Shot):
    """A shot with a camera focus pull (owner, 15 Dec: "realistic screen, photo ke saath camera ka focus"): the plane
    in focus moves from one depth to another over the shot (near → far or far → near, from the depth map), and
    whatever is away from it is softly out of focus, as with a real lens. Needs a real depth map."""

    def __init__(self, img, size, shot="dolly-in", depth_map=None, focus=(0.85, 0.35), blur=0.012):
        super().__init__(img, size, shot, depth_map)
        k = max(3, int(min(self.src.shape[:2]) * blur) | 1)
        self.soft = self.cv2.GaussianBlur(self.src, (k, k), 0)
        self.pull = focus

    def frame(self, u):
        cv2 = self.cv2
        sharp = np.asarray(super().frame(u), dtype=np.float32)
        mx, my = self._maps
        soft = cv2.remap(self.soft, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        d = cv2.remap(self.d, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        a, b = self.pull
        plane = a + (b - a) * _ease(u)
        amount = np.clip((np.abs(d - plane) - 0.08) * 2.2, 0, 1)[..., None]   # a depth of field, not a blur filter
        return Image.fromarray((sharp * (1 - amount) + soft * amount).astype(np.uint8))


def shot_for(index, day=0):
    """A different camera shot for each picture, and a different order each day."""
    return ORDER[(index + day) % len(ORDER)]


_GRADE = {}


def grade(img, strength=1.0, seed=0, letterbox=False):
    """A light cinematic finish: warm film colour, gentle contrast, soft vignette, fine grain, optional 2.39:1 bars
    (16:9 story videos only; Shorts never, their text needs the room)."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32) * (1 / 255.0)
    h, w = a.shape[:2]
    key = (w, h, strength)
    if key not in _GRADE:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        vig = (1 - 0.22 * strength * np.clip(r - .55, 0, 1) ** 1.5)[..., None]
        warm = (1 + (np.array([1.035, 1.0, 0.95], np.float32) - 1) * strength)
        grain = np.random.default_rng(7).normal(0, 0.012 * strength, (4, h, w, 1)).astype(np.float32)
        _GRADE[key] = (vig * warm, grain)
    tone, grain = _GRADE[key]
    a = a + (a - a * a) * (0.36 * strength) * (a - .5)          # soft S-curve
    a = a * tone + grain[seed % len(grain)]
    out = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    if letterbox:
        bar = int(round((h - w / 2.39) / 2))
        if bar > 0:
            out[:bar] = 0
            out[-bar:] = 0
    return Image.fromarray(out)


def sample(picture, out_mp4, size=(1920, 1080), seconds=7.0, shots=("dolly-in", "orbit", "push-face"), fps=30):
    """A short silent check video: one picture, several depth shots one after another, graded."""
    import subprocess
    img = Image.open(picture)
    dm = depth(img) if available() else None
    per = seconds / len(shots)
    n = int(round(per * fps))
    proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "fast",
                             "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4)], stdin=subprocess.PIPE)
    k = 0
    for name in shots:
        sh = Shot(img, size, name, dm)
        for i in range(n):
            proc.stdin.write(grade(sh.frame(i / max(n - 1, 1)), seed=k, letterbox=size[0] > size[1]).tobytes())
            k += 1
    proc.stdin.close()
    proc.wait()
    return dm is not None


if __name__ == "__main__":
    print("depth:", sample(sys.argv[1], sys.argv[2]))
