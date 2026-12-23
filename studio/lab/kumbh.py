"""Test only: the Kumbh Short that starts from something that happens to everyone: two pandit-like voices, four pictures.  python studio/lab/kumbh.py OUT"""
import base64, io, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
import makeover_stages, media, video_watch

LINES = [("कुंभ राशि वालों! सच बताइए... सबकी मदद आप करते हैं, पर जब आपको ज़रूरत पड़ती है, तो फ़ोन कोई नहीं उठाता?", 1.03),
         ("और जब दिल दुखता है, तो आप लड़ते नहीं... बस, चुप हो जाते हैं। है ना?", .98),
         ("तो ध्यान से सुनिए! कल से शुरू हो रहे सप्ताह में, एक दिन, इसी चुप्पी को तोड़ने का है। कौन सा दिन?", 1.05),
         ("सोमवार! चंद्रमा और गुरु एक साथ, आपके रिश्तों के घर में! जिससे बात बंद है, उसे पहला फ़ोन आप कीजिए!", 1.05),
         ("पर बुधवार और गुरुवार को, क्रोध में कोई जवाब मत दीजिएगा!", 1.0),
         ("और शनिवार की शाम, मन की शांति के लिए, पीपल के नीचे एक दीपक जलाइए।", 1.03),
         ("ये बात, आपके साथ भी हुई है? तो कमेंट में अपना नाम लिखिए। हर हर महादेव!", 1.03)]
SPEAKERS = ("gokul", "kabir")
LOOK = (" Photorealistic cinematic film still, rich deep blue and warm gold colours, volumetric light, natural skin, correct hands, vertical composition, all faces in the upper half of the frame, "
        "the lower half simple and dark. No text, no letters, no numbers, no logos.")
MAN = "a handsome Indian man of thirty with short black hair and a light beard, in a simple indigo kurta"
PICS = {"d": "Medium shot in a rainy evening Indian street: " + MAN + " kindly holds his umbrella over an old Indian man with white hair and smiles at him, he himself gets wet in the rain, warm shop lights behind.",
        "e": "Medium shot at night: " + MAN + " sits alone on the edge of a bed in a dark room, holds one mobile phone to his ear with his right hand, waits, sad worried eyes, nobody answers, cold blue moonlight from the window, one small warm lamp far behind.",
        "f": "Medium shot at an Indian family dinner in the evening: " + MAN + " sits in front, silent, looks down with hurt wet eyes, a very small forced smile, while his relatives behind him, softly out of focus, laugh and talk with each other in warm golden light.",
        "g": "Medium shot by a window in golden morning light: " + MAN + " looks up from the shadow towards the light with sudden hope in his eyes, half of his face lit gold, dust glowing in the sunbeam."}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def speak(job):
    sp, i = job
    text, pace = LINES[i]
    body = {"text": text, "target_language_code": "hi-IN", "speaker": sp, "model": "bulbul:v3", "pace": pace, "temperature": 0.85, "speech_sample_rate": 24000}
    d = media._post("https://api.sarvam.ai/text-to-speech", body, {"api-subscription-key": os.environ["SARVAM_API_KEY"]})
    (out / f"v-{sp}-{i}.wav").write_bytes(base64.b64decode(d["audios"][0]))


def draw(k):
    for _ in range(3):
        try:
            form = {"prompt": PICS[k] + LOOK, "width": "768", "height": "1344", "seed": str(7100 + ord(k))}
            Image.open(io.BytesIO(makeover_stages._cf("black-forest-labs/flux-2-klein-4b", form=form))).convert("RGB").save(out / f"k-{k}.jpg", quality=95)
            print("picture", k, "ok", flush=True); return
        except Exception as exc:  # noqa: BLE001
            print("picture", k, str(exc)[:110], flush=True)
            if "429" in str(exc):
                os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = os.environ["CF_ACCOUNT_ID_2"], os.environ["CF_API_TOKEN_2"]


parts = []
for sp in SPEAKERS:
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(speak, [(sp, i) for i in range(len(LINES))]))
    (out / "l.txt").write_text("".join(f"file '{out.resolve()}/v-{sp}-{i}.wav'\n" for i in range(len(LINES))))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", out / "l.txt", "-b:a", "64k", out / f"{sp}.mp3"], check=True)
    parts += [{"text": f"Voice {sp}:"}, {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode((out / f"{sp}.mp3").read_bytes()).decode()}}]
    print("voice", sp, "ok", flush=True)
for k in PICS:
    draw(k)
ask = ("Two voices read the same Hindi horoscope Short. We want an experienced warm pandit ji who makes people stop and feel 'this happens to me'. Listen to both fully. Answer JSON only: {\"voices\": {\"<name>\": {\"pandit_like\": 0-10, "
       "\"emotion\": 0-10, \"natural\": 0-10, \"bad_words\": \"mispronounced or cut words with the line\"}}, \"best\": \"<name>\", \"why\": \"one line\"}. Names: gokul, kabir")


def post(url, body, headers, timeout=200):
    body["contents"][0]["parts"] = parts + [{"text": ask}]
    return video_watch.writer._post(url, body, headers, timeout=timeout)


try:
    print("HEARD", json.dumps(video_watch.ask(parts[1], video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), post=post, prompt=ask, pause=5), ensure_ascii=False))
except Exception as exc:  # noqa: BLE001
    print("HEARD", type(exc).__name__, str(exc)[:100])
