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
SHOTS = {"chand": (None, "The glowing moon stands exactly between two huge golden constellations in a deep blue night sky, on the left a shining crab made of stars, on the right a shining lion made of stars, light streams from the crab to the lion, above old Varanasi ghats with lamps. All hands with five fingers." + AIR),
         "panch": (None, "Old hands turn a page of an ancient Indian almanac with circles and star drawings on a wooden table, brass lamp, rudraksha beads, floating golden dust. No readable letters. All hands with five fingers." + AIR),
         "makar2": (None, "A careful Indian man of forty with glasses holds a pen above a paper and reads it closely at his desk in a small office at evening, thoughtful face. All hands with five fingers." + AIR),
         "dhanu2": (None, "An angry young Indian man in a rust coloured shirt stops, closes his eyes and takes a deep breath with one hand on his chest, evening street of a small town behind him, his face becomes calm. All hands with five fingers." + AIR),
         "kanya2": (None, "A young Indian woman in a teal kurta stands in front of a bright shop window full of jewellery, purse in hand, she hesitates and thinks, evening market lights. All hands with five fingers." + AIR),
         "singh2": (None, "A strong young Indian man in a mustard kurta stands on a rooftop at sunrise and looks far ahead with calm courage, wind in his hair, city below, golden sky. All hands with five fingers." + AIR),
         "teen": (None, "An ordinary peaceful Indian street in the morning: a milkman on his bicycle, a woman waters tulsi, an old man reads the newspaper at a tea stall, soft light. All hands with five fingers." + AIR),
         "vrish2": (None, "An Indian man in a white shirt receives a bundle of money back from his friend in a small shop, both smile, relief on his face, warm lamp light. The bank notes have no readable print. All hands with five fingers." + AIR),
         "kark2": (None, "An Indian mother in a pink saree opens the front door with a joyful face, on the doorstep stand a smiling uncle and aunt with sweets and a small suitcase, evening lamps, marigold garland. All hands with five fingers." + AIR),
         "kumbh2": (None, "Two Indian families sit on sofas in a living room with tea and sweets, a young woman in a green saree and a young man in a blue kurta look at each other shyly and smile, warm light. All hands with five fingers." + AIR),
         "meen2": (None, "An Indian woman of thirty in a blue kurta stands in an office while her colleagues clap for her, she smiles modestly with folded hands, golden light from the window. All hands with five fingers." + AIR),
         "tula2": (None, "A joyful Indian shopkeeper couple behind the counter of their small cloth shop full of customers, colourful fabrics, golden light, big honest smiles. All hands with five fingers." + AIR),
         "graha": (None, "Six glowing planets in a golden arc shine down through the night sky on a huge shining golden pair of scales that stands above clouds, epic light rays, stars. All hands with five fingers." + AIR),
         "surya": (None, "The rising sun over the river Ganga, a devotee stands in the water and offers water to the sun from a copper pot with both hands, golden light, birds, seen from the side. All hands with five fingers." + AIR)}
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
