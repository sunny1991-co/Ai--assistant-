"""Test only: calm real motion for the laddoo pictures on the free Hugging Face runs.  python studio/lab/hfl/clips.py OUT"""
import io, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import hf_clip
from huggingface_hub import HfApi
from PIL import Image, ImageOps
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); here = Path(__file__).resolve().parents[1] / "move"
want = [int(x) for x in (Path(__file__).parent / "go.txt").read_text().split("\n")[0].split()]
STILL = " Small calm movement only. The camera stays almost still. Same face, same crown, same hands, nothing appears or disappears."
SAY = {1: "The mother in the red saree looks at the empty plate, blinks, and slowly turns her head a little in surprise.", 2: "The little monkey god blinks twice and innocently shakes his head a little from side to side: no.",
       4: "The little monkey god smiles and blinks, the curtain and leaves move softly in the wind.", 6: "The little monkey god keeps looking lovingly at his small friend and keeps feeding him the orange laddoo. The small monkey happily chews with closed eyes the whole time. Nobody looks at the camera. Sunlight flickers through the leaves.",
       7: "The little monkey god blinks his big shining eyes, smiles softly and lifts the round orange laddoo a little.", 8: "The mother and the little monkey god hug, both smile with closed eyes, she strokes his back slowly, golden light flickers."}
def q():
    r = []
    for t in hf_clip.tokens():
        try: x = HfApi(token=t).get_zero_gpu_quota(); r.append((x.base, x.remaining))
        except Exception as e: r.append((type(e).__name__, str(e)[:80]))  # noqa: BLE001,E701
    return r
print("HEARD quota", q(), "plan", [n for _, n in hf_clip.plan()], flush=True); jobs = []
for k in want:
    b = io.BytesIO(); ImageOps.fit(Image.open(here / f"ladoo-{k}.webp").convert("RGB"), (480, 832), Image.LANCZOS).save(b, "JPEG", quality=95); jobs.append((str(k), b.getvalue(), SAY[k] + STILL))
r = hf_clip.run(jobs, out, time.monotonic() + 14 * 60)
for n, c in r["clips"].items(): print("HEARD clip", n, json.dumps(c)[:300], flush=True)
print("HEARD quota", q(), r.get("error"), flush=True)
