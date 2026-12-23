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
PICS = {"a": "Dramatic close-up of a powerful Indian water bearer with long dark hair blowing in the wind, looking straight into the camera with bright intense eyes that reflect stars, one golden clay pot on his shoulder "
             "with glowing blue starry water spilling over its edge, huge Milky Way behind.",
        "b": "Medium shot: " + MAN + "sits by a window at golden evening light, holds a mobile phone to his ear and breaks into a big relieved happy smile, eyes wet with joy, a small brass lamp on the sill.",
        "c": "Medium close shot: " + MAN + "frowning and angry, holds a mobile phone in front of him, his thumb just above the screen, hesitating, dark room, cold blue light from the phone on his face, rain on the window behind."}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def speak(job):
    sp, i = job
    text, pace = LINES[i]
    body = {"text": text, "target_language_code": "hi-IN", "speaker": sp, "model": "bulbul:v3", "pace": pace, "temperature": 0.85, "speech_sample_rate": 24000}
    d = media._post("https://api.sarvam.ai/text-to-speech", body, {"api-subscription-key": os.environ["SARVAM_API_KEY"]})
    (out / f"v-{sp}-{i}.wav").write_bytes(base64.b64decode(d["audios"][0]))


parts, names = [], []
for sp in SPEAKERS:
    try:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(speak, [(sp, i) for i in range(len(LINES))]))
        (out / "l.txt").write_text("".join(f"file '{out.resolve()}/v-{sp}-{i}.wav'\n" for i in range(len(LINES))))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", out / "l.txt", "-b:a", "64k", out / f"v-{sp}.mp3"], check=True)
        parts += [{"text": f"Voice {sp}:"}, {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode((out / f"v-{sp}.mp3").read_bytes()).decode()}}]; names.append(sp)
        print("voice", sp, "ok", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("voice", sp, str(exc)[:200], flush=True)


def draw(k):
    for _ in range(3):
        try:
            form = {"prompt": PICS[k] + LOOK, "width": "768", "height": "1344", "seed": str(6200 + ord(k))}
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"k-{k}.jpg", quality=95)
            print("picture", k, "ok", flush=True); return
        except Exception as exc:  # noqa: BLE001
            print("picture", k, str(exc)[:110], flush=True)
            if "429" in str(exc):
                os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]


for k in PICS:
    draw(k)
ask = ("These voices read the same lines of a Hindi horoscope YouTube Short. A viewer must stop scrolling in the first second. Listen to each fully. Answer JSON only: {\"voices\": {\"<name>\": "
       "{\"energy\": 0-10, \"natural\": 0-10, \"like_a_friend_talking\": 0-10, \"stops_scrolling\": 0-10, \"bad_words\": \"mispronounced or cut words with the line\"}}, \"best\": \"<name>\", \"why\": \"one line\"}. Names: ")


def post(url, body, headers, timeout=200):
    body["contents"][0]["parts"] = parts + [{"text": ask + ", ".join(names)}]
    return video_watch.writer._post(url, body, headers, timeout=timeout)


print("HEARD", json.dumps(video_watch.ask(parts[1], video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), post=post, prompt=ask), ensure_ascii=False))
