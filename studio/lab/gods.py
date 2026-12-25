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
SHOTS = {"tug": ("r4.jpg", "New scene: the little blue boy and the little girl stand on the terrace and pull one red quilt with gold stars between them, tug of war, both lean back. The girl on the left is annoyed, brows down, mouth a little open. "
                 "The boy on the right laughs. He wears a shiny golden kurta with long sleeves and a yellow dhoti, no bare chest. Both whole bodies in the picture, space on both sides." + SAME),
         "radha": ("r4.jpg", "New scene: close picture of the little girl alone from the waist up, she looks at the viewer's side with a pleading pout, both hands held out, palms up. She is a small child of six with a round face, chubby cheeks and big eyes, exactly the girl of the reference picture. The boy is not in the picture." + SAME),
         "mat": ("r4.jpg", "The boy now sits turned a little towards the viewer, his whole face with both eyes and the whole mouth visible, worried, one hand reaching out to the girl. The girl beside him covers her eyes with both hands and sulks." + SAME)}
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
