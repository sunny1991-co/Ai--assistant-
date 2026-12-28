"""The look for small faults: every shot of a FINISHED film, three pictures each (start, middle, end), nine shots a sheet.
python smallfaults.py FILM.mp4 OUTDIR   -> OUTDIR/sheet-01.jpg ... and OUTDIR/list.md, a table to fill in, one line a shot.
Every shot is asked the ten questions of studio/lab/daily/SMALL_FAULTS.md; kasauti.py refuses a film without the finding "small_faults"."""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
f, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
for old in out.glob("sheet-*.jpg"): old.unlink()
D = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
W, H = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", f]).decode().strip().split(",")[:2])
log = subprocess.run(["ffmpeg", "-nostdin", "-i", f, "-an", "-vf", "scale=320:-2,select='gt(scene,0.2)',showinfo", "-f", "null", "-"], capture_output=True, text=True).stderr
cuts = [0.0]
for t in map(float, re.findall(r"pts_time:([\d.]+)", log)):
    if t - cuts[-1] > .4: cuts.append(t)
ends = cuts[1:] + [D]; shots = []
for a, b in zip(cuts, ends):                                  # a soft change is not found as a cut: nothing longer than 5 s without its own look
    n = max(1, int((b - a) // 5) + (1 if (b - a) % 5 > 1 and b - a > 5 else 0)); shots += [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
w = 640 if W > H else 300
def row(i):
    a, b = shots[i]; m = min(.12, (b - a) / 4); ts = [a + m, (a + b) / 2, b - m]; ins = sum((["-ss", f"{t:.2f}", "-i", f] for t in ts), [])
    v = ";".join(f"[{k}:v]scale={w}:-2,drawtext=text='{i + 1}  {int(t // 60)}\\:{t % 60:04.1f}':fontsize=26:fontcolor=yellow:borderw=2:x=8:y=8[p{k}]" for k, t in enumerate(ts))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *ins, "-filter_complex", v + ";[p0][p1][p2]hstack=3[o]", "-map", "[o]", "-frames:v", "1", str(out / f"r{i:03d}.png")], check=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(row, range(len(shots))))
rows = sorted(out.glob("r*.png")); per = 4 if W > H else 3
for k in range(0, len(rows), per):
    subprocess.run(["montage", *map(str, rows[k:k + per]), "-tile", "1x", "-geometry", "+2+2", str(out / f"sheet-{k // per + 1:02d}.jpg")], check=True)
for r in rows: r.unlink()
(out / "list.md").write_text("| no. | from | to | what is seen | fault (or none) | repaired |\n|---|---|---|---|---|---|\n" + "".join(f"| {i + 1} | {a:.1f} | {b:.1f} | | | |\n" for i, (a, b) in enumerate(shots)))
print(len(shots), "shots,", len(range(0, len(rows), per)), "sheets")
