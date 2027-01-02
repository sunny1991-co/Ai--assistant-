"""Test only: the Mesh weekly Short (26 Dec to 1 Jan): two takes of every line, each written down again by speech recognition, and its pictures
while a free Cloudflare limit is open.  python studio/lab/kumbh.py OUT"""
import base64, io, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bal_hanuman, makeover_stages, media
from PIL import Image

LINES = ["मेष राशि वालों! तीन बातें बताता हूँ... दो भी सच निकलीं, तो ये हफ़्ता आपका है!",
         "पहली बात। गुस्सा आता है झट से... और उतर भी जाता है पट से!",
         "दूसरी। नया काम सबसे पहले आप शुरू करते हैं... पर अधूरे कामों की सूची, आज भी लंबी है!",
         "और तीसरी... गलती मान लेते हैं, पर माफ़ी माँगने की जगह, बात घुमा देते हैं! है ना?",
         "तो अब सुनिए, इस हफ़्ते का सबसे खास दिन... सोमवार! आपके स्वामी मंगल, गुरु और चंद्रमा, तीनों एक साथ, आपकी बुद्धि के घर में! जो काम अधूरा छोड़ा था, उसी दिन उठाइए!",
         "पर बुधवार और गुरुवार, जल्दबाज़ी में हाँ मत कहिएगा!",
         "और एक जनवरी को, चंद्रमा आएगा आपके रिश्तों के घर में। नया साल बस दो शब्दों से शुरू कीजिए... माफ़ करना।",
         "तीन में से, आपकी कितनी बातें सच निकलीं? कमेंट में सिर्फ़ नंबर लिखिए! जय बजरंगबली!"]
LOOK = " Photorealistic cinematic film still, vertical composition, Indian setting, dramatic warm light with deep shadows, rich colour, face and main subject in the upper half, calm dark lower third, no text, no letters, no watermark."
PICS = {"a": "A majestic golden ram with huge curved glowing horns standing on a cliff against a fiery red starry night sky, looking straight into the camera, embers flying.",
        "b": "Close portrait of a handsome Indian man about thirty with short hair and light beard in a dark red kurta, intense confident eyes looking straight into the camera, fiery red starry sky behind him.",
        "c": "The same kind of Indian man about thirty with short hair and light beard in a dark red shirt, furious, shouting at home, one hand raised, red light on his face.",
        "d": "An Indian man about thirty with short hair and light beard in a dark red shirt laughing warmly and hugging his friend, golden evening light.",
        "e": "An Indian man about thirty with short hair and light beard at a messy desk at night, head in his hand, surrounded by half finished things: an open guitar case, a half painted canvas, an unbuilt shelf, one lamp.",
        "f": "An Indian husband about thirty in a dark red shirt looking away with an embarrassed half smile, his wife in a yellow saree with folded arms looking at him, warm kitchen light.",
        "g": "The red planet Mars, the giant striped planet Jupiter and a bright full moon close together in a deep blue and crimson night sky, golden light rays, above a dark silhouetted Indian hill temple.",
        "h": "An Indian man about thirty with short hair and light beard in a dark red shirt smiling proudly, finishing a painting on a canvas in bright morning light, sun rays through the window.",
        "i": "An Indian man about thirty in a dark red shirt about to sign a paper on a table in a hurry, pen in hand, another person's hand pushing the paper towards him, tense blue light.",
        "j": "An Indian man about thirty in a dark red shirt with joined hands and gentle wet eyes asking his wife in a yellow saree for forgiveness, she smiles, New Year fireworks far behind over the city at night.",
        "k": "Hanuman ji standing majestically with a golden mace on his shoulder and one hand raised in blessing, kind face, saffron cloth, golden halo, glowing saffron sky at dawn."}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
KEY = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}


def hear(path):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {**KEY, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


def take(job):
    i, n, pace, temp = job
    try:
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": LINES[i], "target_language_code": "hi-IN", "speaker": "gokul", "model": "bulbul:v3", "pace": pace, "temperature": temp, "speech_sample_rate": 24000}, KEY)
        p = out / f"v-m{i}-{n}.wav"; p.write_bytes(base64.b64decode(d["audios"][0])); return f"HEARD {i}-{n} | {hear(p)}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD {i}-{n} | {type(exc).__name__} {str(exc)[:120]}"


with ThreadPoolExecutor(3) as pool:
    for line in pool.map(take, [(i, n, p, t) for i in range(len(LINES)) for n, p, t in ((1, 1.0, .7), (2, 1.04, .85))]):
        print(line, flush=True)
for n, (k, text) in enumerate(PICS.items()):
    try:
        form = {"prompt": text + LOOK, "width": "768", "height": "1344", "seed": str(260 + n)}
        Image.open(io.BytesIO(makeover_stages._cf(bal_hanuman.MODEL, form=form))).convert("RGB").save(out / f"k-m{k}.jpg", quality=94); print("HEARD picture", k, "ok", flush=True)
    except Exception as exc:  # noqa: BLE001
        print("HEARD picture", k, str(exc)[:120], flush=True)
        second = [os.environ.get(x) for x in ("CF_ACCOUNT_ID_2", "CF_API_TOKEN_2")]
        if "429" in str(exc) and os.environ["CF_ACCOUNT_ID"] == second[0]:
            break
        if "429" in str(exc):
            os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = second
