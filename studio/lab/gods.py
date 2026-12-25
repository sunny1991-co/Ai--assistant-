"""Test only: two Pandit ji faces for the owner to choose from (never YouTube).  python studio/lab/gods.py OUT"""
import io, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages

A = Path(__file__).resolve().parents[1] / "assets"
LOOK = (" Indian devotional calendar painting style, highly detailed 3D animated film character, warm golden lamp light from the left, rich saffron and gold colours, "
        "shallow depth of field, vertical picture, waist up, he faces the viewer, mouth closed, kind eyes, both hands clearly drawn with five fingers. Invented person. No text.")
SHOTS = {"pandit-a": (None, "A kind Indian pandit astrologer of about sixty with a short white beard, white hair tied back, saffron tilak on the forehead, rudraksha beads, cream kurta with a saffron shawl, sitting behind a low wooden desk with an open old almanac and a burning brass diya, behind him a softly lit temple room." + LOOK),
         "pandit-b": (None, "A cheerful Indian pandit astrologer of about fifty with a grey moustache, clean chin, white cap-less short hair with a small shikha, sandalwood tilak, rudraksha beads, bright saffron kurta, sitting on a ghat terrace at dawn with a brass astrolabe and a diya before him, stars fading in the sky behind." + LOOK)}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, (ref, text) in SHOTS.items():
    for i in (1, 2):
        for _ in range(3):
            try:
                form = {"prompt": text, "width": "768", "height": "1344", "seed": str(7000 + 61 * i)}
                if ref: form["input_image_0"] = (A / ref).read_bytes()
                Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
