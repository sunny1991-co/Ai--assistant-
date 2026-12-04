"""Pictures (Cloudflare Workers AI, flux-1-schnell) and Khoji's voice (Sarvam bulbul:v3)."""
from functools import lru_cache
import base64, hashlib, json, os, time, urllib.request, urllib.error, wave

STYLE = "3D animated movie still, cinematic lighting, volumetric light, highly detailed, rich colors, no text, no letters, no words, no logos, "
# voice speed and pitch per mood, so a sad line is slower and a warning is quicker
PACE = {"normal": 0.94, "happy": 1.0, "laugh": 1.02, "sad": 0.84, "angry": 1.06, "wow": 0.96, "shy": 0.9}


def _post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def image_file(topic_dir, image):
    if image.startswith("@"):
        return os.path.join(topic_dir, "img", image[1:] + ".jpg")
    return os.path.join(topic_dir, "img", hashlib.sha1(image.encode()).hexdigest()[:12] + ".jpg")


def make_images(topic_dir, lines, log=print, *, style=STYLE):
    acc, tok = os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN")
    os.makedirs(os.path.join(topic_dir, "img"), exist_ok=True)
    todo = []
    for l in lines:
        f = image_file(topic_dir, l["image"])
        if not os.path.exists(f) and l["image"] not in [t[0] for t in todo]:
            todo.append((l["image"], f))
    for n, (prompt, f) in enumerate(todo, 1):
        if prompt.startswith("@"):
            raise RuntimeError(f"Picture file missing: img/{prompt[1:]}.jpg")
        if not (acc and tok):
            raise RuntimeError("Add CF_ACCOUNT_ID and CF_API_TOKEN (Cloudflare) in GitHub → Settings → Secrets → Actions.")
        for tr in range(4):
            try:
                d = _post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell",
                          {"prompt": style + prompt, "steps": 4}, {"Authorization": "Bearer " + tok})
                open(f, "wb").write(base64.b64decode(d["result"]["image"]))
                log(f"picture {n}/{len(todo)} ok")
                break
            except urllib.error.HTTPError as e:
                msg = e.read()[:300].decode("utf-8", "replace")
                if e.code in (401, 403) or '"code":10000' in msg.replace(" ", "") or "Authentication error" in msg:
                    raise RuntimeError("Cloudflare token galat hai ya uski permission nahi (401). Sahayak → Khoj Studio → 🔑 Chaabiyan mein naya 'Workers AI' API token lagao.")
                if e.code == 429 or "neurons" in msg or "limit" in msg.lower():
                    raise RuntimeError("Cloudflare daily free picture limit is used up. Run again tomorrow: finished pictures are kept.")
                log(f"picture {n} error {e.code}: {msg}")
                time.sleep(4 * (tr + 1))
            except Exception as e:
                log(f"picture {n} error: {e}")
                time.sleep(4 * (tr + 1))
        else:
            raise RuntimeError(f"Picture failed 4 times: {prompt[:80]}")


def spoken(l):
    """Shayari: a pause between the two lines; filmy: a dramatic pause before the punch."""
    t = l["text"]
    if l.get("style") == "shayari":
        t = t.replace(" / ", "... ").replace("/", "... ")
    elif l.get("style") == "filmy":
        t = t.replace("—", "… ", 1)
    return t


@lru_cache(maxsize=2048)
def english(text):
    if not any("\u0900" <= ch <= "\u097f" for ch in text):
        return text
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise RuntimeError("SARVAM_API_KEY is required for English translation")
    for attempt in range(4):
        try:
            result = _post("https://api.sarvam.ai/translate",
                           {"input": text, "source_language_code": "hi-IN", "target_language_code": "en-IN"},
                           {"api-subscription-key": key})
            translated = result["translated_text"].strip()
            if not translated or any("\u0900" <= ch <= "\u097f" for ch in translated):
                raise ValueError("Incomplete English translation")
            return translated
        except (OSError, KeyError, ValueError) as exc:
            if attempt == 3:
                raise RuntimeError("English translation failed") from exc
            time.sleep(2 ** attempt)


def voice_file(cache_dir, line, speaker):
    delivery = "performance-v2:" if line.get("style") in ("filmy", "shayari") else ""
    h = hashlib.sha1(f"{delivery}{speaker}|{line['mood']}|{line.get('style', '')}|{line['text']}".encode()).hexdigest()[:14]
    return os.path.join(cache_dir, h + ".wav")


def make_voices(cache_dir, lines, speaker="shubh", log=print, language="hi-IN"):
    key = os.environ.get("SARVAM_API_KEY")
    os.makedirs(cache_dir, exist_ok=True)
    if language != "hi-IN":
        cache_dir = os.path.join(cache_dir, language)
        os.makedirs(cache_dir, exist_ok=True)
    out = []
    for n, l in enumerate(lines, 1):
        f = voice_file(cache_dir, l, speaker)
        if not os.path.exists(f):
            if not key:
                raise RuntimeError("Add SARVAM_API_KEY in GitHub → Settings → Secrets → Actions.")
            for tr in range(4):
                try:
                    d = _post("https://api.sarvam.ai/text-to-speech",
                              {"text": spoken(l), "target_language_code": language, "speaker": speaker, "model": "bulbul:v3",
                               "pace": {"filmy": 0.97, "shayari": 0.91}.get(l.get("style"), PACE.get(l["mood"], 0.94)), "speech_sample_rate": 24000}, {"api-subscription-key": key})
                    open(f, "wb").write(base64.b64decode(d["audios"][0]))
                    break
                except Exception as e:
                    log(f"voice {n} error: {e}")
                    time.sleep(3 * (tr + 1))
            else:
                raise RuntimeError(f"Voice failed 4 times for line {n}")
        w = wave.open(f)
        out.append((f, w.getnframes() / w.getframerate()))
        w.close()
    log(f"voice: {len(lines)} lines ready")
    return out
