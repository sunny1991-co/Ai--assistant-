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
SHOTS = {"shani": (None, "A majestic black stone idol of Lord Shani with calm face, golden crown and marigold garlands in a dark temple shrine, rows of burning oil lamps in front, blue night light and golden sparks, dramatic light rays. All hands with five fingers." + AIR),
         "meen": (None, "A happy young Indian father and mother sit on a courtyard cot at home with their little son and daughter, all four laugh together over a paper boat, evening sun. All hands with five fingers." + AIR),
         "kumbh": (None, "A cheerful Indian shopkeeper of forty in a blue shirt behind his wooden desk lifts a finished stack of files with a proud relieved smile, desk lamp, small office. All hands with five fingers." + AIR),
         "makar": (None, "An Indian husband in a white kurta and his wife in a red saree sit side by side on a balcony with two cups of tea, he speaks warmly and she listens with a gentle smile, evening lights. All hands with five fingers." + AIR),
         "dhanu": (None, "An Indian man with a helmet rides his motorcycle slowly and carefully on a quiet misty morning road lined with trees, headlight on, calm face, seen from the front. All hands with five fingers." + AIR),
         "vrishchik": (None, "A young Indian man in a clean shirt bends down and touches the feet of his smiling white haired grandfather who blesses him with one hand on his head, at the door of a village house in the morning sun. All hands with five fingers." + AIR),
         "tula": (None, "A confident Indian woman in a mustard kurta stands and speaks in a bright office meeting, five colleagues at the table look at her with respect and smiles. All hands with five fingers." + AIR),
         "kanya": (None, "A young Indian woman in a green kurta on a window seat holds a phone to her ear, laughing with surprise and joy, rain and city lights behind the window. All hands with five fingers." + AIR),
         "singh": (None, "An Indian man in a maroon shirt sits on the edge of his bed at night and puts his brown wallet carefully into the drawer of the bedside table, soft lamp, moon in the window. All hands with five fingers." + AIR),
         "kark": (None, "An Indian couple opens the shutter of their brand new small shop in the morning, marigold garlands on the door, a coconut and a lamp on a brass plate, golden sun rays, happy faces. The sign board is empty. All hands with five fingers." + AIR),
         "mithun": (None, "Two Indian brothers in simple shirts sit at a tea stall and shake hands with warm smiles, two glasses of tea steam between them, morning light. All hands with five fingers." + AIR),
         "vrish": (None, "A young Indian man with a backpack takes the first step up a long stone staircase that leads to a glowing sunrise above the clouds, seen from behind, hopeful, epic light. All hands with five fingers." + AIR),
         "thali": (None, "A big festive evening courtyard of an old Indian house, a family of six of all ages looks up at the moon and folds hands, clay lamps all around. All hands with five fingers." + AIR)}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, (ref, text) in SHOTS.items():
    for i in (1, 2):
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
