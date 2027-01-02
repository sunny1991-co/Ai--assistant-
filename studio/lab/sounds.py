"""Real CC0 sounds of Freesound for a film.  sounds.py OUT   (reads sounds.json); all names at once, what does not answer is left out."""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "studio"); import stock
out = sys.argv[1]; os.makedirs(out, exist_ok=True); used = {}; T0 = time.time()
short = lambda req, timeout=0: urllib.request.urlopen(req, timeout=20)
def get(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": stock.USER_AGENT}), timeout=20); b = b""; end = time.time() + 45
    while time.time() < end:
        c = r.read(65536)
        if not c: break
        b += c
    return b
def one(item):
    name, w = item; words = w[0].split(); hits = []
    for turn in range(4):
        try: hits = stock.sounds(" ".join(words), opener=short)
        except Exception as e: print(name, "search", type(e).__name__, getattr(e, "code", ""), round(time.time() - T0), flush=True); time.sleep(3); continue
        if hits or len(words) < 2: break
        words = words[:-1]
    for k, (page, mp3, sec) in enumerate([h for h in hits if h[2] < 200][:2]):
        try:
            b = get(mp3)
            if len(b) > 4000: open(f"{out}/{name}-{k}.mp3", "wb").write(b); used[f"{name}-{k}"] = page; print(name, k, round(sec, 1), page, round(time.time() - T0), flush=True)
        except Exception as e: print(name, k, type(e).__name__, round(time.time() - T0), flush=True)
with ThreadPoolExecutor(4) as p: list(p.map(one, [x for x in json.load(open("studio/lab/sounds.json")).items() if x[0] != "_"]))
json.dump(used, open(f"{out}/sources.json", "w"), indent=1)
