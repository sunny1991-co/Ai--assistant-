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
SHIV = ("Lord Shiva, majestic and compassionate, a noble ageless Indian face, luminous pale blue skin, darker blue throat, a closed vertical eye in the middle of the forehead "
        "across three horizontal white ash lines, very long thick matted dreadlocks piled in a high knot and falling over the shoulders, a glowing thin crescent moon in the hair, "
        "a live cobra with a raised hood coiled around his neck, rudraksha bead garlands, a striped orange and black Bengal tiger skin with long black stripes (no spots) over one shoulder, "
        "exactly two arms, ")
SHOTS = {
    "ganesh": (GANESH + "close portrait from the chest up, smiling with closed lips, warm oil lamps and marigold garlands softly blurred in an old temple behind.",
               GANESH + "sitting cross-legged on a red velvet cushion, one hand on his knee, the other holding up a white modak dumpling, a tiny mouse beside a brass plate of white modak dumplings, carved temple with hundreds of oil lamps.",
               GANESH + "kneeling and giving a white modak dumpling to a tiny brown mouse on the ground, Himalayan forest at sunrise, sun rays, flowers.",
               GANESH + "standing on the steps of a temple at golden sunrise, holding a white modak dumpling in one hand, flower petals falling."),
    "shiv": (SHIV + "eyes closed in deep meditation, close portrait from the chest up, snowy Mount Kailash under a starry night and a blue-golden aura behind.",
             SHIV + "sitting cross-legged in deep meditation on a high rock, hands resting on the knees, a tall golden trident with a small two-sided damru drum tied to it standing beside him, vast Mount Kailash at golden sunrise, clouds below.",
             SHIV + "looking down with half-open eyes and a soft loving smile like a father, close portrait from the chest up, snowflakes floating, warm golden light on one side of the face.",
             SHIV + "seen from the waist up in moonlight before Mount Kailash, his right hand raised in blessing with the open palm to the camera, five clear fingers."),
}

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, texts in SHOTS.items():
    for i, text in enumerate(texts, 1):
        for _ in range(3):
            try:
                form = {"prompt": text + LOOK, "width": "768", "height": "1344", "seed": str(5200 + 41 * i)}
                Image.open(io.BytesIO(makeover_stages._cf(MODEL, form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
