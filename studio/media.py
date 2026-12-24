"""Pictures (Cloudflare Workers AI, flux-1-schnell) and Khoji's voice (Sarvam bulbul:v3)."""
from functools import lru_cache
import base64, hashlib, json, os, time, urllib.request, urllib.error, wave
import limits

STYLE = "3D animated movie still, cinematic lighting, volumetric light, highly detailed, rich colors, no text, no letters, no words, no logos, "
# Owner (13 Dec): "thodi realistic lage, cinematic" — Khoji's pictures as real film stills (Khoji stays the mascot)
REAL_STYLE = ("Photorealistic cinematic film still, real place in India, natural light with soft volumetric light, "
              "shot on 35mm lens, shallow depth of field, realistic textures, true-to-life colours, no cartoon, "
              "no text, no letters, no words, no logos, ")
# voice speed and pitch per mood, so a sad line is slower and a warning is quicker
PACE = {"teach": 1.03, "normal": 0.94, "happy": 1.0, "laugh": 1.02, "sad": 0.84, "angry": 1.06, "wow": 0.96, "shy": 0.9}


def _post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def image_file(topic_dir, image):
    if image.startswith("@"):
        return os.path.join(topic_dir, "img", image[1:] + ".jpg")
    return os.path.join(topic_dir, "img", hashlib.sha1(image.encode()).hexdigest()[:12] + ".jpg")


def make_images(topic_dir, lines, log=print, *, style=STYLE, extra=None):
    """extra: more request fields (e.g. {"seed": n} so a set of pictures shares one look). If Cloudflare refuses
    them (HTTP 400), the pictures are made without them; a picture never fails because of an extra field."""
    extra = dict(extra or {})
    # Owner (21 Dec, "key 3 lagi hai"): the channel's own Cloudflare account first, then a second one the same
    # channel may use (CF_ACCOUNT_ID_2 / CF_API_TOKEN_2) when the first one's free daily picture limit is used up.
    accounts = [(os.environ.get("CF_ACCOUNT_ID"), os.environ.get("CF_API_TOKEN"))]
    second = (os.environ.get("CF_ACCOUNT_ID_2"), os.environ.get("CF_API_TOKEN_2"))
    if all(second) and second != accounts[0]:
        accounts.append(second)
    acc, tok = accounts.pop(0)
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
                          {"prompt": style + prompt, "steps": 4, **extra}, {"Authorization": "Bearer " + tok})
                open(f, "wb").write(base64.b64decode(d["result"]["image"]))
                log(f"picture {n}/{len(todo)} ok")
                break
            except urllib.error.HTTPError as e:
                msg = e.read()[:300].decode("utf-8", "replace")
                if e.code in (401, 403) or '"code":10000' in msg.replace(" ", "") or "Authentication error" in msg:
                    raise RuntimeError("Cloudflare token galat hai ya uski permission nahi (401). Sahayak → Khoj Studio → 🔑 Chaabiyan mein naya 'Workers AI' API token lagao.")
                if e.code == 400 and extra:
                    log(f"picture {n}: Cloudflare refused {sorted(extra)} ({msg[:120]}); without them")
                    extra = {}
                    continue
                if e.code == 429 or "neurons" in msg or "limit" in msg.lower():
                    if accounts:
                        acc, tok = accounts.pop(0)
                        log(f"picture {n}: Cloudflare free limit used up on this account; the next account takes over")
                        continue
                    import hf_image             # the second free way, when a Hugging Face account is set
                    rest = [(style + p, f_) for p, f_ in todo[n - 1:]]
                    if not any(p.startswith("@") for p, _ in todo[n - 1:]) and hf_image.make(rest, log) == len(rest):
                        limits.note("cloudflare", "used-up", f"{n - 1} of {len(todo)} pictures made; the rest from the free Space")
                        return
                    limits.note("cloudflare", "used-up", f"{n - 1} of {len(todo)} pictures made")
                    raise RuntimeError("Cloudflare daily free picture limit is used up. Run again tomorrow: finished pictures are kept.")
                log(f"picture {n} error {e.code}: {msg}")
                time.sleep(4 * (tr + 1))
            except Exception as e:
                log(f"picture {n} error: {e}")
                time.sleep(4 * (tr + 1))
        else:
            raise RuntimeError(f"Picture failed 4 times: {prompt[:80]}")
    if todo:
        limits.note("cloudflare", "ok", f"{len(todo)} pictures made")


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
    h = hashlib.sha1(f"{delivery}{speaker}|{line.get('mood')}|{line.get('style', '')}|{line['text']}".encode()).hexdigest()[:14]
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
                               "pace": {"filmy": 0.97, "shayari": 0.91}.get(l.get("style"), PACE.get(l.get("mood"), 0.94)), "speech_sample_rate": 24000}, {"api-subscription-key": key})
                    open(f, "wb").write(base64.b64decode(d["audios"][0]))
                    break
                except urllib.error.HTTPError as e:
                    if e.code in (400, 401, 402, 403):     # credit / limit / key: asking again does not help
                        raise RuntimeError(f"SARVAM_UNAVAILABLE: HTTP {e.code}") from e
                    log(f"voice {n} error: {e}")
                    time.sleep(3 * (tr + 1))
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


