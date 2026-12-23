"""Test only: the first "one sign, next 7 days" Short (Kumbh, 25-31 Dec 2026): pictures and voice (never YouTube).  python studio/lab/kumbh.py OUT"""
import io, os, sys, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages, media

A = Path(__file__).resolve().parents[1] / "assets"
LOOK = (" Photorealistic cinematic film still, shot on a large-format camera, rich deep blue and warm gold colours, volumetric light, fine detail, natural skin, "
        "vertical composition, the subject in the upper middle of the frame, the lower third calm and dark, nothing important in the top tenth. No text, no letters, no numbers, no logos.")
MAN = "a handsome Indian man of thirty with short black hair and a light beard, in a simple indigo kurta, "
SHOTS = [
    ("A powerful Indian water bearer with long dark hair and an indigo dhoti stands on a mountain rock at night and tilts one large golden clay pot; glowing blue water full of tiny stars "
     "pours from the pot down into the sky. Low angle, huge Milky Way behind.", None),
    ("The bright full moon rises over an ancient Indian temple on a river ghat, its light a silver road on the calm water, a few floating oil lamps, deep blue evening.", None),
    ("Deep space: the large bright moon and beside it the giant planet Jupiter with its brown and cream cloud bands, very close together, golden light glowing between them, stars behind.", None),
    ("Medium shot: " + MAN + "laughs with joy and shakes hands with an older Indian man in a cream kurta, in a warm sunlit courtyard of an old haveli, marigold garlands behind.", None),
    ("Medium shot: " + MAN + "stands alone and thoughtful, his hand on his chin, at a fork of two misty forest paths at dusk, a thin crescent moon in the grey-blue sky.", None),
    ("Close view: two hands place one small burning clay oil lamp at the foot of a huge old peepal tree with red sacred threads around its trunk, evening, warm light on the bark, fireflies.", None),
    ("Lord Shiva exactly as in the reference picture, sitting in meditation on the rock with the trident, now at night under a sky full of stars, soft blue light, golden glow behind his head.", "shiv-ref.jpg")]
LINES = ["कुंभ राशि वालों! कल से शुरू हो रहे सात दिनों में, एक दिन बहुत ख़ास है।",
         "वो दिन है, अट्ठाईस दिसंबर, सोमवार।",
         "उस दिन चंद्रमा और गुरु, दोनों साथ होंगे, आपके सातवें भाव में।",
         "रिश्तों और साझेदारी में, अच्छी ख़बर मिल सकती है।",
         "बस, तीस और इकतीस दिसंबर को, जल्दबाज़ी में कोई फ़ैसला मत लेना।",
         "उपाय भी आसान है। शनिवार की शाम, पीपल के नीचे सरसों के तेल का दीपक।",
         "कुंभ राशि वाले हैं, तो कमेंट में लिखिए, हर हर महादेव!"]
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def draw(job):
    i, k = job
    text, ref = SHOTS[i]
    accounts = [(os.environ[a], os.environ[b]) for a, b in (("CF_ACCOUNT_ID", "CF_API_TOKEN"), ("CF_ACCOUNT_ID_2", "CF_API_TOKEN_2")) if os.environ.get(a)]
    for n in range(3):
        try:
            form = {"prompt": text + LOOK, "width": "768", "height": "1344", "seed": str(8100 + 97 * i + 13 * k)}
            if ref:
                form["input_image_0"] = (A / ref).read_bytes()
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"k-{i}-{k}.jpg", quality=95)
            print("picture", i, k, "ok", flush=True); return
        except Exception as exc:  # noqa: BLE001
            print("picture", i, k, str(exc)[:120], flush=True)
            if "429" in str(exc) and len(accounts) > 1:
                os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = accounts[1]


for speaker in ("ishita", "shubh"):
    try:
        for i, (f, _) in enumerate(media.make_voices(str(out / "raw" / speaker), [{"text": t, "mood": "wow" if i in (0, 3, 6) else "normal"} for i, t in enumerate(LINES)], speaker=speaker)):
            shutil.copy(f, out / f"v-{speaker}-{i}.wav")
        print("voice", speaker, "ok", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("voice", speaker, str(exc)[:160], flush=True)
draw((0, 0))                    # finds the account that still has something left today
with ThreadPoolExecutor(3) as pool:
    list(pool.map(draw, [(i, 0) for i in range(1, 7)]))
try:
    from huggingface_hub import HfApi
    for name in ("HF_TOKEN_CHANNEL", "HF_TOKEN"):
        q = HfApi(token=os.environ[name]).get_zero_gpu_quota(); print(name, "seconds left", q.remaining, flush=True)
except Exception as exc:  # noqa: BLE001
    print("quota", type(exc).__name__)
