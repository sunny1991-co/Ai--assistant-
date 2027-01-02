"""Motion, step 1: as many clips of the waiting batches as the free Hugging Face seconds allow (the channel's own
account, then its small share of the common one); Kaggle makes only the rest.  python hf_first.py CHANNEL OUT"""
import base64, io, json, os, sys, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
import hf_clip
from PIL import Image
ch, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
day = Path(__file__).resolve().parents[1] / "day"; J = json.loads((day / f"{ch}-cine.json").read_text()); jobs = []
for b in J["now"].split():
    if b in (J.get("get") or {}): continue                 # already made on Kaggle, only to be fetched
    for name, text in J[b].items():
        f = io.BytesIO(); Image.open(day / "p" / f"{name}.webp").convert("RGB").save(f, "JPEG", quality=95); jobs.append((name, f.getvalue(), text + J["tail"]))
print("HEARD plan", [n for _, n in hf_clip.plan()], "of", len(jobs), flush=True)
def quota():
    from huggingface_hub import HfApi
    r = []
    for t in hf_clip.tokens():
        try: x = HfApi(token=t).get_zero_gpu_quota(); r.append((x.base, x.remaining))
        except Exception as e: r.append(type(e).__name__)  # noqa: BLE001,E701
    return r
print("HEARD quota before", quota(), flush=True)
r = hf_clip.run(jobs, out, time.monotonic() + 25 * 60); done = [n for n, c in r["clips"].items() if c.get("ok")]
print("HEARD", json.dumps(r)[:4000], flush=True)
print("HEARD quota after", quota(), flush=True)
with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as o: o.write("done=" + " ".join(done) + "\n")
