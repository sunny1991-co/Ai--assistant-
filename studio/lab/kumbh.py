"""Test only: two new pictures for the Kumbh Short, two tries each.  python studio/lab/kumbh.py OUT"""
import io, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages

LOOK = (" Photorealistic cinematic film still, rich deep blue and warm gold colours, volumetric light, natural skin, correct hands with five fingers, vertical composition, all faces in the upper third of the frame, "
        "the lower half simple and dark. No text, no letters, no numbers, no logos.")
MAN = "a handsome Indian man of thirty with short black hair and a light beard, in a simple indigo kurta"
PICS = {"d": "Medium shot in a rainy evening Indian street: " + MAN + " kindly holds one black umbrella over an old Indian man with white hair and white kurta and smiles at him, he himself gets wet in the rain, warm shop lights behind.",
        "e": "Medium close shot at night: " + MAN + " sits alone in a dark room and holds one single mobile phone to his right ear, his left hand rests on his knee, he waits in vain, deeply sad eyes with a tear, slightly bent head, "
             "cold blue moonlight from the window, one small warm lamp far behind."}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for k in PICS:
    for s in (1, 2):
        for _ in range(3):
            try:
                form = {"prompt": PICS[k] + LOOK, "width": "768", "height": "1344", "seed": str(7300 + ord(k) + s)}
                Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"k-{k}{s}.jpg", quality=95)
                print("picture", k, s, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print("picture", k, str(exc)[:110], flush=True)
                if "429" in str(exc):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
