"""Clips that Kaggle finished after we had stopped waiting: every notebook named *cine* of the last two days on each of our accounts is looked at and its mp4s are taken.  python harvest.py OUT"""
import csv, io, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(sys.argv[1]); base = {k: v for k, v in os.environ.items() if not k.startswith("KAGGLE_")}
def look(w):
    u, t = os.environ.get("KAGGLE_USERNAME_" + w, ""), os.environ.get("KAGGLE_API_TOKEN_" + w, "")
    if not t: return [f"HEARD {w}: no key"]
    home = OUT / ("home-" + w); home.mkdir(parents=True, exist_ok=True)
    env = {**base, "HOME": str(home), "KAGGLE_USERNAME": u, ("KAGGLE_KEY" if re.fullmatch(r"[0-9a-f]{32}", t) else "KAGGLE_API_TOKEN"): t}; go = lambda *a: subprocess.run(["kaggle", "kernels", *a], capture_output=True, text=True, timeout=400, env=env)
    r = go("list", "-m", "--page-size", "40", "--sort-by", "dateRun", "--csv"); s = []
    if r.returncode: return [f"HEARD {w}: list failed " + r.stderr[-150:].replace(u, "<user>")]
    rows = [x for x in csv.DictReader(io.StringIO(r.stdout[r.stdout.find("ref,"):])) if re.search(r"cine", x["ref"])][:14]
    for x in rows:
        h = x["ref"]; st = go("status", h).stdout.lower(); st = (re.findall(r"kernelworkerstatus\.(\w+)", st) or ["?"])[0]; got = []
        if st in ("complete", "error", "cancel_acknowledged"):
            d = OUT / w / h.split("/")[1]; d.mkdir(parents=True, exist_ok=True); go("output", h, "-p", str(d)); got = [f.name for f in d.rglob("*.mp4") if f.stat().st_size > 20000]
            for f in d.rglob("*.mp4"): (OUT / "all").mkdir(exist_ok=True); shutil.copy(f, OUT / "all" / f"{h.split('/')[1]}__{f.name}")
        s.append(f"HEARD {w} {h.split('/')[1]} {x.get('lastRunTime', '')[:16]} {st} {' '.join(got)}")
    return s or [f"HEARD {w}: nothing named cine"]
with ThreadPoolExecutor(4) as p:
    for r in p.map(look, ["KHOJ", "QUIZ", "SANATAN", "COMMON"]): print("\n".join(r), flush=True)
