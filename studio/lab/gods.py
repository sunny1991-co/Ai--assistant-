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
SHOTS = {"ta": (None, 'An Indian train ticket examiner of about 55, tall and thin, long face, thick grey moustache, old fashioned black coat with brass buttons, white shirt, black tie, black peaked cap, holds a glowing brass lantern in one hand, calm mysterious half smile. Stylised 3D animated feature film look, big expressive eyes, soft detailed skin, rich cloth detail, cinematic. An old empty Indian sleeper train coach at night, blue berths, steel bars on the windows, fog outside, cool blue moonlight and one warm lamp. Exactly one person. Seen from the front, waist up, both arms and both hands fully seen, five fingers each. No text, no letters, no logo.'),
         "tb": (None, 'An Indian train ticket examiner of about 45, round heavy face, curled black moustache, round spectacles, faded navy blue coat with brass buttons, white shirt, black peaked cap, a glowing brass lantern in one hand and a small steel ticket punch in the other, strict raised eyebrow. Stylised 3D animated feature film look, big expressive eyes, soft detailed skin, rich cloth detail, cinematic. An old empty Indian sleeper train coach at night, blue berths, steel bars on the windows, fog outside, cool blue moonlight and one warm lamp. Exactly one person. Seen from the front, waist up, both arms and both hands fully seen, five fingers each. No text, no letters, no logo.'),
         "ba": (None, 'An old Indian villager grandfather of about 75, wrinkled kind face, white beard, white turban, cream kurta, brown wool shawl over the shoulders, sits on a blue berth with both hands resting on a wooden walking stick, a sly knowing smile, half of his face in shadow. Stylised 3D animated feature film look, big expressive eyes, soft detailed skin, rich cloth detail, cinematic. An old empty Indian sleeper train coach at night, blue berths, steel bars on the windows, fog outside, cool blue moonlight and one warm lamp. Exactly one person. Seen from the front, waist up, both arms and both hands fully seen, five fingers each. No text, no letters, no logo.'),
         "bb": (None, 'An old Indian grandfather of about 70, thin face, clean shaven with a white moustache, bald head with white hair at the sides, grey wool muffler round the neck, dark green sweater over a white kurta, sits on a blue berth, both hands folded on a cloth bundle on his lap, twinkling eyes, sly smile. Stylised 3D animated feature film look, big expressive eyes, soft detailed skin, rich cloth detail, cinematic. An old empty Indian sleeper train coach at night, blue berths, steel bars on the windows, fog outside, cool blue moonlight and one warm lamp. Exactly one person. Seen from the front, waist up, both arms and both hands fully seen, five fingers each. No text, no letters, no logo.'),
         "la": (None, 'An Indian college boy of about 20, messy black hair, thin moustache, mustard yellow hoodie, a dark blue backpack beside him, sits on a blue berth with both hands on his knees, wide nervous eyes. Stylised 3D animated feature film look, big expressive eyes, soft detailed skin, rich cloth detail, cinematic. An old empty Indian sleeper train coach at night, blue berths, steel bars on the windows, fog outside, cool blue moonlight and one warm lamp. Exactly one person. Seen from the front, waist up, both arms and both hands fully seen, five fingers each. No text, no letters, no logo.'),
         "lb": (None, 'An Indian young man of about 22, neat side parted hair, clean shaven, round glasses, maroon sweater over a white collar shirt, sits on a blue berth and holds one small blank paper ticket in both hands, curious frightened look. Stylised 3D animated feature film look, big expressive eyes, soft detailed skin, rich cloth detail, cinematic. An old empty Indian sleeper train coach at night, blue berths, steel bars on the windows, fog outside, cool blue moonlight and one warm lamp. Exactly one person. Seen from the front, waist up, both arms and both hands fully seen, five fingers each. No text, no letters, no logo.')}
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
