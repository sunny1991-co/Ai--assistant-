"""Test only: the Kumbh Short that opens with "कुंभ राशि वालों" (one voice), and how others show the name letters.  python studio/lab/kumbh.py OUT"""
import base64, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media, video_watch

LINES = [("कुंभ राशि वालों! कल से शुरू हो रहे हफ़्ते की तीन बातें, सिर्फ़ आपके लिए! और तीसरी, सबसे आसान है!", 1.06),
         ("पहली! सोमवार को, चंद्रमा और गुरु, आ रहे हैं एक साथ, आपके रिश्तों के घर में!", 1.06),
         ("कोई रूठा है? कोई बात अटकी है? तो उस दिन, पहला फ़ोन आप कीजिए!", 1.04),
         ("दूसरी! बुधवार और गुरुवार को, एक ग़लती मत करना...", 1.0),
         ("गुस्से में हाँ, और जल्दी में ना... दोनों मत बोलना!", 1.0),
         ("और तीसरी! शनिवार शाम, पीपल के नीचे, एक दीपक। बस, इतना सा उपाय!", 1.04),
         ("कुंभ राशि वाले हैं? तो कमेंट में अपना नाम लिखिए, और पूरे जोश से, हर हर महादेव!", 1.06)]
THEIRS = ("S0N8UPl7mU0", "osKSkWn5EHo", "s2as5Jk6768", "XHRwToY9YrA", "CNQEw1nBJA8", "9PgjbBSlyBw")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def speak(i):
    text, pace = LINES[i]
    body = {"text": text, "target_language_code": "hi-IN", "speaker": "shubh", "model": "bulbul:v3", "pace": pace, "temperature": 0.85, "speech_sample_rate": 24000}
    d = media._post("https://api.sarvam.ai/text-to-speech", body, {"api-subscription-key": os.environ["SARVAM_API_KEY"]})
    (out / f"v-shubh-{i}.wav").write_bytes(base64.b64decode(d["audios"][0])); print("voice", i, "ok", flush=True)


def thumb(v):
    try:
        (out / f"k-{v}.jpg").write_bytes(urllib.request.urlopen(f"https://i.ytimg.com/vi/{v}/hqdefault.jpg", timeout=30).read()); print("picture", v, "ok", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("picture", v, str(exc)[:90], flush=True)


ask = ("Watch this Hindi zodiac Short. Answer one JSON object in simple Hindi: \"letters_on_screen\": are the first letters of names shown, which exactly, how big (share of screen width), colour, where, from which second to which; "
       "\"when_seen\": second they first appear; \"easy_to_read_on_phone\": yes/no and why; \"spoken_opening\": exact first sentence; \"tells_unsure_viewers_how_to_find_sign\": how, or no; \"weak_points\": one line.")
with ThreadPoolExecutor(3) as pool:
    list(pool.map(speak, range(len(LINES)))); list(pool.map(thumb, THEIRS))
for v in THEIRS[:4]:
    try:
        print("HEARD", v, json.dumps(video_watch.ask(video_watch.youtube_part(v), video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), prompt=ask, pause=4), ensure_ascii=False), flush=True)
    except Exception as exc:  # noqa: BLE001
        print("HEARD", v, type(exc).__name__, flush=True)
