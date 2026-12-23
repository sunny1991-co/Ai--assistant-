"""Test only: pictures of Bal Ganesh and Shiv ji for the owner to choose from (never YouTube).  python studio/lab/gods.py OUT"""
import io, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages

MODEL = "black-forest-labs/flux-2-klein-4b"
LOOK = (" Breathtaking 3D animated feature film still in the style of a big-budget Indian mythological film, extremely detailed skin, cloth and jewellery, "
        "volumetric golden light, rich depth, divine glow around the head, reverent and majestic, vertical composition, the face sharp and in the centre, "
        "nothing important in the top fifth. No text, no letters, no logos.")
GANESH = ("Little Lord Ganesha as a baby elephant child: a completely real baby elephant's head covered in soft wrinkled light grey-pink elephant skin, no human face, "
          "no human nose, no hair, no eyebrows, a long curved elephant trunk, wide elephant ears with gold ornaments, wise gentle dark eyes, only a single ivory tusk on one side "
          "of the trunk and no tusk at all on the other side, three red and white lines of sandalwood paste on the forehead, a tall finely carved golden crown with rubies, "
          "a chubby child's body with exactly two arms, rich yellow silk dhoti with gold border, red silk shawl, layered gold and pearl necklaces, ")
REAL = (" Photorealistic cinematic still from an epic Indian mythological film, natural skin texture with pores, real hair, dramatic rim light, soft mist, "
        "divine calm, vertical composition, the face sharp and in the upper middle of the frame, nothing important in the top tenth. No text, no letters, no logos.")
SHIV = ("Lord Shiva (Mahadev), a majestic Indian god with a strong noble face, sharp jaw, straight nose, long calm eyes, clean-shaven, {skin}, the throat deep blue. "
        "On the forehead three wide horizontal lines of white holy ash, and in their centre one small upright almond-shaped closed eye in dark red. "
        "Very long natural matted brown-black hair, tied up in a tall coiled knot on top and falling loose behind the shoulders, one slender silver crescent moon fixed on the side of the hair knot. "
        "One living black cobra coiled once around his neck, its hooded head raised above his left shoulder. Garlands of brown rudraksha beads, no gold jewellery, no earrings. "
        "A tiger skin with thin black stripes over one shoulder. ")
ASH = SHIV.format(skin="fair skin lightly dusted with grey holy ash")
BLUE = SHIV.format(skin="soft natural blue-grey skin")
SHOTS = {"shiv": (
    ASH + "Close portrait from the chest up, eyes closed in deep meditation, snowy Mount Kailash and a starry night softly blurred behind.",
    BLUE + "Close portrait from the chest up, eyes closed in deep meditation, snowy Mount Kailash in blue dawn light softly blurred behind, faint golden glow around the head.",
    ASH + "Close portrait, looking down with half-open eyes and a very slight tender smile like a loving father, warm firelight on one side, falling snow.",
    BLUE + "Sitting cross-legged in meditation on a rock, both hands resting on the knees, eyes closed, a tall iron trident with a small damru drum tied below its prongs planted beside him, Mount Kailash at golden sunrise.",
    BLUE + "Close portrait, looking straight at the camera with calm powerful compassionate eyes, moonlit clouds and mountains behind.",
    ASH + "Seen from the waist up, his right hand raised in blessing with the open palm to the camera, moonlit Mount Kailash behind.")}

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, texts in SHOTS.items():
    for i, text in enumerate(texts, 1):
        for _ in range(3):
            try:
                form = {"prompt": text + REAL, "width": "768", "height": "1344", "seed": str(6300 + 53 * i)}
                Image.open(io.BytesIO(makeover_stages._cf(MODEL, form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
