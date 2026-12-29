"""Every line of a film spoken a little faster, slow lines more than quick ones, pitch kept (owner, 30 Dec: the story must not feel slow). In the work folder: seg-speed100.json -> vf/*.wav + seg.json (6th value = how much faster)."""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
J = json.load(open("seg-speed100.json")); os.makedirs("vf", exist_ok=True); P = .15
def one(k):
    x = J[k]; key, w, a, b, txt = x[:5]; r = len(txt.split()) / (b - a) * 60; f = round(min(1.17, max(1.04, 1.10 * (180 / r) ** .35)), 3); s = max(0, a - P); o = f"vf/{k:03d}.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{s:.3f}", "-t", f"{b - s + P:.3f}", "-i", w, "-af", f"atempo={f}", o], check=True)
    return [key, o, round((a - s) / f, 3), round((b - s) / f, 3), txt, f]
with ThreadPoolExecutor(4) as p: R = list(p.map(one, range(len(J))))
json.dump(R, open("seg.json", "w"), ensure_ascii=False); d = sum(x[3] - x[2] for x in R); print("words/min", round(sum(len(x[4].split()) for x in R) / d * 60), "voice", round(d, 1), "s; faster", min(x[5] for x in R), "-", max(x[5] for x in R))
