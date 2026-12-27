"""dissolve.py FILM_DIR IN OUT [frames]: every hard cut of a film.py film becomes a soft change (owner, 27 Dec: "ek dam change na ho").
Reads the finished shots d0.mp4, d1.mp4 ... for the cut places; the last picture of a shot fades out over the first frames of the next."""
import subprocess, sys, numpy as np
d, i, o = sys.argv[1:4]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 11
W_, H_ = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", i], text=True).strip().split(",")[:2])
L = [l.split("'")[1] for l in open(f"{d}/l.txt")]; cut, t = set(), 0
for f in L[:-1]:
    t += int(subprocess.check_output(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f"{d}/{f}"]).split(b",")[0]); cut.add(t)
R = subprocess.Popen(["ffmpeg", "-v", "error", "-i", i, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
W = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W_}x{H_}", "-r", "30", "-i", "-", "-i", i, "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", o], stdin=subprocess.PIPE)
k = 0; old = prev = None; left = 0; S = W_ * H_ * 3
while len(b := R.stdout.read(S)) == S:
    f = np.frombuffer(b, np.uint8)
    if k in cut: old, left = prev, n
    out = f
    if left:
        x = left / (n + 1); x = x * x * (3 - 2 * x); out = (f.astype(np.float32) * (1 - x) + old * np.float32(x)).astype(np.uint8); left -= 1
    W.stdin.write(out.tobytes()); prev = f; k += 1
W.stdin.close(); W.wait(); print("ok", o, k, "frames,", len(cut), "soft changes")
