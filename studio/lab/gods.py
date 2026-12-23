"""Test only: small repairs of the two chosen pictures (never YouTube).  python studio/lab/gods.py OUT"""
import io, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages

A = Path(__file__).resolve().parents[1] / "assets"
KEEP = " Keep everything else in the picture exactly the same: face, pose, clothes, colours, light and background."
SHOTS = {"shiv": ("shiv-ref.jpg", "Add one slender glowing silver crescent moon, horns pointing up, fixed on the front of his hair knot on top of the head." + KEEP),
         "ganesh": ("bal-ganesh-ref.jpg", "Change only one tusk: the tusk on the left side of the picture is broken off, only a very short flat blunt stump remains. The tusk on the right side "
                    "of the picture stays long, white and pointed." + KEEP)}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for god, (ref, text) in SHOTS.items():
    for i in (1, 2):
        for _ in range(3):
            try:
                form = {"prompt": text, "width": "768", "height": "1344", "seed": str(7000 + 61 * i), "input_image_0": (A / ref).read_bytes()}
                Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"god-{god}-{i}.jpg", quality=95)
                print(god, i, "ok", flush=True); break
            except Exception as exc:  # noqa: BLE001
                print(god, i, str(exc)[:150], flush=True)
                if "429" in str(exc) and os.environ.get("CF_ACCOUNT_ID_2"):
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]
