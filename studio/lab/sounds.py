"""Real CC0 sounds of Freesound for a film.  sounds.py OUT   (reads sounds.json)"""
import json, os, sys, urllib.request
sys.path.insert(0, "studio"); import stock
out = sys.argv[1]; os.makedirs(out, exist_ok=True); used = {}
for name, w in json.load(open("studio/lab/sounds.json")).items():
    if name == "_": continue
    words = w[0].split(); hits = []
    while words and not hits:
        try: hits = stock.sounds(" ".join(words))
        except Exception as e: print(name, type(e).__name__); break
        words = words[:-1]
    for k, (page, mp3, sec) in enumerate(hits[:3]):
        try: open(f"{out}/{name}-{k}.mp3", "wb").write(urllib.request.urlopen(urllib.request.Request(mp3, headers={"User-Agent": stock.USER_AGENT}), timeout=40).read()); used[f"{name}-{k}"] = page; print(name, k, round(sec, 1), page, flush=True)
        except Exception as e: print(name, k, type(e).__name__)
json.dump(used, open(f"{out}/sources.json", "w"), indent=1)
