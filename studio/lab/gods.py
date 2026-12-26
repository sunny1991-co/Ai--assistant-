"""Test only: quilt film, the same faces and clothes in every scene (never YouTube).  python studio/lab/gods.py OUT"""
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
SHOTS = {"arghya": (None, MAN + "He stands waist deep in the river Ganga at sunrise, seen from the side, and offers water to the rising sun: with both hands he holds a small copper pot high in front of his forehead and a thin stream of water falls from it. Golden light, birds, ghats in the mist. All hands with five fingers." + AIR),
         "arghya2": (None, MAN + "He stands in the river Ganga at sunrise, the water up to his thighs, seen from the side with some space around him, his arms are stretched forward and hold a small copper pot from which water pours into the river. Golden rising sun, birds, old ghats. All hands with five fingers." + AIR),
         "vrish3": (None, "Exactly two Indian men stand face to face in a small lamp lit shop, no table between them. The man on the left in a white shirt and the man on the right in an olive shirt hold the SAME small bundle of bank notes between them with their right hands, the friend on the right gives it back; both smile with relief, their left arms hang down. Nothing floats in the air. The notes have no readable print. All hands with five fingers." + AIR),
         "budh": (None, "Outer space: a tiny grey planet slides behind the huge blazing golden sun and almost disappears in its glare, only a thin shining rim of the small planet is visible, dramatic light rays, deep blue star sky, mysterious. No people." + AIR),
         "ghadi": (None, "An old brass pocket watch lies open on an ancient Indian almanac with circles and star drawings, both hands of the watch point straight up to noon, bright midday sun ray falls on it, rudraksha beads beside it. No readable letters. No people." + AIR)}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, (ref, text) in SHOTS.items():
    for i in (1, 2, 3):
        for _ in range(3):
            try:
                form = {"prompt": text, "width": "768", "height": "1344", "seed": str(7000 + 61 * i)}
                if ref: form["input_image_0"] = (F / ref).read_bytes()
                Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
