"""A made clip turned into a moving painted picture, on the processor only (owner, 30 Dec: like the drawn films, little GPU).  python painted.py IN.mp4 OUT.mp4 [seconds]"""
import cv2, subprocess, sys, numpy as np
rng = np.random.default_rng(3); PAPER = cv2.GaussianBlur(rng.normal(0, 1, (1080, 1920)).astype(np.float32), (0, 0), 1.3); PAPER = 1 + .035 * PAPER / PAPER.std()
def paint(f, last=[None]):
    g = cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA)
    for _ in range(4): g = cv2.bilateralFilter(g, 9, 26, 9)
    k = cv2.edgePreservingFilter(g, flags=1, sigma_s=28, sigma_r=.32).astype(np.float32)
    v = k.max(2); s = 30.0; st = (np.floor(v / s) + .5 + .5 * np.tanh(5 * (v / s - np.floor(v / s) - .5)) / np.tanh(2.5)) * s       # soft steps of light
    y = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype(np.float32); var = cv2.GaussianBlur((y - cv2.GaussianBlur(y, (0, 0), 9)) ** 2, (0, 0), 9); w = np.clip((np.sqrt(np.maximum(var, 0)) - 5) / 14, 0, 1) * .5   # none in calm sky and walls
    k *= ((1 - w) + w * st / np.maximum(v, 1))[..., None]; m = k.mean(2, keepdims=True); k = np.clip(m + (k - m) * 1.12, 0, 255)
    d = cv2.GaussianBlur(y, (0, 0), 1.1) - .985 * cv2.GaussianBlur(y, (0, 0), 2.3); e = cv2.GaussianBlur(np.where(d > 0, 1, 1 + np.tanh(.15 * d)).astype(np.float32), (0, 0), .6)
    if last[0] is not None: e = .6 * e + .4 * last[0]                       # lines do not tremble
    last[0] = e; o = k * np.clip(e, .3, 1)[..., None]
    return np.clip(cv2.resize(o, (1920, 1080), interpolation=cv2.INTER_CUBIC) * PAPER[..., None], 0, 255).astype(np.uint8)
if __name__ == "__main__":
    cv2.setNumThreads(1); a, b = sys.argv[1:3]; n = int(24 * float(sys.argv[3])) if len(sys.argv) > 3 else 10 ** 6; r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a, "-vf", "fps=24,scale=1920:1080", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    o = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", "-threads", "1", "-pix_fmt", "yuv420p", b], stdin=subprocess.PIPE)
    for _ in range(n):
        q = r.stdout.read(1920 * 1080 * 3)
        if len(q) < 1920 * 1080 * 3: break
        o.stdin.write(paint(np.frombuffer(q, np.uint8).reshape(1080, 1920, 3)).tobytes())
    o.stdin.close(); o.wait(); r.kill()
