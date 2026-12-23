"""Test only: the planet picture again, and real motion for the Kumbh Short.  python studio/lab/kumbh2.py DIR (has k-<i>-0.jpg)"""
import io, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageOps
import hf_clip, makeover_stages

D = Path(sys.argv[1])
SKY = ("Two different worlds side by side in deep space. On the left Earth's Moon: a plain grey-white full moon with dark lava seas and craters, no stripes at all, glowing silver. On the right, a little "
       "behind it, the planet Jupiter: brown, orange and cream cloud bands and the Great Red Spot. A thin line of golden light between them, countless stars, a soft blue and violet nebula filling the whole "
       "picture from edge to edge. Photorealistic space photograph, vertical composition, both in the upper middle. No text, no letters, no logos.")
for k in (1, 2):
    for _ in range(3):
        try:
            form = {"prompt": SKY, "width": "768", "height": "1344", "seed": str(9100 + 31 * k)}
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(D / f"k-2-{k}.jpg", quality=95)
            print("picture 2", k, "ok", flush=True); break
        except Exception as exc:  # noqa: BLE001
            print("picture 2", k, str(exc)[:110], flush=True)
            os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
STILL = " The camera moves slowly and smoothly. Same faces, same hands, nothing appears or disappears."
MOVES = [(0, "Glowing blue starry water pours steadily from the golden pot, sparkling as it falls, his long hair and cloth move in the wind, the Milky Way drifts slowly."),
         (3, "The two men laugh warmly and shake hands, nodding, the marigold garlands sway a little, sunbeams with floating dust."),
         (4, "Mist flows slowly between the trees, the man breathes and turns his eyes thoughtfully to the side, then down."),
         (5, "The small flame of the oil lamp flickers in the wind, warm light dances on the bark, the leaves move, fireflies float."),
         (6, "Lord Shiva sits perfectly calm with closed eyes, his chest breathes slowly, his long hair moves gently in the wind, the golden halo glows softly, stars twinkle."),
         (1, "Moonlight glitters on the moving river water, the small floating lamps drift and flicker, thin clouds pass the moon.")]
jobs = []
for i, text in MOVES:
    b = io.BytesIO(); ImageOps.fit(Image.open(D / f"k-{i}-0.jpg"), (480, 832), Image.LANCZOS).save(b, "JPEG", quality=94)
    jobs.append((f"k-{i}", b.getvalue(), text + STILL))
print("clip plan", [n for _, n in hf_clip.plan()], flush=True)
r = hf_clip.run(jobs, D / "clips", time.monotonic() + 8 * 60)
for n, c in r["clips"].items():
    print("clip", n, c.get("ok"), str(c.get("error", ""))[:120], flush=True)
