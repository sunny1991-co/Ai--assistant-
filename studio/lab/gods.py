"""Pictures for भजन और भाग्य from its own account (never YouTube).  python studio/lab/gods.py OUT"""
import io, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages

A = Path(__file__).resolve().parents[1] / "assets"
F = Path(__file__).resolve().parent / "razai/fix"
SAME = (" The same two small children as in the reference picture: the same round childlike faces, the same big eyes, the same crown with two peacock feathers, the same pink saree, pink flower and braid. "
        "Same painted devotional style, same marble palace terrace in winter mist. All hands with five fingers. Dry cheeks, no tears. No text.")
AIR = " High-end 3D animated feature film look, warm golden light, rich detail, cinematic, vertical picture, no text, no letters."
MAN = "An Indian man of about thirty-five with short black hair and a short beard, bare chest and bare shoulders, no shirt, no blouse; he wears only a plain WHITE cotton dhoti tied at the waist and a narrow plain saffron cotton towel (gamcha) hanging straight over one shoulder, a sacred thread across his chest. "
import json; DAY = Path(__file__).resolve().parent / "day"; Q = json.loads((DAY / "quiz.json").read_text())     # the train scenes, when the channel's own account has no pictures left today
SHOTS = {"gopal": ("gopal-c3.jpg", "The same baby Krishna, Laddu Gopal, as in the reference picture: the same round smiling baby face, big dark eyes, light blue skin, curly black hair, the same golden crown with exactly ONE peacock feather that stands upright and is fastened to the crown on the left side, the white and red tilak, golden earrings, necklaces and armlets, a yellow silk dhoti. He sits cross-legged on a small carved golden throne with a red cushion, the right hand holds one round yellow laddoo near his cheek, the left hand rests on the edge of a brass bowl full of laddoos in his lap. Whole body in the picture, seen from the front. Exactly two arms and two hands, five fingers each, two feet. Flower garlands and a bright temple garden with soft morning light behind. Indian devotional calendar painting, rich detail. No text, no letters.")}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, (ref, text) in SHOTS.items():
    for i in (2, 3, 4):
        for _ in range(3):
            try:
                form = {"prompt": text, "width": "768", "height": "1344", "seed": str(7000 + 61 * i)}
                for k, r in enumerate(ref.split("+") if ref else []): form[f"input_image_{k}"] = (DAY / "ref" / r).read_bytes()
                Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
