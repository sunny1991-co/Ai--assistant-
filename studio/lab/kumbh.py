"""Test only: a livelier script for the Kumbh Short: five voices, heard and compared, and three new pictures.  python studio/lab/kumbh.py OUT"""
import base64, io, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages, media, video_watch

LINES = [("कुंभ वालों! सोमवार को, आसमान में कुछ ऐसा हो रहा है, जो सीधा आपके लिए है!", 1.08),
         ("कल से शुरू हो रहा है आपका नया हफ़्ता! और चंद्रमा और गुरु, आ रहे हैं एक साथ, आपके रिश्तों के घर में!", 1.08),
         ("कोई रूठा है? कोई बात अटकी है? तो सोमवार को, पहला फ़ोन आप कीजिए!", 1.04),
         ("लेकिन! बुधवार और गुरुवार को, एक ग़लती मत करना...", 1.0),
         ("गुस्से में हाँ, और जल्दी में ना... दोनों मत बोलना!", 1.0),
         ("और शनिवार शाम, पीपल के नीचे, एक दीपक। बस, इतना सा उपाय!", 1.04),
         ("कुंभ वाले हैं? तो पूरे जोश से लिखिए, हर हर महादेव!", 1.06)]
SPEAKERS = ("shubh", "kabir", "aditya", "ishita", "priya")
LOOK = (" Photorealistic cinematic film still, rich deep blue and warm gold colours, volumetric light, natural skin, vertical composition, the face in the upper middle of the frame, "
        "the lower third calm and dark, nothing important in the top tenth. No text, no letters, no numbers, no logos.")
MAN = "a handsome Indian man of thirty with short black hair and a light beard, in a simple indigo kurta, "
PICS = {"a": "Dramatic close-up of a powerful ancient Indian water bearer with long dark hair blowing in the wind, bare shoulders with one deep indigo silk shawl and a gold necklace, looking straight into the camera with bright "
             "intense eyes, one golden clay pot on his shoulder with glowing blue starry water spilling over its edge, huge Milky Way behind. Mythological epic film.",
        "b": "Medium shot: " + MAN + "sits by a window at golden evening light. His right hand holds one single mobile phone to his right ear, his left hand lies flat on his knee and is empty. He breaks into a big relieved happy smile. "
             "Only one phone in the picture."}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def draw(k):
    for _ in range(3):
        try:
            form = {"prompt": PICS[k] + LOOK, "width": "768", "height": "1344", "seed": str(6900 + ord(k))}
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"k-{k}.jpg", quality=95)
            print("picture", k, "ok", flush=True); return
        except Exception as exc:  # noqa: BLE001
            print("picture", k, str(exc)[:110], flush=True)
            if "429" in str(exc):
                os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]


for k in PICS:
    draw(k)
