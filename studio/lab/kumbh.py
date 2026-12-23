"""Test only: a pandit-like voice for the Kumbh Short: seven voices read two lines, the two best read all.  python studio/lab/kumbh.py OUT"""
import base64, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media, video_watch

LINES = [("कुंभ राशि वालों! ध्यान से सुनिए। कल से शुरू हो रहे सप्ताह की तीन बातें, केवल आपके लिए! और तीसरी, सबसे सरल है!", 1.0),
         ("पहली बात! सोमवार को, चंद्रमा और गुरु, आ रहे हैं एक साथ, आपके रिश्तों के घर में!", 1.0),
         ("कोई रूठा है? कोई बात अटकी है? तो उस दिन, पहला फ़ोन आप कीजिए!", 1.0),
         ("दूसरी बात! बुधवार और गुरुवार को, एक भूल मत कीजिएगा...", .97),
         ("क्रोध में हाँ, और जल्दी में ना... दोनों मत बोलिएगा!", .97),
         ("तीसरी बात! शनिवार की शाम, पीपल के नीचे, एक दीपक जलाइए। बस, इतना सा उपाय!", 1.0),
         ("कुंभ राशि वाले हैं? तो कमेंट में अपना नाम लिखिए। हर हर महादेव!", 1.0)]
SPEAKERS = ("ashutosh", "anand", "vijay", "ratan", "advait", "gokul", "kabir")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def speak(job):
    sp, i = job
    text, pace = LINES[i]
    body = {"text": text, "target_language_code": "hi-IN", "speaker": sp, "model": "bulbul:v3", "pace": pace, "temperature": 0.8, "speech_sample_rate": 24000}
    d = media._post("https://api.sarvam.ai/text-to-speech", body, {"api-subscription-key": os.environ["SARVAM_API_KEY"]})
    (out / f"v-{sp}-{i}.wav").write_bytes(base64.b64decode(d["audios"][0]))


def say(sp, lines):
    try:
        for i in lines:
            speak((sp, i))
        print("voice", sp, len(lines), "ok", flush=True); return sp
    except Exception as exc:  # noqa: BLE001
        print("voice", sp, str(exc)[:160], flush=True)


with ThreadPoolExecutor(3) as pool:
    names = [n for n in pool.map(lambda s: say(s, (0, 3)), SPEAKERS) if n]
parts = []
for sp in names:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out / f"v-{sp}-0.wav", "-i", out / f"v-{sp}-3.wav", "-filter_complex", "concat=n=2:v=0:a=1", "-b:a", "64k", out / f"{sp}.mp3"], check=True)
    parts += [{"text": f"Voice {sp}:"}, {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode((out / f"{sp}.mp3").read_bytes()).decode()}}]
ask = ("These voices read the same Hindi lines for a horoscope Short. We want an experienced, warm Hindu pandit ji: deep mature male voice, clear Hindi, authority, energy that makes people stop. Listen to each fully. Answer JSON only: "
       "{\"voices\": {\"<name>\": {\"pandit_like\": 0-10, \"deep_mature\": 0-10, \"energy\": 0-10, \"natural\": 0-10, \"bad_words\": \"mispronounced or cut words\"}}, \"best_two\": [\"<name>\", \"<name>\"], \"why\": \"one line\"}. Names: " + ", ".join(names))


def post(url, body, headers, timeout=200):
    body["contents"][0]["parts"] = parts + [{"text": ask}]
    return video_watch.writer._post(url, body, headers, timeout=timeout)


best = []
try:
    d = video_watch.ask(parts[1], video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), post=post, prompt=ask, pause=5)
    for n, v in d.get("voices", {}).items():
        print("HEARD", n, json.dumps(v, ensure_ascii=False))
    print("HEARD best", d.get("best_two"), d.get("why")); best = [n for n in d.get("best_two", []) if n in names]
except Exception as exc:  # noqa: BLE001
    print("HEARD", type(exc).__name__, str(exc)[:100])
for sp in (best or names)[:2]:
    say(sp, (1, 2, 4, 5, 6))
