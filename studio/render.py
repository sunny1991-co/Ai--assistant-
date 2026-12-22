"""Khoj ki Duniya renderer: big cinematic picture + Khoji (always facing the picture) who enters, moves between
sides, speaks with lip-sync and shows moods. Makes the long video (1280x720) and the Short (1080x1920)."""
from PIL import ImageOps
import glob, math, os, random, subprocess, sys, tempfile, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "khoji"))
import rig  # noqa: E402

FPS, R = 24, 24000
ease = lambda t: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
cl = lambda t: max(0.0, min(1.0, t))

# ---------------- fonts (Devanagari + Latin, shaped with Raqm) ----------------
def _find(names):
    for d in [os.environ.get("KHOJ_FONT_DIR", ""), "/usr/share/fonts", os.path.expanduser("~/.fonts"), "/data/data/com.termux/files/usr/share/fonts"]:
        if not d or not os.path.isdir(d):
            continue
        for n in names:
            hits = glob.glob(os.path.join(d, "**", n), recursive=True)
            if hits:
                return hits[0]
    return None

FONT_H = _find(["NotoSansDevanagari-Bold.ttf", "NotoSansDevanagari-Bold.otf", "NotoSansDevanagari*wght*.ttf", "noto-sans-devanagari-devanagari-700-normal.woff"])
FONT_L = _find(["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "noto-sans-devanagari-latin-700-normal.woff"]) or FONT_H
# maths signs and arrows (− √ ≈ ≤ ≥ → ∠ ...) are not in Noto Sans: they were dropped, so "लाभ = विक्रय मूल्य −
# क्रय मूल्य" showed without its minus. DejaVu has them.
FONT_M = _find(["DejaVuSans-Bold.ttf"])
_fc = {}

def F(kind, n):
    if (kind, n) not in _fc:
        path = FONT_H if kind == "h" else FONT_M if kind == "m" else FONT_L
        if not path:
            raise RuntimeError("Hindi font not found: install fonts-noto-core (or set KHOJ_FONT_DIR).")
        f = ImageFont.truetype(path, n, layout_engine=ImageFont.Layout.RAQM)
        if "wght" in os.path.basename(path):
            try:
                f.set_variation_by_axes([700])
            except Exception:
                pass
        _fc[(kind, n)] = f
    return _fc[(kind, n)]

def runs(t):
    out, cur, ck = [], "", None
    for ch in t:
        o = ord(ch)
        if 0x2190 <= o <= 0x22FF and FONT_M:      # arrows and maths signs: the DejaVu font
            k = "m"
        elif o >= 0x2190 or 0xFE00 <= o <= 0xFE0F:  # emoji and symbols the fonts do not have
            continue
        else:
            k = "h" if ("ऀ" <= ch <= "ॿ" or ch in "‌‍") else ("h" if ch == " " and ck == "h" else "l")
        if ck is None or k == ck:
            cur += ch; ck = k
        else:
            out.append((ck, cur)); cur = ch; ck = k
    if cur:
        out.append((ck, cur))
    return out

def tw(d, t, n):
    return sum(d.textlength(r, font=F(k, n)) for k, r in runs(t))

def tdraw(d, x, y, t, n, fill, stroke=0, sfill=(0, 0, 0)):
    for k, r in runs(t):
        dy = F("l", n).getmetrics()[0] - F("m", n).getmetrics()[0] if k == "m" else 0   # same baseline as the text
        d.text((x, y + dy), r, font=F(k, n), fill=fill, stroke_width=stroke, stroke_fill=sfill)
        x += d.textlength(r, font=F(k, n))

def wrap(d, t, n, width):
    lines, cur = [], ""
    for w in t.split():
        test = (cur + " " + w).strip()
        if tw(d, test, n) <= width or not cur:
            cur = test
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

# ---------------- layouts ----------------
LAYOUTS = {
    "long": dict(W=1280, H=720, PW=896, PH=504, PY=40, K=0.72, SUB=30, SUBW=860, BADGE=40, TAG=24, MOVE_EVERY=5),
    # Short: wide scene above Khoji, with captions below the character.
    "short": dict(W=1080, H=1920, PW=1024, PH=576, PY=280, K=1.09, SUB=50, SUBW=1000, BADGE=58, TAG=36, MOVE_EVERY=4),
}
# Owner (15 Dec): "Khoji hta do aur screen badi kar do" — no cartoon; the picture fills the screen.
KHOJI = False
BIG = {
    "long": dict(W=1280, H=720, PW=1280, PH=720, PY=0, K=0.72, SUB=34, SUBW=1180, BADGE=44, TAG=26, MOVE_EVERY=5),
    "short": dict(W=1080, H=1920, PW=1080, PH=1440, PY=190, K=1.09, SUB=54, SUBW=1020, BADGE=62, TAG=38, MOVE_EVERY=4),
}


def layout(fmt):
    return LAYOUTS[fmt] if KHOJI else BIG[fmt]


PRE = {"run": 1.35, "jump": 1.05, "walk": 1.9, "magic": 1.15, "pop": 1.25, "": 0.3}
SWITCH = ("jump", "walk", "magic", "pop")

G = {}  # shared state for worker processes (filled by prepare())

def timeline(lines, durs, every, quick=False):
    """quick (Short): tighter gaps and only the fast moves (jump, magic)."""
    segs, t, side, since, cyc = [], 0.0, "L", 0, 0
    last = len(lines) - 1
    for i, (l, du) in enumerate(zip(lines, durs)):
        mv = "" if i == 0 or not KHOJI else l.get("move", "")
        if mv == "exit":
            mv = ""
        elif KHOJI and mv == "" and i > 0 and since >= every and i < last:
            mv = "pop" if l["mood"] == "angry" else "magic" if l["mood"] == "wow" else (("jump", "magic") if quick else ("jump", "walk", "jump", "magic"))[cyc % (2 if quick else 4)]
            cyc += 1
        frm = side
        if mv in SWITCH:
            side = "R" if side == "L" else "L"; since = 0
        else:
            since += 1
        st = l.get("style", "")
        lead = 0.08 if i == 0 and not mv else (0.15 if quick and not mv else PRE.get(mv, 0.3))
        a = t; s = a + lead + {"filmy": 0.95, "shayari": 0.8}.get(st, 0); e = s + du
        post = (0.65 if l["mood"] == "sad" else 0.4) - (0.18 if quick else 0)
        post += {"filmy": 0.5, "shayari": 0.9}.get(st, 0)
        b = e + post
        segs.append(dict(i=i, line=l, a=a, s=s, e=e, b=b, move=mv, frm=frm, side=side))
        t = b
    return segs, t

def _tone(freq, n, decay):
    tt = np.arange(n) / R
    return np.sin(2 * np.pi * freq * tt) * np.exp(-tt * decay)

MUS = {"normal": ([220, 277, 330, 415], .42, 5, .035), "happy": ([262, 330, 392, 523], .3, 7, .04), "laugh": ([294, 370, 440, 587], .22, 8, .04),
       "sad": ([220, 262, 330, 262], .9, 1.6, .035), "angry": ([110, 117, 110, 98], .3, 9, .06), "wow": ([392, 494, 587, 784], .25, 6, .04),
       "shy": ([523, 659, 784, 659], .35, 6, .03)}

def pluck(freq, dur, rng, bright=0.5):
    """Karplus-Strong plucked string (sitar-like with a little buzz)."""
    n = int(dur * R); p = max(2, int(R / freq)); buf = list(rng.uniform(-1, 1, p)); out = np.empty(n, np.float32)
    for i in range(n):
        j = i % p; v = buf[j]; out[i] = v; buf[j] = (bright * v + (1 - bright) * buf[(j + 1) % p]) * 0.997
    return out * (1 + 0.15 * np.sign(out))

def dhol(kind, rng):
    tt = np.arange(int(.55 * R)) / R
    if kind == "dha":  # deep bass + slap
        return .9 * np.sin(2 * np.pi * (95 - 40 * tt) * tt) * np.exp(-tt * 7) + .25 * rng.uniform(-1, 1, len(tt)) * np.exp(-tt * 40)
    return .5 * np.sin(2 * np.pi * 330 * tt) * np.exp(-tt * 18) + .35 * rng.uniform(-1, 1, len(tt)) * np.exp(-tt * 30)

def build_audio(segs, total, voice_files):
    N = int(R * total) + R
    voice = np.zeros(N, np.float32)
    for sg, (f, _) in zip(segs, voice_files):
        w = wave.open(f); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; w.close()
        o = int(sg["s"] * R); voice[o:o + len(x)] += x[:max(0, N - o)]
    music = np.zeros(N, np.float32)
    rng0 = np.random.default_rng(7)
    for sg in segs:
        st = sg["line"].get("style", "")
        if st == "shayari":
            a, b = int(sg["a"] * R), int(sg["b"] * R); tt = np.arange(b - a) / R
            drone = .05 * (np.sin(2 * np.pi * 130.8 * tt) + .6 * np.sin(2 * np.pi * 196 * tt) + .4 * np.sin(2 * np.pi * 261.6 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * .5 * tt))
            music[a:b] += drone[:len(music[a:b])].astype(np.float32)
            raga = [261.6, 293.7, 329.6, 392.0, 440.0, 523.3, 440.0, 392.0, 329.6, 293.7]
            for k, o in enumerate(range(a, b, int(.55 * R))):
                sig = .16 * pluck(raga[k % len(raga)], 1.6, rng0); n = min(len(sig), N - o); music[o:o + n] += sig[:n]
            continue
        if st == "filmy":
            for k, (dt, kind) in enumerate(((-.95, "dha"), (-.7, "dha"), (-.45, "na"), (-.3, "dha"))):
                sig = .55 * dhol(kind, rng0); o = int((sg["s"] + dt) * R); n = min(len(sig), N - o); music[o:o + n] += sig[:n].astype(np.float32)
            a, b = int(sg["s"] * R), int(sg["b"] * R)
            for o in range(a, b, int(.5 * R)):
                sig = .18 * dhol("dha" if (o - a) // int(.5 * R) % 2 == 0 else "na", rng0); n = min(len(sig), N - o); music[o:o + n] += sig[:n].astype(np.float32)
            continue
        notes, step, dec, vol = MUS.get(sg["line"]["mood"], MUS["normal"])
        a, b = int(sg["a"] * R), int(sg["b"] * R)
        st = int(step * R); k = 0
        for o in range(a, b, st):
            n = min(st * 3, N - o)
            music[o:o + n] += vol * _tone(notes[k % len(notes)], n, dec).astype(np.float32)
            if sg["line"]["mood"] in ("normal", "sad"):
                music[o:o + n] += vol * .5 * _tone(notes[k % len(notes)] / 2, n, dec * .6).astype(np.float32)
            k += 1
    sfx = np.zeros(N, np.float32); rng = np.random.default_rng(3)
    def add(t0, sig):
        o = int(t0 * R); n = min(len(sig), N - o)
        if n > 0:
            sfx[o:o + n] += sig[:n].astype(np.float32)
    for sg in segs:
        mv, a = sg["move"], sg["a"]
        if mv == "jump":
            tt = np.arange(int(.8 * R)) / R
            add(a + .1, .25 * np.sin(np.pi * tt / .8) ** 2 * rng.uniform(-1, 1, len(tt)))
            t2 = np.arange(int(.5 * R)) / R; add(a + .85, .45 * np.sin(2 * np.pi * (70 - 35 * t2) * t2) * np.exp(-t2 * 5))
        if mv == "pop":
            t2 = np.arange(int(.5 * R)) / R; add(a + .5, .4 * np.sin(2 * np.pi * (200 + 500 * t2) * t2) * np.exp(-t2 * 5))
        if mv == "magic" or (sg["line"]["mood"] == "wow" and mv == ""):
            t2 = np.arange(int(1.0 * R)) / R
            add(a + .05, .16 * (np.sin(2 * np.pi * 1318 * t2) + np.sin(2 * np.pi * 1760 * t2)) * np.exp(-t2 * 4))
            add(a + .45, .16 * (np.sin(2 * np.pi * 1568 * t2) + np.sin(2 * np.pi * 2093 * t2)) * np.exp(-t2 * 4))
    # duck the music under the voice
    env = np.convolve(np.abs(voice), np.ones(2400) / 2400, mode="same")
    duck = 1 - 0.6 * np.clip(env / 0.02, 0, 1)
    duck = np.convolve(duck, np.ones(4800) / 4800, mode="same")
    mix = voice * 0.95 + music * duck + sfx * duck * 0.6
    fade = int(.8 * R); mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.clip(mix / max(1.0, np.abs(mix).max() / 0.97), -1, 1)
    return voice, mix

# ---------------- pictures ----------------
_imc, _bgc = {}, {}

def big(path):
    if path not in _imc:
        if len(_imc) > 5:
            _imc.pop(next(iter(_imc)))
        with Image.open(path) as source:
            im = ImageOps.exif_transpose(source).convert("RGB")
        im.thumbnail((1600, 1600), Image.LANCZOS)
        _imc[path] = im
    return _imc[path]

def bgimg(path):
    L = G["L"]; W, H = L["W"], L["H"]
    key = (path, W, H)
    if key not in _bgc:
        if len(_bgc) > 5:
            _bgc.pop(next(iter(_bgc)))
        s = max(W, H)
        im = Image.open(path).convert("RGB").resize((s // 2, s // 2)).filter(ImageFilter.GaussianBlur(9)).resize((s, s))
        _bgc[key] = ImageEnhance.Brightness(im.crop(((s - W) // 2, (s - H) // 2, (s - W) // 2 + W, (s - H) // 2 + H))).enhance(.42)
    return _bgc[key]

# ---- Owner (13 Dec): "thodi realistic lage, cinematic, thoda Kaggle se" ----
# The picture panel gets the depth camera (real parallax, depth_camera.py) and a light film finish; a picture with
# a Kaggle real-motion clip plays the clip first (0.8x speed) and crossfades into the camera move on the still.
SLOW, FADE = 1.25, 0.4
_shots, _clips = {}, {}


class _Clip:
    """A clip read frame by frame (opened in each render process, so frame(f) stays a pure function of f)."""

    def __init__(self, path):
        import cv2
        self.cv2, self.cap = cv2, cv2.VideoCapture(path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24.0
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.last, self.img = -1, None

    def seconds(self):
        return self.n / self.fps if self.n else 0.0

    def at(self, s, size):
        k = max(0, min(self.n - 1, int(s * self.fps)))
        if k != self.last:
            if k != self.last + 1:
                self.cap.set(self.cv2.CAP_PROP_POS_FRAMES, k)
            ok, bgr = self.cap.read()
            if ok:
                self.img = Image.fromarray(bgr[:, :, ::-1])
            self.last = k
        return ImageOps.fit(self.img, size, Image.BILINEAR) if self.img is not None else None


def move(path, ri, q):
    """The still with a depth-camera shot (a different one per picture), else the plain zoom-and-drift panel."""
    dm = G.get("depth", {}).get(path)
    if dm is None:
        return panel(path, q)
    import depth_camera
    key = (path, ri, G["L"]["PW"])
    if key not in _shots:
        if len(_shots) > 6:
            _shots.pop(next(iter(_shots)))
        _shots[key] = depth_camera.Shot(big(path), (G["L"]["PW"], G["L"]["PH"]), depth_camera.shot_for(ri), dm)
    return _shots[key].frame(q)


# 20 Dec review: the winning Shorts change the picture every 2-3 s, ours every 5-8 s (one picture per line). In the
# Short a picture held longer than CUT_EVERY is cut into framings (the whole picture, then closer views of its
# parts), so there is a new shot every 2-3 s with no new pictures (the free daily picture limit is not touched).
CUT_EVERY = 2.5
FRAMINGS = ((1.0, 0.5, 0.5), (1.3, 0.32, 0.42), (1.22, 0.68, 0.56), (1.38, 0.5, 0.36))   # zoom, centre x, centre y


def cut_index(t, span, every=CUT_EVERY):
    """The framing on screen t s into a picture shown for span s: 0 (whole picture) for a short hold, else evenly
    spaced cuts of about `every` s."""
    n = max(1, round(span / every))
    return min(n - 1, max(0, int(t / (span / n))))


def framing(im, j):
    """Framing j of a panel image: 0 is unchanged, the others a closer view of one part (same size out)."""
    if j <= 0:
        return im
    z, cx, cy = FRAMINGS[1 + (j - 1) % (len(FRAMINGS) - 1)]     # after the whole picture, the parts in turn
    w, h = im.size
    cw, ch = w / z, h / z
    x = min(max(cx * w - cw / 2, 0), w - cw)
    y = min(max(cy * h - ch / 2, 0), h - ch)
    return im.resize((w, h), Image.BILINEAR, box=(x, y, x + cw, y + ch))


def clip_share(clip):
    """How much of a picture's time its clip may fill: a real stock clip (stock.py) the whole time, a GPU clip 60 %."""
    return 1.0 if os.sep + "stock" + os.sep in clip else .6


def scene(path, ri, T, run):
    """What the panel shows at time T for this run of lines on one picture (in the Short: cut every 2-3 s)."""
    im = _scene(path, ri, T, run)
    if G.get("fmt") != "short":
        return im
    t, span = T - run[1], max(1.0, run[2] - run[1])
    clip = G.get("clips", {}).get(path)
    if clip and clip in _clips:                           # real motion first: cut only the still part after it
        cd = min(_clips[clip].seconds() * SLOW, span * clip_share(clip))
        if t < cd + FADE:
            return im
        t, span = t - cd - FADE, max(1.0, span - cd - FADE)
    return framing(im, cut_index(t, span))


def _scene(path, ri, T, run):
    span = max(1.0, run[2] - run[1])
    t = T - run[1]
    clip = G.get("clips", {}).get(path)
    if clip:
        if clip not in _clips:
            _clips[clip] = _Clip(clip)
        c = _clips[clip]
        cd = min(c.seconds() * SLOW, span * clip_share(clip))
        size = (G["L"]["PW"], G["L"]["PH"])
        if t < cd:
            im = c.at(t / SLOW, size)
            if im is not None:
                return im
        rest = move(path, ri, (t - cd) / max(1.0, span - cd))
        if t < cd + FADE:
            last = c.at(cd / SLOW, size)
            if last is not None:
                return Image.blend(last, rest, ease((t - cd) / FADE))
        return rest
    return move(path, ri, t / span)


def panel(path, q):
    L = G["L"]; PW, PH = L["PW"], L["PH"]
    im = big(path); z = 1.05 + 0.17 * ease(q)
    width, height = im.size
    cw = min(width, height * PW / PH) / z
    ch = cw * PH / PW
    x = (width - cw) * (0.5 + 0.12 * math.sin(q * 2.1))
    y = (height - ch) * (0.5 - 0.04 * ease(q))
    return im.resize((PW, PH), Image.BILINEAR, box=(x, y, x + cw, y + ch))

# ---------------- prepare (shared by workers) ----------------
def prepare(fmt, segs, total, voice, img_paths, cache_dir, sources, title):
    L = dict(layout(fmt)); W, H = L["W"], L["H"]
    parts, piv, SZ0 = rig.load(cache_dir)
    K = L["K"]; SZ = int(SZ0 * K)
    G.update(fmt=fmt, L=L, segs=segs, total=total, sources=sources, title=title, img=img_paths, SZ=SZ,
             parts={k: v.resize((SZ, SZ), Image.LANCZOS) for k, v in parts.items()}, piv={k: (x * K, y * K) for k, (x, y) in piv.items()})
    NF = int(total * FPS)
    env, zcr = np.zeros(NF), np.zeros(NF)
    hop = R // FPS
    for f in range(NF):
        seg = voice[f * hop:(f + 1) * hop]
        if len(seg):
            env[f] = math.sqrt(float(np.mean(seg * seg))); zcr[f] = float(np.mean(np.signbit(seg[1:]) != np.signbit(seg[:-1])))
    env /= max(1e-6, env.max())
    G.update(env=env, zcr=zcr, NF=NF)
    # image runs: consecutive lines with the same picture zoom as one shot
    runs_, segrun = [], []
    for sg in segs:
        p = img_paths[sg["i"]]
        if runs_ and runs_[-1][0] == p:
            runs_[-1][2] = sg["b"]
        else:
            runs_.append([p, sg["a"], sg["b"]])
        segrun.append(len(runs_) - 1)
    G["runs"], G["segrun"] = runs_, segrun
    G["depth"] = {}
    try:
        import depth_camera
        if depth_camera.available():                   # depth once here, so the render processes never load the model
            for p in dict.fromkeys(r[0] for r in runs_):
                G["depth"][p] = depth_camera.depth(big(p))
    except Exception as exc:  # noqa: BLE001 — no depth camera: the plain panel move, as before
        print(f"depth camera off ({type(exc).__name__})", flush=True)
        G["depth"] = {}
    PW, PH = L["PW"], L["PH"]
    radius = 0 if (PW, PH) == (L["W"], L["H"]) or (not KHOJI and PW == L["W"]) else 28   # full width: square edges
    pm = Image.new("L", (PW, PH), 0); ImageDraw.Draw(pm).rounded_rectangle((0, 0, PW - 1, PH - 1), radius, fill=255); G["pmask"] = pm
    sh = Image.new("RGBA", (PW + 80, PH + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((40, 44, PW + 40, PH + 44), 28, fill=(0, 0, 0, 160))
    G["pshadow"] = sh.filter(ImageFilter.GaussianBlur(14))
    fs = Image.new("RGBA", (SZ, 60), (0, 0, 0, 0)); ImageDraw.Draw(fs).ellipse((SZ * .2, 20, SZ * .8, 42), fill=(0, 0, 0, 110)); G["fshadow"] = fs.filter(ImageFilter.GaussianBlur(5))
    rnd = random.Random(4)
    G["dust"] = [(rnd.random(), rnd.random(), rnd.uniform(1, 2.6), rnd.uniform(.2, .7), rnd.random() * 6.28) for _ in range(60 if fmt == "long" else 90)]
    G["spk"] = [(rnd.uniform(0, 6.28), rnd.uniform(.5, 1.6), rnd.uniform(.6, 1.4)) for _ in range(36)]
    G["tears"] = [(rnd.random(), rnd.choice((0, 1))) for _ in range(12)]
    if fmt == "long":
        G["LX"] = 20; G["RX"] = W - SZ - 20; G["GROUND"] = H - 12
    else:
        G["LX"] = 40; G["RX"] = W - SZ - 40; G["GROUND"] = 1600

def seg_at(T):
    segs = G["segs"]; lo = 0
    for i, sg in enumerate(segs):
        if T >= sg["a"]:
            lo = i
    return segs[lo]

def px_for(side):
    L = G["L"]
    if G["fmt"] == "short" or not KHOJI:
        return (L["W"] - L["PW"]) // 2
    m = 40
    return L["W"] - L["PW"] - m if side == "L" else m

def viseme(f, mood, speaking):
    e = G["env"][f]
    if not speaking or e < .07:
        return "SAD" if mood == "sad" else "rest"
    if mood == "wow" and e > .55:
        return "WOW"
    if G["zcr"][f] > .18:
        return "E"
    if e > .6:
        return "A"
    if e > .35:
        return "O"
    return "M" if (f // 3) % 2 else "E"

def style_amount(T, sg):
    """0 → 1 while a filmy / shayari line plays (starts with the dhol, ends after the line)."""
    if not sg["line"].get("style"):
        return 0.0
    st = sg["s"] - {"filmy": 0.95, "shayari": 0.8}[sg["line"]["style"]]
    return ease((T - st) / .5) * (1 - ease((T - sg["e"] - .15) / .45))

def khoji_pose(T, f, sg):
    """Returns dict of pose values for Khoji at time T."""
    SZ, LX, RX, GROUND = G["SZ"], G["LX"], G["RX"], G["GROUND"]
    W = G["L"]["W"]
    l = sg["line"]; mood = l["mood"]; mv = sg["move"]; tl = T - sg["a"]; pre = sg["s"] - sg["a"]
    speaking = sg["s"] <= T <= sg["e"] + .05
    X = {"L": LX, "R": RX}
    p = dict(x=X[sg["side"]], dy=0.0, dx=0.0, sx=1.0, sy=1.0, rot=0.0, flip=sg["side"] == "R", alpha=1.0, arm=0.0,
             head=math.sin(T * 1.7) * 2 + G["env"][f] * 5 * (1 if (f // 6) % 2 else -1), legl=0.0, legr=0.0,
             mood=mood, vis=viseme(f, mood, speaking), fx=[], moving=False, zoom=1.0)
    # ---- move (inside the pre-window) ----
    if mv and tl < pre:
        p["moving"] = True; fx, tx = X[sg["frm"]], X[sg["side"]]; right = tx > fx
        if mv == "run":
            q = cl(tl / 1.05)
            if q < 1:
                p["x"] = -SZ + (LX + SZ) * (1 - (1 - q) ** 2); sw = math.sin(tl * 22)
                p.update(legl=22 * sw, legr=-22 * sw, arm=-25 * sw, dy=-abs(sw) * 14, rot=-6, flip=False)
            else:
                qq = (tl - 1.05) / .3; p["sx"], p["sy"] = 1 + .1 * math.sin(qq * math.pi), 1 - .1 * math.sin(qq * math.pi)
        elif mv == "jump":
            if tl < .15:
                q = tl / .15; p["sx"], p["sy"] = 1 + .12 * q, 1 - .14 * q; p["x"] = fx; p["flip"] = not right
            elif tl < .85:
                q = (tl - .15) / .7; p["x"] = fx + (tx - fx) * ease(q); p["dy"] = -220 * math.sin(q * math.pi) * (1.5 if G["fmt"] == "short" else 1)
                p["rot"] = (-360 if right else 360) * ease(q); p["flip"] = not right; p["arm"] = -30
            else:
                q = cl((tl - .85) / .2); sq = math.sin(q * math.pi); p["sx"], p["sy"] = 1 + .14 * sq, 1 - .16 * sq
        elif mv == "walk":
            q = cl((tl - .1) / 1.6); p["x"] = fx + (tx - fx) * q; sw = math.sin(tl * 16)
            p.update(legl=18 * sw, legr=-18 * sw, arm=-12 * sw, dy=-abs(sw) * 8, flip=not right)
            if q >= 1:
                p["flip"] = sg["side"] == "R"
        elif mv == "magic":
            if tl < .5:
                p["x"] = fx; p["flip"] = sg["frm"] == "R"; p["alpha"] = 1 - cl(tl / .42); p["fx"].append(("spark", fx, cl(tl / .5)))
            else:
                p["alpha"] = cl((tl - .5) / .4); p["fx"].append(("spark", tx, cl((tl - .5) / .6)))
        elif mv == "pop":
            if tl < .45:
                p["x"] = fx; p["flip"] = sg["frm"] == "R"; p["dy"] = (SZ + 60) * ease(tl / .4)
            else:
                q = cl((tl - .45) / .6)
                p["dy"] = (SZ + 60) * (1 - q) ** 2 - (60 * math.sin(q * math.pi) if q > .5 else 0)
                if q >= 1:
                    qq = cl((tl - 1.05) / .2); p["sx"], p["sy"] = 1 + .14 * math.sin(qq * math.pi), 1 - .16 * math.sin(qq * math.pi)
                p["fx"].append(("dust", tx, q))
    # ---- mood acting (after the move) ----
    if not p["moving"]:
        ls = T - sg["s"]
        if mood == "normal":
            if sg["i"] % 2 == 0 and 0 <= ls < 1.6:
                p["arm"] = -38 * math.sin(math.pi * cl(ls / 1.6)); p["head"] -= 4 * math.sin(math.pi * cl(ls / 1.6))
        elif mood == "happy":
            p["mood"] = "happy" if not speaking or (f // 40) % 3 == 0 else None
            if 0 <= ls < 1.4:
                p["arm"] = -40 * abs(math.sin(T * 5))
        elif mood == "laugh":
            p["mood"] = "happy"
            if speaking:
                p["dy"] = -abs(math.sin(T * 16)) * 10 * G["env"][f]; p["head"] = -6 + 4 * math.sin(T * 16); p["arm"] = -15 * abs(math.sin(T * 8))
                p["vis"] = "A" if G["env"][f] > .3 else p["vis"]
            p["sy"] *= 1 + .03 * math.sin(T * 16)
        elif mood == "sad":
            p["head"] = 7 + (2 * math.sin(T * 9) if speaking else 0); p["dy"] = 3 * math.sin(T * 9) if speaking else 0; p["arm"] = 10
            p["fx"].append(("tears", 0, 0))
        elif mood == "angry":
            if speaking:
                p["arm"] = -45 + 18 * math.sin(T * 14); p["dx"] = 3 * math.sin(T * 40) * G["env"][f]; p["head"] = -3 + 3 * math.sin(T * 14)
                p["fx"].append(("anger", 0, 0))
        elif mood == "wow":
            p["mood"] = None
            if 0 <= ls < 1.8:
                p["dy"] = -abs(math.sin(ls * math.pi * 2)) * 30 * (1 - ls / 1.8); p["arm"] = -30 * abs(math.sin(T * 6))
            if 0 <= ls < 1.0:
                p["fx"].append(("spark", p["x"], ls))
            if not speaking:
                p["vis"] = "WOW"
        elif mood == "shy":
            p["head"] = 4 + 5 * math.sin(T * 2.2); p["dx"] = 6 * math.sin(T * 2.2); p["arm"] = 15
            p["fx"].append(("hearts", 0, 0))
    st = l.get("style", "")
    if st and not p["moving"]:
        zf = style_amount(T, sg); sgn = 1 if sg["side"] == "L" else -1
        if st == "filmy":
            p["zoom"] = 1 + .25 * zf; p["dx"] += sgn * 70 * zf * SZ / 310
            if speaking:
                p["arm"] = -55 + 10 * math.sin(T * 3); p["head"] = -4 + 2 * math.sin(T * 3)
        else:
            p["mood"] = "happy"; p["head"] = 5 * math.sin(T * 1.4); p["arm"] = 25 + 5 * math.sin(T * 1.4); p["dx"] += 8 * math.sin(T * 1.4)
            p["fx"] = [x for x in p["fx"] if x[0] != "spark"]
    # Drop into frame while the first clue is spoken, then settle on the ground.
    if sg["i"] == 0:
        fall_time = 0.52 if G["fmt"] == "short" else 0.65
        entry_time = tl - 0.35
        if entry_time < fall_time:
            progress = cl(entry_time / fall_time)
            p["dy"] -= (GROUND + SZ) * (1 - progress ** 2)
        elif entry_time < fall_time + 0.18:
            squash = math.sin(math.pi * (entry_time - fall_time) / 0.18)
            p["sx"] *= 1 + 0.07 * squash
            p["sy"] *= 1 - 0.07 * squash
    if p["mood"] in ("normal",):
        p["mood"] = None
    # ---- exit after the last line ----
    if sg is G["segs"][-1] and T > sg["b"] - .1:
        q = cl((T - sg["b"] + .1) / 2.0); sw = math.sin(T * 16)
        start = X[sg["side"]]
        p.update(x=start + (-SZ - 60 - start) * q, flip=True, legl=18 * sw, legr=-18 * sw, dy=-abs(sw) * 8, dx=0, fx=[], mood="happy", vis="rest", arm=-12 * sw)
    return p

def draw_khoji(fr, T, f, sg):
    SZ, GROUND, parts, piv = G["SZ"], G["GROUND"], G["parts"], G["piv"]
    p = khoji_pose(T, f, sg)
    blink = 1 if (T % 3.3) < .12 else 0
    hk = f"head_{p['vis']}_{blink}" + (f"_{p['mood']}" if p["mood"] in ("happy", "sad", "angry", "shy") else "")
    c = Image.new("RGBA", (SZ, SZ))
    c.alpha_composite(parts["arm"].rotate(p["arm"], center=piv["arm"], resample=Image.BICUBIC))
    for lg in ("legl", "legr"):
        c.alpha_composite(parts[lg].rotate(p[lg], center=piv[lg], resample=Image.BICUBIC) if p[lg] else parts[lg])
    c.alpha_composite(parts["body"])
    c.alpha_composite(parts[hk].rotate(p["head"], center=piv["head"], resample=Image.BICUBIC))
    if p["flip"]:
        c = c.transpose(Image.FLIP_LEFT_RIGHT)
    sy = p["sy"] * (1 + .012 * math.sin(T * 2.4)); w2, h2 = int(SZ * p["sx"] * p["zoom"]), int(SZ * sy * p["zoom"])
    c2 = c.resize((w2, h2), Image.BILINEAR)
    if p["rot"]:
        c2 = c2.rotate(p["rot"], center=(w2 / 2, h2 / 2), resample=Image.BICUBIC)
    if p["alpha"] < 1:
        c2.putalpha(c2.getchannel("A").point(lambda v, a=p["alpha"]: int(v * a)))
    X = int(p["x"] + (SZ - w2) / 2 + p["dx"]); Y = int(GROUND - SZ + (SZ - h2) + p["dy"])
    if p["alpha"] > .05 and p["dy"] < 60:
        fs = G["fshadow"]
        if p["alpha"] < 1:
            fs = fs.copy(); fs.putalpha(fs.getchannel("A").point(lambda v, a=p["alpha"]: int(v * a)))
        fr.alpha_composite(fs, (int(p["x"]), GROUND - 30))
    fr.alpha_composite(c2, (X, Y))
    d = ImageDraw.Draw(fr, "RGBA")
    k = SZ / 310
    for kind, ax, q in p["fx"]:
        if kind == "spark" and 0 < q < 1:
            cx, cy = ax + SZ / 2, GROUND - SZ / 2
            for ang, dist, sz in G["spk"]:
                r = dist * SZ * .6 * q; al = int(255 * (1 - q)); x0 = cx + math.cos(ang) * r; y0 = cy + math.sin(ang) * r; s2 = sz * 7 * k * (1 - q * .5)
                d.polygon([(x0, y0 - s2 * 2), (x0 + s2 * .5, y0), (x0, y0 + s2 * 2), (x0 - s2 * .5, y0)], fill=(255, 230, 120, al))
                d.polygon([(x0 - s2 * 2, y0), (x0, y0 + s2 * .5), (x0 + s2 * 2, y0), (x0, y0 - s2 * .5)], fill=(255, 240, 170, al))
        if kind == "dust" and q < 1:
            cx = ax + SZ / 2
            for i in range(10):
                ang = i * .628; r = (40 + 80 * q) * k; al = int(200 * (1 - q))
                x0, y0 = cx + math.cos(ang) * r * 1.6, GROUND - 10 - abs(math.sin(ang)) * r * .6
                d.ellipse((x0 - 6 * k, y0 - 6 * k, x0 + 6 * k, y0 + 6 * k), fill=(220, 200, 160, al))
        if kind == "tears":
            for r0, wi in G["tears"]:
                ph = (T * 1.1 + r0) % 1; tx0 = (135 if wi == 0 else 180) * k; ty0 = 118 * k
                if p["flip"]:
                    tx0 = SZ - tx0
                xt = X + tx0 + ph * 22 * k * ((1 if wi else -1) * (-1 if p["flip"] else 1)); yt = Y + ty0 + ph * ph * 70 * k
                d.ellipse((xt - 5 * k, yt - 7 * k, xt + 5 * k, yt + 7 * k), fill=(120, 190, 255, int(220 * (1 - ph))))
        if kind == "anger":
            for i in range(3):
                ang = -1.2 + i * .5 + .1 * math.sin(T * 10); r = SZ * .42 + 8 * math.sin(T * 12 + i); cx = X + SZ * .5; cy = Y + SZ * .22; sgn = -1 if p["flip"] else 1
                d.line((cx + math.cos(ang) * r * sgn, cy + math.sin(ang) * r, cx + math.cos(ang) * (r + 30 * k) * sgn, cy + math.sin(ang) * (r + 30 * k)), fill=(255, 60, 50, 230), width=int(6 * k))
        if kind == "hearts":
            hx = X + (SZ - 140 * k if not p["flip"] else 140 * k); hy = Y + 40 * k
            for i in range(4):
                ph = (T * .6 + i * .25) % 1; hxx = hx + (30 * k if not p["flip"] else -30 * k) + math.sin(T * 3 + i) * 14 * k + i * 12 * k
                hyy = hy + 40 * k - ph * 150 * k; r = (9 + i * 2) * k; al = int(230 * (1 - ph))
                d.ellipse((hxx - r, hyy - r, hxx, hyy), fill=(255, 90, 130, al)); d.ellipse((hxx, hyy - r, hxx + r, hyy), fill=(255, 90, 130, al))
                d.polygon([(hxx - r, hyy - r / 2), (hxx + r, hyy - r / 2), (hxx, hyy + r)], fill=(255, 90, 130, al))

def short_chunk(text, elapsed, duration, per=6):
    """(the words shown now, their card number): the line split into cards of at most `per` words, in time."""
    words = text.split()
    if len(words) <= per:
        return text, 0
    count = (len(words) + per - 1) // per
    index = min(count - 1, max(0, int(elapsed * count / max(duration, 0.01))))
    return " ".join(words[index * len(words) // count:(index + 1) * len(words) // count]), index


def short_caption(text, elapsed, duration):
    return short_chunk(text, elapsed, duration)[0]


# Owner (20 Dec): Sach Shorts get the same big captions as the other Shorts (independent_quality.write_captions):
# at most 3 words a card, about a tenth of the width, thick outline instead of a box, every second card yellow.
BIG_WORDS = 3
BIG_SIZE = .1


def frame(f):
    L = G["L"]; W, H, PW, PH, PY = L["W"], L["H"], L["PW"], L["PH"], L["PY"]
    T = f / FPS; sg = seg_at(T); l = sg["line"]; tl = T - sg["a"]; pre = sg["s"] - sg["a"]
    path = G["img"][sg["i"]]
    ri = G["segrun"][sg["i"]]; run = G["runs"][ri]
    fr = bgimg(path).copy().convert("RGBA")
    # panel position: slides to the other side while Khoji moves
    if sg["move"] in SWITCH and tl < pre:
        q = ease(tl / pre); px = int(px_for(sg["frm"]) + (px_for(sg["side"]) - px_for(sg["frm"])) * q)
    elif sg["move"] == "run" and tl < 1.0:
        px = int(px_for("L") + (1 - ease(tl / .9)) * (400 if G["fmt"] == "long" else 0))
    else:
        px = px_for(sg["side"])
    pimg = scene(path, ri, T, run)
    # crossfade from the previous picture
    if sg["i"] > 0 and tl < .45:
        if ri > 0 and run[1] == sg["a"]:
            pr = G["runs"][ri - 1]
            pimg = Image.blend(scene(pr[0], ri - 1, T, pr), pimg, ease(tl / .45))
    if G.get("depth"):                                  # the realistic look: film colour, contrast, grain
        import depth_camera
        pimg = depth_camera.grade(pimg, .8, seed=f)
    if l["mood"] == "sad":
        pimg = ImageEnhance.Color(pimg).enhance(.55)
    shake = int(4 * math.sin(T * 55) * G["env"][f]) if l["mood"] == "angry" and sg["s"] <= T <= sg["e"] else 0
    fr.alpha_composite(G["pshadow"], (px - 30, PY - 30))
    fr.paste(pimg, (px + shake, PY), G["pmask"])
    d = ImageDraw.Draw(fr, "RGBA")
    if KHOJI:
        d.rounded_rectangle((px + shake, PY, px + shake + PW - 1, PY + PH - 1), 28, outline=(255, 215, 120, 110), width=3)
    for x0, y0, sz, sp, ph in G["dust"]:
        Xd = (x0 * W + math.sin(T * sp + ph) * 25) % W; Yd = (y0 * H - T * sp * 20) % H; al = int(50 + 40 * math.sin(T * 2 + ph))
        d.ellipse((Xd - sz, Yd - sz, Xd + sz, Yd + sz), fill=(255, 230, 170, max(0, al)))
    # step tag and badge on the picture
    if l.get("tag"):
        n = L["TAG"]; w = tw(d, l["tag"], n)
        d.rounded_rectangle((px + 18, PY + 18, px + 46 + w, PY + 26 + n * 1.5), 12, fill=(20, 20, 30, 200)); tdraw(d, px + 32, PY + 20, l["tag"], n, (255, 215, 120, 255))
    if l.get("badge") and T >= sg["s"] + .2:
        q = ease((T - sg["s"] - .2) / .4); n = L["BADGE"]
        while tw(d, l["badge"], n) > PW - 80 and n > 20:
            n -= 2
        w = tw(d, l["badge"], n); bx = px + (PW - w) / 2; by = PY + PH - n * 2.3 - 20 + (1 - q) * 30
        d.rounded_rectangle((bx - 24, by - 6, bx + w + 24, by + n * 1.55), 18, fill=(0, 0, 0, int(185 * q)))
        tdraw(d, bx, by, l["badge"], n, (255, 210, 90, int(255 * q)))
    # Start on the clue itself before returning to Khoji beside the picture.
    reveal = 1.0 - ease((tl - 0.35) / 0.25) if sg["i"] == 0 else 0.0
    if reveal > 0:
        if G["fmt"] == "short":
            closeup = bgimg(path).copy().convert("RGBA")
            closeup.paste(pimg, (px, PY))
        else:
            closeup = ImageOps.fit(big(path), (W, H), method=Image.BILINEAR).convert("RGBA")
        fr = Image.blend(fr, closeup, reveal)
        d = ImageDraw.Draw(fr, "RGBA")
    # channel name
    if G["fmt"] == "short":
        n = 40; t = "Sach Samjho" if G.get("english") else "सच समझो"; w = tw(d, t, n)
        d.rounded_rectangle(((W - w) / 2 - 26, 60, (W + w) / 2 + 26, 60 + n * 1.7), 30, fill=(20, 20, 30, 200)); tdraw(d, (W - w) / 2, 64, t, n, (255, 215, 120, 255))
        d.rectangle((0, 0, int(W * T / G["total"]), 8), fill=(255, 200, 80, 220))
    else:
        n = 18; t = "Sach Samjho" if G.get("english") else "सच समझो"; w = tw(d, t, n)
        d.rounded_rectangle((W - w - 34, 6, W - 12, 34), 10, fill=(20, 20, 30, 160)); tdraw(d, W - w - 23, 6, t, n, (255, 215, 120, 230))
    st = l.get("style", ""); zf = style_amount(T, sg)
    if zf > 0:
        fr.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int((110 if st == "filmy" else 70) * zf))))
    # Khoji
    if KHOJI and reveal < 1.0:
        draw_khoji(fr, T, f, sg)
    d = ImageDraw.Draw(fr, "RGBA")
    if st == "filmy" and zf > 0:
        bh = int(H * (.09 if G["fmt"] == "long" else .06) * zf)
        d.rectangle((0, 0, W, bh), fill=(0, 0, 0, 255)); d.rectangle((0, H - bh, W, H), fill=(0, 0, 0, 255))
        for hit in (-.95, -.3):
            q = (T - sg["s"] - hit) / .18
            if 0 <= q < 1:
                fr.alpha_composite(Image.new("RGBA", (W, H), (255, 245, 220, int(150 * (1 - q))))); d = ImageDraw.Draw(fr, "RGBA")
    if st == "shayari" and zf > 0:
        for x0, y0, sz, sp, ph in G["dust"][:40]:
            Xp = (x0 * W + math.sin(T * sp * 2 + ph) * 60) % W; Yp = (y0 * H + T * (50 + sp * 60)) % H; r = sz * 4 * (W / 1280)
            d.ellipse((Xp - r, Yp - r * .6, Xp + r, Yp + r * .6), fill=(230, 60, 90, int(200 * zf)))
    # shayari card instead of the subtitle
    if st == "shayari" and sg["s"] - .2 <= T <= sg["e"] + .8:
        misre = [m.strip() for m in l["text"].split("/") if m.strip()]
        n = int(L["SUB"] * 1.3)
        while max(tw(d, m, n) for m in misre) > PW - 120 and n > 20:
            n -= 2
        lh = int(n * 1.6); cw = max(tw(d, m, n) for m in misre) + 100; ch = lh * len(misre) + 70
        cx = px + PW / 2; cy = PY + PH - ch - 30
        q = ease((T - sg["s"] + .2) / .4) * (1 - ease((T - sg["e"] - .4) / .4)); al = int(255 * q)
        d.rounded_rectangle((cx - cw / 2, cy, cx + cw / 2, cy + ch), 24, fill=(70, 12, 28, int(225 * q)), outline=(255, 205, 110, al), width=3)
        for dx_ in (-24, 0, 24):
            x_ = cx + dx_; d.polygon([(x_, cy - 10), (x_ + 7, cy), (x_, cy + 10), (x_ - 7, cy)], fill=(255, 205, 110, al))
        half = sg["s"] + (sg["e"] - sg["s"]) * .48
        for j, m in enumerate(misre):
            if j == 0 or T >= half:
                qa = al if j == 0 else int(al * ease((T - half) / .4))
                tdraw(d, cx - tw(d, m, n) / 2, cy + 32 + j * lh, m, n, (255, 225, 150, qa))
    # subtitle
    elif sg["s"] - .1 <= T <= sg["e"] + .35:
        caption = l["text"]
        if G["fmt"] == "short":
            caption, card = short_chunk(caption, T - sg["s"], sg["e"] - sg["s"], BIG_WORDS)
            n = int(W * BIG_SIZE); lines = wrap(d, caption, n, W - 80)
            while len(lines) > 2 and n > 60:
                n -= 4; lines = wrap(d, caption, n, W - 80)
            lh = int(n * 1.3)
            y0 = min(PY + PH + 30 if not KHOJI else G["GROUND"] + 28, H - 230 - lh * len(lines))
            colour = (255, 215, 0, 255) if (card + sg["i"]) % 2 else (255, 255, 255, 255)
            for j, s in enumerate(lines):
                tdraw(d, W / 2 - tw(d, s, n) / 2, y0 + j * lh, s, n, colour, stroke=max(6, n // 15))
        else:
            n = L["SUB"]; lines = wrap(d, caption, n, L["SUBW"] - 40)
            while len(lines) > 2 and n > 20:
                n -= 2; lines = wrap(d, caption, n, L["SUBW"] - 40)
            lh = int(n * 1.45)
            if not KHOJI:                                   # on the big picture: bottom of the picture
                cx = W / 2; y0 = H - lh * len(lines) - 46
            else:
                cx = px + PW / 2; y0 = PY + PH + 14 + (0 if len(lines) > 1 else 22)
            ww = max(tw(d, s, n) for s in lines)
            d.rounded_rectangle((cx - ww / 2 - 20, y0 - 4, cx + ww / 2 + 20, y0 + lh * len(lines) + 10), 16, fill=(0, 0, 0, 175))
            for j, s in enumerate(lines):
                tdraw(d, cx - tw(d, s, n) / 2, y0 + j * lh, s, n, (255, 215, 90, 255) if st == "filmy" else (255, 255, 255, 255))
    # Use the existing goodbye beat for one invitation after the story.
    if sg is G["segs"][-1] and sg["b"] <= T < sg["b"] + 2:
        if G["fmt"] == "short":
            label = "Solved it? Leave a like" if G.get("english") else "सुराग पकड़ लिया? लाइक करो!"
        else:
            label = "Subscribe for the next clue" if G.get("english") else "अगली खोज के लिए सब्सक्राइब करो"
        size = L["SUB"]
        width = tw(d, label, size)
        x = (W - width) / 2
        y = H * 0.68
        d.rounded_rectangle((x - 20, y - 6, x + width + 20, y + size * 1.65), 16, fill=(20, 20, 30, 235))
        tdraw(d, x, y, label, size, (255, 215, 120, 255))
    # end card with sources (after Khoji leaves)
    endt = G["segs"][-1]["b"] + 2.0
    if T > endt and G["sources"]:
        q = ease((T - endt) / .6); ov = Image.new("RGBA", (W, H), (8, 8, 14, int(215 * q))); fr.alpha_composite(ov); d = ImageDraw.Draw(fr, "RGBA")
        n = 44 if G["fmt"] == "long" else 64; t = "See you on the next adventure!" if G.get("english") else "फिर मिलेंगे, अगली खोज में!"; tdraw(d, (W - tw(d, t, n)) / 2, H * .22, t, n, (255, 215, 120, int(255 * q)))
        n2 = 20 if G["fmt"] == "long" else 30; y = H * .22 + n * 2.2
        heading = "Sources:" if G.get("english") else "स्रोत:"
        tdraw(d, (W - tw(d, heading, n2 + 4)) / 2, y, heading, n2 + 4, (230, 230, 230, int(255 * q))); y += n2 * 2
        for s in G["sources"][:6]:
            t = (s.get("name") or s.get("url", "")).replace("⚠ (लिंक नहीं खुला, जाँचें) ", "")
            t = t.split(" (")[0].split(":")[0].strip()[:60]
            tdraw(d, (W - tw(d, t, n2)) / 2, y, t, n2, (210, 210, 210, int(255 * q))); y += n2 * 1.7
    fr = fr.convert("RGB")
    if T < .35 and G["fmt"] == "long":
        fr = Image.blend(Image.new("RGB", (W, H)), fr, T / .35)
    if T > G["total"] - .5:
        fr = Image.blend(fr, Image.new("RGB", (W, H)), cl((T - G["total"] + .5) / .5))
    return fr

def _chunk(args):
    f0, f1, out = args
    L = G["L"]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L['W']}x{L['H']}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(frame(f).tobytes())
    p.stdin.close(); p.wait()
    return out

def render(fmt, lines, voice_files, img_paths, out, cache_dir, sources=(), title="", log=print, workers=None, language="hi-IN",
           clips=None):
    """clips: {picture path: Kaggle clip path} for the pictures that got real motion."""
    segs, end = timeline(lines, [d for _, d in voice_files], layout(fmt)["MOVE_EVERY"], fmt == "short")
    total = end + 2.3 + (4.5 if sources else 0)
    voice, mix = build_audio(segs, total, voice_files)
    prepare(fmt, segs, total, voice, img_paths, cache_dir, list(sources), title)
    G["clips"] = dict(clips or {})
    _shots.clear(); _clips.clear()
    G["english"] = language == "en-IN"
    tmp = tempfile.mkdtemp(prefix="khoj_")
    wav = os.path.join(tmp, "a.wav")
    w = wave.open(wav, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((mix * 30000).astype(np.int16).tobytes()); w.close()
    NF = G["NF"]; workers = workers or max(1, min(8, os.cpu_count() or 1))
    n = max(1, workers * 2); step = (NF + n - 1) // n
    jobs = [(i, min(NF, i + step), os.path.join(tmp, f"c{i:06d}.mp4")) for i in range(0, NF, step)]
    log(f"{fmt}: {NF} frames ({total:.0f} s), {workers} workers")
    with Pool(workers) as pool:
        done = 0
        for _ in pool.imap(_chunk, jobs):
            done += 1; log(f"{fmt}: {done}/{len(jobs)} parts")
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{j[2]}'\n" for j in jobs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    for j in jobs:
        os.remove(j[2])
    return total, segs

def thumbnail(img_path, title, out, cache_dir):
    parts, piv, SZ0 = rig.load(cache_dir)
    W, H = 1280, 720
    im = Image.open(img_path).convert("RGB").resize((W, W)).crop((0, (W - H) // 2, W, (W - H) // 2 + H))
    grad = Image.linear_gradient("L").rotate(90).resize((W, H)); grad = grad.point(lambda v: int(v * .85))
    fr = Image.composite(Image.new("RGB", (W, H)), im, grad).convert("RGBA")
    K = 1.55; SZ = int(SZ0 * K)
    c = Image.new("RGBA", (SZ0, SZ0)); c.alpha_composite(parts["arm"].rotate(-35, center=piv["arm"], resample=Image.BICUBIC))
    for k in ("legl", "legr", "body", "head_WOW_0"):
        c.alpha_composite(parts[k])
    c = c.transpose(Image.FLIP_LEFT_RIGHT).resize((SZ, SZ), Image.LANCZOS)
    fr.alpha_composite(c, (W - SZ + 40, H - SZ + 110))
    d = ImageDraw.Draw(fr)
    title = title.split("|")[0].strip()
    # 19 Dec review: big words read on a phone; up to about 1/6 of the height (120 px of 720), at most 3 lines
    n = 120; lines = wrap(d, title, n, 760)
    while len(lines) > 3 and n > 72:
        n -= 8; lines = wrap(d, title, n, 760)
    y = (H - len(lines) * n * 1.3) / 2
    # 19 Dec side-by-side: the top fact Shorts put big yellow words on a red box ("CHULHA BAND PHIR BHI DHAMAKA?")
    box_w = max(tw(d, s, n) for s in lines) + 60
    d.rounded_rectangle((30, y - n * 0.15, 30 + box_w, y + len(lines) * n * 1.3 + n * 0.1), radius=24, fill=(190, 20, 20))
    for s in lines:
        tdraw(d, 60, y, s, n, (255, 222, 60), stroke=8); y += n * 1.3
    tdraw(d, 50, 28, "सच समझो", 34, (255, 255, 255), stroke=4)
    fr.convert("RGB").save(out, quality=92)
