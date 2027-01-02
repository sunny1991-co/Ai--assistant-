"""Clips that Kaggle finished after we had stopped waiting: every notebook named *cine* of the last two days on each of our accounts is looked at and its mp4s are taken.  python harvest.py OUT"""
import csv, io, json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT = Path(sys.argv[1]); WANT = json.loads((Path(__file__).parent / "harvest.txt").read_text()); DONE = set()      # {"match": regex of notebooks, "need": [clips]}: looked at every 4 minutes until all are there
base = {k: v for k, v in os.environ.items() if not k.startswith("KAGGLE_")}
def look(w):
    u, t = os.environ.get("KAGGLE_USERNAME_" + w, ""), os.environ.get("KAGGLE_API_TOKEN_" + w, "")
    if not t: return [f"HEARD {w}: no key"]
    home = OUT / ("home-" + w); home.mkdir(parents=True, exist_ok=True)
    env = {**base, "HOME": str(home), "KAGGLE_USERNAME": u, ("KAGGLE_KEY" if re.fullmatch(r"[0-9a-f]{32}", t) else "KAGGLE_API_TOKEN"): t}; go = lambda *a: subprocess.run(["kaggle", "kernels", *a], capture_output=True, text=True, timeout=400, env=env)
    r = go("list", "-m", "--page-size", "40", "--sort-by", "dateRun", "--csv"); s = []
    if r.returncode: return [f"HEARD {w}: list failed " + r.stderr[-150:].replace(u, "<user>")]
    rows = [x for x in csv.DictReader(io.StringIO(r.stdout[r.stdout.find("ref,"):])) if re.search(WANT["match"], x["ref"]) and x["ref"] not in DONE][:14]
    for x in rows:
        h = x["ref"]; st = go("status", h).stdout.lower(); st = (re.findall(r"kernelworkerstatus\.(\w+)", st) or ["?"])[0]; got = []
        if st in ("complete", "error", "cancel_acknowledged"):
            d = OUT / w / h.split("/")[1]; d.mkdir(parents=True, exist_ok=True); go("output", h, "-p", str(d)); got = [f.name for f in d.rglob("*") if f.suffix in (".mp4", ".jpg") and f.stat().st_size > 20000]
            for f in [x for x in d.rglob("*") if x.suffix in (".mp4", ".jpg")]: (OUT / "all").mkdir(exist_ok=True); shutil.copy(f, OUT / "all" / f"{h.split('/')[1]}__{f.name}")
            DONE.add(h)
        s.append(f"HEARD {w} {h.split('/')[1]} {x.get('lastRunTime', '')[:16]} {st} {' '.join(got)}")
    return s or [f"HEARD {w}: nothing named cine"]
t0 = time.monotonic(); have = set()
while time.monotonic() - t0 < 330 * 60:
    with ThreadPoolExecutor(4) as p: R = [x for r in p.map(look, ["KHOJ", "QUIZ", "SANATAN", "COMMON"]) for x in r]
    now = {f.name.split("__")[1][:-4] for f in (OUT / "all").iterdir()} if (OUT / "all").exists() else set()
    if now != have:
        have = now; print("\n".join(R), flush=True); subprocess.run("tar cf ../harvest.tar * && gh release upload lab-channels ../harvest.tar --clobber -R \"$GITHUB_REPOSITORY\"", shell=True, cwd=OUT / "all")
        print(f"HEARD {(time.monotonic() - t0) / 60:.0f} min have", sorted(have), "missing", sorted(set(WANT["need"]) - have), flush=True)
    (OUT / "kaggle-state.txt").write_text(time.strftime("%F %T UTC\n", time.gmtime()) + "\n".join(R) + "\n")      # a running job's log cannot be read from outside: the state goes up as a file
    subprocess.run('gh release upload lab-channels kaggle-state.txt --clobber -R "$GITHUB_REPOSITORY"', shell=True, cwd=OUT)
    if set(WANT["need"]) <= have: break
    time.sleep(180)
