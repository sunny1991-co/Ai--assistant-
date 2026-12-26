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
if os.environ.get('CF_ACCOUNT_ID_2'):       # खुला पिटारा: the owner's own account, never the bhajan channel's
    os.environ['CF_ACCOUNT_ID'], os.environ['CF_API_TOKEN'] = os.environ['CF_ACCOUNT_ID_2'], os.environ['CF_API_TOKEN_2']
import json; DAY = Path(__file__).resolve().parent / "day"; Q = json.loads((DAY / "quiz.json").read_text())     # the train scenes, when the channel's own account has no pictures left today
SHOTS = {k: (v[0] or None, v[1] + Q["tail"]) for k, v in Q["pics"].items() if k in Q["todo"]}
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
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