# Owner (13 Dec): Sarvam's credit is used up, so Khoji's voice falls back to the free Microsoft Madhur voice
# (Hindi only); Sarvam comes back by itself once it has credit again. One voice for the whole video.
MADHUR = "hi-IN-MadhurNeural"
SWARA = "hi-IN-SwaraNeural"      # owner (19 Dec): a lady's voice for the exam quiz channel
MADHUR_RATE = {"teach": "+8%", "sad": "-6%", "shy": "-2%", "happy": "+6%", "laugh": "+6%", "angry": "+8%", "wow": "+4%"}


MADHUR_QUICKER = 10   # owner (15 Dec): "thodi tej bolo madhur voice m" — every line 10 % quicker
MADHUR_WAITS = (10, 20, 40, 60, 90)   # Microsoft drops the connection now and then (14 Dec): 6 tries, ~3.5 min


def madhur_voices(cache_dir, lines, log=print, synth=None, faster=0, *, voice=MADHUR, pitch="+0Hz"):
    """[(wav path, seconds)] with the free Microsoft Madhur voice (edge-tts), pace from each line's mood.
    faster: extra percent on every line's rate (the Short's 55 s guard). voice: another edge-tts voice (SWARA)."""
    import asyncio, subprocess

    async def edge(text, rate, path):
        import edge_tts
        await asyncio.wait_for(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(path)), timeout=90)
    synth = synth or (lambda text, rate, path: asyncio.run(edge(text, rate, path)))
    cache_dir = os.path.join(cache_dir, "madhur")
    os.makedirs(cache_dir, exist_ok=True)
    out = []
    for n, l in enumerate(lines, 1):
        rate = f"{int(MADHUR_RATE.get(l.get('mood'), '+2%').rstrip('%')) + MADHUR_QUICKER + faster:+d}%"
        f = voice_file(cache_dir, l, voice + rate + ("" if pitch == "+0Hz" else pitch))
        if not os.path.exists(f):
            mp3 = f + ".mp3"
            for tr in range(len(MADHUR_WAITS) + 1):
                try:
                    synth(spoken(l), rate, mp3)
                    break
                except Exception as e:  # noqa: BLE001 — a dropped connection: try again
                    log(f"Madhur voice {n} error: {type(e).__name__}")
                    if tr == len(MADHUR_WAITS):
                        raise RuntimeError(f"Madhur voice failed {tr + 1} times for line {n}") from e
                    time.sleep(MADHUR_WAITS[tr])
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", mp3, "-af", "apad=pad_dur=0.3",
                            "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", f + ".tmp.wav"], check=True)
            os.replace(f + ".tmp.wav", f)
            os.remove(mp3)
        w = wave.open(f)
        out.append((f, w.getnframes() / w.getframerate()))
        w.close()
    log(f"voice (Microsoft {voice.split('-')[2].replace('Neural', '')}): {len(lines)} lines ready")
    return out
