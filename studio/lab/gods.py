"""Test only: pictures of Bal Ganesh and Shiv ji for the owner to choose from (never YouTube).  python studio/lab/gods.py OUT"""
import io, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages

MODEL = "black-forest-labs/flux-2-klein-4b"
LOOK = (" High-end 3D animated feature film still, very detailed, soft cinematic light with depth, reverent and beautiful, vertical "
        "composition, the face sharp and in the centre of the frame, nothing important in the top fifth. No text, no letters, no logos.")
GANESH = ("Bal Ganesh, the Hindu god Ganesha as an adorable little child: one elephant head with large soft ears and a gently curved trunk, "
          "big kind brown eyes, two small white tusks of which his right one is broken short, a red tilak on the forehead, a small ornate golden crown "
          "with a red gem, chubby child's body with exactly two arms, warm light-golden skin, yellow silk dhoti with a red sash, gold necklace, ")
SHIV = ("Lord Shiva, the Hindu god, a calm handsome ageless man with a serene compassionate face, smooth fair-blue skin, blue throat, a closed vertical third eye "
        "in the middle of the forehead between three horizontal lines of white ash, long dark matted hair tied in a high topknot with a thin silver crescent moon "
        "on it and a small stream of the river Ganga flowing from it, one cobra resting around his neck, rudraksha bead necklaces, tiger skin garment, exactly two arms, ")
SHOTS = {
    "ganesh": (GANESH + "smiling sweetly and holding one modak sweet in his two small hands, a tiny brown mouse beside his feet looking up, in a flower-filled temple courtyard at golden sunrise.",
               GANESH + "sitting cross-legged on a red cushion with a brass plate of modaks in front of him, the tiny brown mouse next to the plate, many oil lamps glowing in an old stone temple behind.",
               GANESH + "close portrait from the chest up, looking at the camera with a loving smile, marigold garlands and soft warm lamps blurred behind him.",
               GANESH + "bending down to offer a modak to the tiny brown mouse, green Himalayan forest with sun rays behind."),
    "shiv": (SHIV + "eyes half closed in meditation, close portrait from the chest up, snowy Mount Kailash under a starry blue night behind him.",
             SHIV + "sitting cross-legged in deep meditation on a rock, hands resting on his knees, a tall trident with a small damru drum tied to it standing in the ground beside him, snowy Mount Kailash at golden sunrise.",
             SHIV + "looking down with a gentle loving smile, soft blue and golden light on his face, close portrait, snowflakes floating, mountains blurred behind.",
             SHIV + "standing in moonlight before snowy Mount Kailash, one hand raised in blessing with the open palm to the camera, the other holding a tall trident."),
}

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, texts in SHOTS.items():
    for i, text in enumerate(texts, 1):
        for _ in range(3):
            try:
                form = {"prompt": text + LOOK, "width": "768", "height": "1344", "seed": str(4100 + 37 * i)}
                Image.open(io.BytesIO(makeover_stages._cf(MODEL, form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
