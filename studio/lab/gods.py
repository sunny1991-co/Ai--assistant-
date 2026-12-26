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
SHOTS = {"phone": (None, "Exactly one person: a relieved Indian man of about forty in a white shirt sits on a wooden chair in his small shop at evening and laughs while he talks on a mobile phone, the phone in his right hand at his ear, his left hand rests on his knee, warm lamp light, shelves behind him. Seen from the front, waist up. Two arms, two hands, five fingers each." + AIR),
         "paisa": (None, "Close view of exactly two hands and nothing else of people: from the left a hand with a white shirt cuff, palm up, receives a thick bundle of Indian bank notes with a paper band; from the right a hand with an olive green sleeve lays the bundle on the palm. A wooden shop counter with an oil lamp blurred behind. The notes have no readable print. Exactly two hands, five fingers each." + AIR),
         "budh2": (None, "Outer space: the huge blazing golden sun fills the left half of the picture, behind its glowing right edge a small grey cratered planet is half hidden, only half of the planet can be seen, the glare swallows it, long light rays, deep blue star sky on the right, mysterious. No people." + AIR),
         "dopahar": (None, "Noon: the bright sun stands exactly above the golden spire of an old Indian stone temple, seen from below, short shadows, a saffron flag waves, white pigeons fly, clear blue sky with light rays. No people." + AIR)}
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
