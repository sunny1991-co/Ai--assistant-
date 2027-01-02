"""What ChatGPT needs to judge our public Shorts (it cannot play YouTube): a sheet of frames with seconds, the spoken words, views.
Owner, 27 Dec: every day a report of ChatGPT on all three channels, what is right and what is wrong. Only public numbers, no analytics: the repo is public.
python handoff_pack.py COMPETE_LOG HANDOFF_WORKTREE [PYTHON_WITH_FASTER_WHISPER]   (COMPETE_LOG = log of lab-compete.yml, lines OURS)"""
import datetime, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HEAR = '''import subprocess, sys, numpy as np
from faster_whisper import WhisperModel
print("(मशीन ने सुनकर लिखा है, कोई-कोई शब्द ग़लत सुना हो सकता है; सही शब्द तस्वीरों पर लिखे हैं)")
for s in WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2).transcribe(np.frombuffer(subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32), language="hi", beam_size=2)[0]: print(f"{s.start:.0f}-{s.end:.0f} s: {s.text.strip()}")
'''
log, out = Path(sys.argv[1]), Path(sys.argv[2]) / "handoff" / "data"; tr = [sys.argv[3], '-c', HEAR] if len(sys.argv) > 3 else None; (out / "video").mkdir(parents=True, exist_ok=True)
NAME = {"sanatan": "भजन और भाग्य", "khoj": "सच समझो", "quiz": "खुला पिटारा"}
sh = lambda *a: subprocess.run(a, check=True, capture_output=True).stdout
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))); V = []; HEAD = {}
for l in log.read_text().splitlines():
    if m := re.match(r"OURS (\w+) \| \{'subs': (\d+), 'total': (\d+), 'n': (\d+)", l): HEAD[m[1]] = m.groups()[1:]
    elif l.startswith("OURS ") and l.count("|") >= 6:
        c, day, views, likes, sec, vid, title = [x.strip() for x in l[5:].split("|", 6)]; V.append(dict(ch=c, day=day, views=int(views.split()[0]), likes=int(likes.split()[0]), sec=int(sec[:-1]), id=vid, title=title.replace("#Shorts", "").strip()))
films = {}                                               # title -> the exact file that was published, out of the history
for c in sh("git", "log", "--since=2026-12-24", "--diff-filter=AM", "--format=%h", "--", *[f"studio/lab/pub/{k}/pass.json" for k in NAME]).decode().split():
    for k in NAME:
        d = f"studio/lab/pub/{k}"
        if f"{d}/pass.json" not in sh("git", "diff-tree", "--no-commit-id", "--name-only", "-r", "--diff-filter=AMR", c).decode(): continue
        t = sh("git", "show", f"{c}:{d}/youtube.txt").decode().splitlines()[0].split(":", 1)[1].strip(); files = sh("git", "show", "--name-only", "--format=", c).decode(); films.setdefault((k, t[:28]), f"{c}:{d}/" + ("long.mp4" if f"{d}/long.mp4" in files else "short.mp4"))
def one(v):
    src = films.get((v["ch"], v["title"][:28])); png = out / "video" / f"{v['id']}.jpg"; txt = png.with_suffix(".txt")
    if not src: return False
    if png.exists() and txt.exists(): return True
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "a.mp4"; f.write_bytes(sh("git", "show", src)); subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(f), "-vf", "fps=1/6:start_time=0,scale=180:102,pad=180:320:0:100" if src.endswith("long.mp4") else "fps=1/2:start_time=0,scale=180:320", f"{t}/%03d.png"], check=True)
        g = sorted(Path(t).glob("*.png")); o = Image.new("RGB", (8 * 184, (len(g) + 7) // 8 * 324)); dr = ImageDraw.Draw(o); font = ImageFont.load_default(20)
        for i, p in enumerate(g): o.paste(Image.open(p), (i % 8 * 184, i // 8 * 324)); dr.text((i % 8 * 184 + 5, i // 8 * 324 + 3), f"{i*(6 if src.endswith('long.mp4') else 2)} s", fill="yellow", stroke_width=3, stroke_fill="black", font=font)
        o.save(png, quality=82); txt.write_text(sh(*tr, str(f)).decode() if tr else "(शब्द तस्वीरों में लिखे हैं)\n")
    return True
with ThreadPoolExecutor(3) as e: ok = list(e.map(one, V))
old = {}; prev = [p for p in sorted(out.glob("20*.md")) if p.stem < f"{now:%F}"]
if prev: old = {m[1]: int(m[2]) for m in re.finditer(r"shorts/([\w-]{11})\S* \| (\d+)", prev[-1].read_text())}
L = [f"# हमारी videos, {now:%d %b %Y, %H:%M} IST", "", "| Channel | Subscribers | कुल views | Videos |", "|---|---|---|---|"] + [f"| {NAME[k]} | {' | '.join(HEAD[k])} |" for k in NAME if k in HEAD]
L[1:1] = ["", "इस file में तीनों channels की सारी public videos हैं। Views और subscribers YouTube से, जाँच के दिन के।"]
import csv
H = list(csv.DictReader(open(Path(__file__).resolve().parents[1] / "daily" / "stats.csv")))
L += ["", "## Subscribers और views का हिसाब", "| तारीख, समय IST | Channel | Subscribers | कुल views |", "|---|---|---|---|"] + [f"| {r['date']} {r['time_ist']} | {NAME[r['channel']]} | {r['subs']} | {r['views']} |" for r in H[-21:]]
L += ["", "## हर channel एक नज़र में", "| Channel | बीच वाली video के views | सबसे ज़्यादा चली | सबसे कम चली |", "|---|---|---|---|"]
for k in NAME:
    q = sorted([v for v in V if v["ch"] == k], key=lambda v: v["views"])
    if q: L.append(f"| {NAME[k]} | {q[len(q)//2]['views']} | " + "; ".join(f"{v['title'][:45].replace('|', '/')} ({v['views']})" for v in q[:-4:-1]) + " | " + "; ".join(f"{v['title'][:45].replace('|', '/')} ({v['views']})" for v in q[:2]) + " |")
for k in NAME:
    L += ["", f"## {NAME[k]}", "| तारीख | Video | Views | कल से | Likes | लंबाई | तस्वीरें और शब्द |", "|---|---|---|---|---|---|---|"]
    for v, y in zip(V, ok):
        if v["ch"] == k: L.append(f"| {v['day']} | {v['title'].replace('|', '/')} https://youtube.com/shorts/{v['id']} | {v['views']} | {'+%d' % (v['views'] - old[v['id']]) if v['id'] in old else '-'} | {v['likes']} | {v['sec']} s | " + (f"[तस्वीरें](video/{v['id']}.jpg) · [शब्द](video/{v['id']}.txt)" if y else "-") + " |")
(out / f"{now:%F}.md").write_text("\n".join(L) + "\n"); (out / "TODAY.md").write_text("\n".join(L) + "\n"); print(sum(ok), "of", len(V), "with pictures", list(films)[:12])
