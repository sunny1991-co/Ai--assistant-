"""Fetch what an earlier Kaggle clip job left behind, without a new job.  python get.py STUDIO_OF_MAIN OUT"""
import subprocess, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import gpu_clip
slug = (Path(__file__).parent / "slug.txt").read_text().strip(); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for n, (user, env) in enumerate(gpu_clip.accounts()):
    h = f"{user}/{slug}"
    for _ in range(20):
        r = subprocess.run(["kaggle", "kernels", "status", h], capture_output=True, text=True, env={**__import__("os").environ, **env}, timeout=90)
        s = [x for x in gpu_clip.hide(r.stdout + r.stderr, user).splitlines() if "status" in x][-1:]; print("HEARD account", n, s, flush=True)
        if not s or "running" not in s[0].lower(): break
        time.sleep(45)
    r = subprocess.run(["kaggle", "kernels", "output", h, "-p", str(out)], capture_output=True, text=True, env={**__import__("os").environ, **env}, timeout=600)
    got = sorted(p.name for p in out.glob("*")); print("HEARD files", got, gpu_clip.hide(r.stderr[-300:], user) if not got else "", flush=True)
    if (out / "report.json").exists(): print("HEARD", (out / "report.json").read_text().replace("\n", "")[:2500])
    for p in out.glob("*.log"): print("HEARD log", gpu_clip.hide(p.read_text()[-1500:], user).replace("\n", " ")); 
    if list(out.glob("*.mp4")): break
    for p in out.glob("*"): p.unlink()
