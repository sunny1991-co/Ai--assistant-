"""Music Studio (master workflow step 3): an original Hindi bhajan or aarti, sung by ACE-Step 1.5 on Kaggle's free GPU.

1. Lyrics: Gemini writes new Hindi lyrics with ACE-Step's section tags ([Verse], [Chorus], ...). They are original: a
   known aarti or bhajan is never copied (copyright and the channel's "no copied content" rule).
2. Song: a private Kaggle notebook installs ACE-Step 1.5 the way its official README says (git clone + uv sync;
   MIT licence; the models download from Hugging Face on first use) and sings the lyrics: the turbo model, one song,
   MP3. Nothing paid: Kaggle's free T4 only.
3. Finish: silence trimmed at both ends, loudness -14 LUFS with true peak at most -1.5 dBTP (no clipping),
   song.mp3 (192 kbps).
4. Video: devotional pictures (Cloudflare, like the aarti studio) with a slow zoom, 1920×1080 long.mp4 + thumbnail.
   final_check.py checks it before it is published.

Owner (15 Dec): "bs main bhajan aur song likhun aur pura song automatic bane". With --lyrics-file the owner's own
lyrics are used instead of step 1: Gemini improves rhyme and metre and adds the section tags (owner chose "Gemini
sudhaar bhi kare"); without Gemini a plain tagger keeps every word. Kinds: bhajan, aarti, or an ordinary song.

    python3 studio/music_studio.py DEITY [--kind bhajan|aarti] [--style "..."] --out DIR
    python3 studio/music_studio.py [DEITY] --lyrics-file bol.txt [--title "..."] [--kind bhajan|aarti|song] --out DIR
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

REPO = "https://github.com/ACE-Step/ACE-Step-1.5.git"
DIT = "acestep-v15-turbo"          # 8 steps; README: the fastest, "Very High" quality
LM = "acestep-5Hz-lm-0.6B"         # the smallest planner: fits a 16 GB T4 next to the DiT
SECONDS = (120, 240)               # a full song, not a jingle; ACE-Step takes 10-600 s
WAIT_MINUTES = 55                  # install (~10 min) + model download + a song; Kaggle stops itself after this
KINDS = {"bhajan": "भजन", "aarti": "आरती", "song": "गाना"}
STYLES = {"bhajan": "Indian devotional bhajan, warm male lead vocal in Hindi, harmonium, tabla, flute, manjira, "
                    "gentle congregation chorus, peaceful and uplifting, temple ambience",
          "aarti": "Indian temple aarti, devotional Hindi vocals with a congregation, harmonium, dholak, manjira, "
                   "conch and temple bells, rising joyful refrain, traditional and reverent",
          "song": "Hindi melodic song, warm expressive lead vocal in Hindi, acoustic guitar, piano, soft strings, "
                  "gentle drums, emotional and catchy chorus, modern Indian production"}

KERNEL = r'''
import inspect, json, os, pathlib, shutil, subprocess, sys, time, traceback
out = pathlib.Path("/kaggle/working"); report = {"model": "ACE-Step 1.5 " + DIT, "clips": {}}
t0 = time.time()
def step(name):
    report.setdefault("steps", []).append([name, round(time.time() - t0)])
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
try:
    root = pathlib.Path("/tmp/ace")            # outside /kaggle/working: models never become notebook output
    # Prefer the runner's existing uv; Kaggle's pip bootstrap can be blocked or rate-limited.
    uv_bin = shutil.which("uv")
    if not uv_bin:
        # Kaggle images may mark system Python as externally managed (PEP 668).
        # Try the safe user install first, then opt out only for this disposable notebook.
        pip_args = [sys.executable, "-m", "pip", "install", "--user",
                    "--disable-pip-version-check", "--no-warn-script-location", "uv"]
        install = subprocess.run(pip_args, text=True, capture_output=True)
        report["pip_attempts"] = [{"returncode": install.returncode,
                                   "stdout": install.stdout[-1200:],
                                   "stderr": install.stderr[-2000:]}]
        candidates = [shutil.which("uv"),
                      str(pathlib.Path.home() / ".local" / "bin" / "uv"),
                      str(pathlib.Path(sys.prefix) / "bin" / "uv")]
        uv_bin = next((p for p in candidates if p and pathlib.Path(p).is_file()), None)
        if install.returncode or not uv_bin:
            retry = subprocess.run(pip_args[:-1] + ["--break-system-packages", "uv"],
                                   text=True, capture_output=True)
            report["pip_attempts"].append({"returncode": retry.returncode,
                                           "stdout": retry.stdout[-1200:],
                                           "stderr": retry.stderr[-2000:]})
            candidates = [shutil.which("uv"),
                          str(pathlib.Path.home() / ".local" / "bin" / "uv"),
                          str(pathlib.Path(sys.prefix) / "bin" / "uv")]
            uv_bin = next((p for p in candidates if p and pathlib.Path(p).is_file()), None)
            install = retry
        if install.returncode or not uv_bin:
            report["error"] = "uv unavailable after user and PEP 668 bootstrap attempts"
            step("uv-bootstrap-failed")
            raise RuntimeError(report["error"])
    if not uv_bin:
        raise RuntimeError("uv install completed but executable was not found on PATH")
    report["uv"] = subprocess.check_output([uv_bin, "--version"], text=True).strip()
    subprocess.run(["git", "clone", "--depth", "1", REPO, str(root)], check=True)
    subprocess.run([uv_bin, "sync"], cwd=root, check=True)
    step("installed")
    subprocess.run([uv_bin, "run", "acestep-download"], cwd=root, check=True)       # README "Model Download"
    step("models")
    job = {"caption": CAPTION, "lyrics": LYRICS, "duration": DURATION, "language": LANGUAGE}
    (root / "job.json").write_text(json.dumps(job, ensure_ascii=False))
    (root / "sing.py").write_text(SING)
    r = subprocess.run([uv_bin, "run", "python", "sing.py"], cwd=root, capture_output=True, text=True)
    print(r.stdout[-4000:], r.stderr[-4000:])
    sung = json.loads((root / "sung.json").read_text()) if (root / "sung.json").exists() else {}
    report.update(sung)
    if sung.get("ok"):
        shutil.copy(sung["path"], out / ("song" + pathlib.Path(sung["path"]).suffix))
        report["clips"]["song"] = {"ok": True, "file": "song" + pathlib.Path(sung["path"]).suffix}
    else:
        report["error"] = sung.get("error") or r.stderr[-1500:]
    step("sung")
except Exception as exc:
    report["error"] = repr(exc)[:1500]; report["trace"] = traceback.format_exc()[-3000:]
report["seconds"] = round(time.time() - t0)
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
'''

# Runs inside ACE-Step's own environment (uv run), with the API from its docs/en/INFERENCE.md.
SING = r'''
import inspect, json, pathlib, traceback
job = json.loads(pathlib.Path("job.json").read_text())
result = {"ok": False}
try:
    import torch
    from acestep.handler import AceStepHandler
    from acestep.llm_inference import LLMHandler
    from acestep.inference import GenerationParams, GenerationConfig, generate_music
    result["gpu"] = torch.cuda.get_device_name(0)
    def call(fn, **kw):
        """INFERENCE.md: offload_to_cpu and int8 quantization for GPUs under 20 GB; passed only if this version has them."""
        names = inspect.signature(fn).parameters
        return fn(**{k: v for k, v in kw.items() if k in names or any(p.kind == p.VAR_KEYWORD for p in names.values())})
    dit, llm = AceStepHandler(), LLMHandler()
    call(dit.initialize_service, project_root=str(pathlib.Path.cwd()), config_path="DIT_NAME", device="cuda",
         offload_to_cpu=True)
    try:
        call(llm.initialize, checkpoint_dir=str(pathlib.Path.cwd() / "checkpoints"), lm_model_path="LM_NAME",
             backend="vllm", device="cuda", offload_to_cpu=True)
        result["lm_backend"] = "vllm"
    except Exception as exc:                  # GPU_COMPATIBILITY.md: the PyTorch backend works everywhere
        result["vllm_error"] = repr(exc)[:300]
        call(llm.initialize, checkpoint_dir=str(pathlib.Path.cwd() / "checkpoints"), lm_model_path="LM_NAME",
             backend="pt", device="cuda", offload_to_cpu=True)
        result["lm_backend"] = "pt"
    def to_float32():
        """22 Dec: Kaggle's T4 (pre-Ampere) runs ACE-Step in float16 and gave "NaN or Inf latents"; its own message
        says the fix is float32. Every model the handler holds is turned to float32 and the handler's dtype with it."""
        for name, value in list(vars(dit).items()):
            if isinstance(value, torch.nn.Module):
                setattr(dit, name, value.float())
        dit.dtype = torch.float32
        result["dtype"] = "float32"
    res = None
    tries = [job["language"], "unknown"]
    for language in tries:     # "unknown": the planner detects the language from the lyrics
        params = GenerationParams(caption=job["caption"], lyrics=job["lyrics"], duration=job["duration"],
                                  vocal_language=language, inference_steps=8, shift=3.0)
        config = GenerationConfig(batch_size=1, audio_format="mp3")
        try:
            res = generate_music(dit, llm, params, config, save_dir=str(pathlib.Path.cwd() / "songs"))
        except Exception as exc:
            result.setdefault("tries", []).append([language, repr(exc)[:300]])
            if "NaN" in repr(exc) and result.get("dtype") != "float32":
                to_float32()
                tries.insert(tries.index(language) + 1, language)
            continue
        result["vocal_language"] = language
        if res is not None and res.success and res.audios:
            break
        result.setdefault("tries", []).append([language, str(res.error)[:300]])
        if "NaN" in str(res.error) and result.get("dtype") != "float32":
            to_float32()
            tries.insert(tries.index(language) + 1, language)     # the same language again, now in float32
    if res is not None and res.success and res.audios:
        a = res.audios[0]
        result.update(ok=True, path=a["path"], key=a.get("key"), seed=(a.get("params") or {}).get("seed"))
    else:
        result["error"] = str(res.error if res is not None else result.get("tries"))[:1500]
except Exception as exc:
    result["error"] = repr(exc)[:1500]; result["trace"] = traceback.format_exc()[-3000:]
pathlib.Path("sung.json").write_text(json.dumps(result, ensure_ascii=False, default=str))
'''


def kernel_source(caption, lyrics, duration, language="hi"):
    sing = SING.replace("DIT_NAME", DIT).replace("LM_NAME", LM)
    head = (f"REPO = {REPO!r}\nDIT = {DIT!r}\nCAPTION = {caption!r}\nLYRICS = {lyrics!r}\n"
            f"DURATION = {float(duration)!r}\nLANGUAGE = {language!r}\nSING = {sing!r}\n")
    return head + KERNEL


def ask_writer(key, sleep=time.sleep):
    """A prompt → reply function that does not give up when Gemini is busy (15 Dec: one 503 stopped a song):
    Gemini again after a pause, its second model, then Sarvam and Cloudflare Workers AI if their keys are there.
    Every reply still has to pass check_lyrics."""
    import writer

    def ask(prompt):
        errors = []
        if key:
            for wait in (0, 20, 60):
                if wait:
                    sleep(wait)
                codes = []
                for model in writer.PLAIN_MODELS:
                    try:
                        return writer.gemini_plain(prompt, key, models=(model,))[0]
                    except Exception as exc:  # noqa: BLE001 — busy (503), limit (429), anything: try the next
                        codes.append(getattr(exc, "code", None))
                        errors.append(f"Gemini {model}: {codes[-1] or type(exc).__name__}")
                if set(codes) & {400, 401, 403}:
                    break               # a bad key or request: waiting does not help
        if os.environ.get("SARVAM_API_KEY"):
            try:
                return writer.sarvam(prompt, os.environ["SARVAM_API_KEY"])[0]
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Sarvam: {getattr(exc, 'code', type(exc).__name__)}")
        if os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):
            try:
                return writer.cloudflare(prompt, os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"])[0]
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Cloudflare: {type(exc).__name__}")
        raise RuntimeError("बोल लिखने वाली कोई सेवा नहीं चली: " + "; ".join(errors))
    return ask


TAGS = re.compile(r"^\[(Intro|Verse(?: \d)?|Pre-Chorus|Chorus|Bridge|Interlude|Outro)\]$")


def check_lyrics(text):
    """ACE-Step section tags on their own lines, Devanagari words, a chorus that comes back, a singable length."""
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    tags = [l for l in lines if l.startswith("[")]
    sung = [l for l in lines if not l.startswith("[")]
    problems = []
    if any(not TAGS.match(t) for t in tags):
        problems.append("अनजान section tag: " + ", ".join(t for t in tags if not TAGS.match(t)))
    if sum(1 for t in tags if t == "[Chorus]") < 2:
        problems.append("मुखड़ा ([Chorus]) कम से कम दो बार चाहिए")
    if not 12 <= len(sung) <= 40:
        problems.append(f"{len(sung)} पंक्तियाँ; 12–40 चाहिए")
    if any(not re.search(r"[ऀ-ॿ]", l) for l in sung):
        problems.append("हर पंक्ति देवनागरी में हो")
    if len(text) > 4000:
        problems.append("बोल 4000 अक्षर से लंबे (ACE-Step की सीमा 4096)")
    return problems


# owner (16 Dec): "per day videos automatic banni chahiye sari youtube k search k baad" — one new bhajan every day,
# for the deity of the weekday (Python: Monday = 0), its mood guided by what people search on YouTube that day.
DAILY_DEITY = {0: "शिव", 1: "हनुमान", 2: "गणेश", 3: "विष्णु", 4: "दुर्गा माँ", 5: "शनि देव", 6: "सूर्य देव"}
SEARCH_AS = {"शिव": "shiv", "हनुमान": "hanuman", "गणेश": "ganesh", "विष्णु": "vishnu", "दुर्गा माँ": "durga maa",
             "शनि देव": "shani dev", "सूर्य देव": "surya dev"}


def daily_pick(day=None, suggest=None):
    """(deity, theme) for the daily bhajan. The theme is up to three YouTube search suggestions for the deity's bhajans:
    only a demand signal for the mood (nothing is copied; Gemini writes new lines). No network: no theme."""
    import datetime as dt
    day = day or dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    deity = DAILY_DEITY[day.weekday()]
    if suggest is None:
        import yt_topics
        suggest = yt_topics.suggest
    seen, picked = set(), []
    for q in (f"{SEARCH_AS[deity]} bhajan", f"{deity} भजन"):
        for x in suggest(q) or []:
            x = " ".join(str(x).split())[:60]
            if x and x.lower() not in seen and not re.search(r"https?:|www\.|\d{3,}", x):
                seen.add(x.lower())
                picked.append(x)
    return deity, ", ".join(picked[:3])


def write_lyrics(deity, kind, key, ask=None, theme=""):
    """New Hindi lyrics from Gemini, checked; one more try with the problems named. For an ordinary song (kind
    "song") `theme` is what it is about (owner: "M kuch nahi likhunga, gemini se likhao pura song")."""
    import writer
    ask = ask or ask_writer(key)
    word = KINDS[kind]
    if kind == "song":
        about = theme.strip() or "ज़िंदगी, उम्मीद और परिवार का प्यार"
        deity = about
        prompt = f"""इस विषय पर एक बिल्कुल नया, मौलिक हिंदी गाना लिखिए (देवनागरी): {about}।
नियम:
- किसी फ़िल्मी या प्रकाशित गीत की पंक्तियाँ न लें, न थोड़ा बदलकर (कॉपीराइट)।
- सरल, दिल को छूने वाली, गाने लायक़ भाषा; हर पंक्ति 5–9 शब्द; तुकबंदी; सकारात्मक भाव।
- संरचना ACE-Step के टैग में, हर टैग अपनी पंक्ति पर: [Intro], [Verse 1], [Chorus], [Verse 2], [Chorus], [Bridge], [Chorus], [Outro]।
- [Intro] और [Outro] में 1–2 पंक्तियाँ; हर [Verse] 4 पंक्तियाँ; [Chorus] (मुखड़ा) 4 पंक्तियाँ, हर बार वही।
- किसी असली व्यक्ति, ब्रांड या राजनीति का नाम नहीं।
केवल JSON लौटाइए: {{"title": "छोटा शीर्षक", "lyrics": "पूरे बोल टैग सहित, पंक्तियाँ \\n से अलग"}}"""
        return _ask_lyrics(ask, prompt, about)
    prompt = f"""{deity} के लिए एक बिल्कुल नई, मौलिक हिंदी {word} लिखिए (देवनागरी)।
नियम:
- किसी प्रसिद्ध या प्रकाशित {word} की पंक्तियाँ न लें, न थोड़ा बदलकर (कॉपीराइट)। "ॐ जय जगदीश हरे" जैसी ज्ञात पंक्तियाँ नहीं।
- सरल, भक्तिभाव वाली, गाने लायक़ भाषा; हर पंक्ति 5–9 शब्द; तुकबंदी।
- संरचना ACE-Step के टैग में, हर टैग अपनी पंक्ति पर: [Intro], [Verse 1], [Chorus], [Verse 2], [Chorus], [Bridge], [Chorus], [Outro]।
- [Intro] और [Outro] में 1–2 पंक्तियाँ; हर [Verse] 4 पंक्तियाँ; [Chorus] (मुखड़ा) 4 पंक्तियाँ, हर बार वही।
- {deity} के बारे में केवल परंपरा में प्रचलित, सर्वमान्य बातें; कोई चमत्कार का दावा या वादा नहीं।
{f"- आज लोग YouTube पर यह खोज रहे हैं: {theme.strip()}। इनसे केवल भाव/मनोदशा लीजिए; इनमें किसी गीत का नाम या पंक्ति हो तो उसे बिल्कुल न लें।" + chr(10) if theme.strip() else ""}केवल JSON लौटाइए: {{"title": "छोटा शीर्षक", "lyrics": "पूरे बोल टैग सहित, पंक्तियाँ \\n से अलग"}}"""
    return _ask_lyrics(ask, prompt, f"{deity} {word}")


def _ask_lyrics(ask, prompt, fallback_title):
    last = []
    for _ in range(2):
        raw = ask(prompt + ("\nपिछली बार की समस्याएँ: " + "; ".join(last) if last else ""))
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        lyrics = data.get("lyrics", "").replace("\\n", "\n").strip()
        last = check_lyrics(lyrics)
        if not last:
            return data.get("title", "").strip() or fallback_title, lyrics
    raise RuntimeError("बोल ठीक नहीं बने: " + "; ".join(last))


def stanzas(text):
    """The owner's lyrics as stanzas: blank lines split them; a stanza without blank lines is cut into fours.
    Any tags or notes the owner wrote in brackets are dropped (the tagger sets its own)."""
    blocks, cur = [], []
    for line in text.replace("\r", "").splitlines():
        line = line.strip()
        if line.startswith("[") or line.startswith("("):
            line = ""
        if line:
            cur.append(line)
        elif cur:
            blocks.append(cur); cur = []
    if cur:
        blocks.append(cur)
    if len(blocks) == 1 and len(blocks[0]) > 6:
        blocks = [blocks[0][i:i + 4] for i in range(0, len(blocks[0]), 4)]
    return blocks


def tag_lyrics(text):
    """Every word of the owner's lyrics, with ACE-Step tags: the stanza that repeats most (else the first) is the
    mukhda ([Chorus]), sung after every antara ([Verse n]) and at least twice."""
    blocks = stanzas(text)
    if not blocks:
        raise RuntimeError("बोल खाली हैं")
    seen = {}
    for b in blocks:
        seen[tuple(b)] = seen.get(tuple(b), 0) + 1
    chorus = max(seen, key=lambda k: (seen[k], -blocks.index(list(k))))
    verses = [b for b in blocks if tuple(b) != chorus]
    out = ["[Chorus]", *chorus]
    for n, v in enumerate(verses, 1):
        out += [f"[Verse {min(n, 9)}]", *v, "[Chorus]", *chorus]
    if not verses:
        out += ["[Chorus]", *chorus]
    return "\n".join(out)


def words(text):
    return {w for w in re.findall(r"[\wऀ-ॿ]+", text.lower()) if not w.isdigit()} - {"verse", "chorus", "intro",
                                                                                      "outro", "bridge", "pre"}


def kept_share(own, lyrics):
    """How much of the owner's lyrics is still there: the share of their lines whose words are at least half found
    in one sung line (rhyme and metre may change a word or two; a different song keeps almost none)."""
    mine = [words(l) for l in own.splitlines() if words(l)]
    sung = [words(l) for l in lyrics.splitlines() if l.strip() and not l.strip().startswith("[")]
    if not mine:
        return 1.0
    return sum(1 for m in mine if any(len(m & s) >= len(m) / 2 for s in sung)) / len(mine)


def polish_lyrics(text, kind, key, title="", ask=None):
    """The owner's lyrics made singable: Gemini improves rhyme and metre and adds tags, keeping their meaning
    (checked: most of the owner's words stay). Returns (title, lyrics, how); without Gemini the tagger keeps every word."""
    import writer
    text = text.strip()
    if not text:
        raise RuntimeError("बोल खाली हैं")
    if len(text) > 4000:
        raise RuntimeError("बोल 4000 अक्षर से लंबे हैं")
    word = KINDS[kind]
    last = []
    if key:
        ask = ask or ask_writer(key)
        prompt = f"""ये बोल स्वामी (चैनल मालिक) ने खुद लिखे हैं। इन्हें एक हिंदी {word} के रूप में गाने लायक़ बनाइए (देवनागरी)।
नियम:
- भाव, कहानी और ज़्यादातर शब्द वही रहें; सिर्फ़ तुक, लय और मात्रा सुधारें। रोमन में लिखे शब्द देवनागरी में लिखें।
- कोई प्रसिद्ध या प्रकाशित गीत/भजन की पंक्ति न जोड़ें (कॉपीराइट)।
- संरचना ACE-Step के टैग में, हर टैग अपनी पंक्ति पर: [Intro], [Verse 1], [Chorus], [Verse 2], [Chorus], [Bridge], [Outro] जैसे।
- [Chorus] (मुखड़ा) कम से कम दो बार, हर बार वही; कुल 12–40 गाई जाने वाली पंक्तियाँ।
- बोल में कोई टिप्पणी या अंग्रेज़ी नोट नहीं।
केवल JSON लौटाइए: {{"title": "छोटा शीर्षक", "lyrics": "पूरे बोल टैग सहित, पंक्तियाँ \\n से अलग"}}

स्वामी के बोल:
{text}"""
        for _ in range(2):
            try:
                raw = ask(prompt + ("\nपिछली बार की समस्याएँ: " + "; ".join(last) if last else ""))
                data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
            except Exception as exc:  # noqa: BLE001 — Gemini busy or a broken reply: the tagger below
                last = [f"Gemini: {type(exc).__name__}"]
                break
            lyrics = str(data.get("lyrics", "")).replace("\\n", "\n").strip()
            last = check_lyrics(lyrics)
            # (lyrics typed in Roman letters come back in Devanagari, so this check is for Devanagari lyrics only)
            if re.search(r"[ऀ-ॿ]", text) and not re.search(r"[A-Za-z]{3}", text) and kept_share(text, lyrics) < 0.5:
                last.append("स्वामी के बोल के ज़्यादातर शब्द बदल गए; भाव और शब्द वही रखें")
            if not last:
                return title.strip() or str(data.get("title", "")).strip() or word, lyrics, "gemini"
    lyrics = tag_lyrics(text)
    problems = check_lyrics(lyrics)
    if problems:
        raise RuntimeError("बोल से गाना नहीं बन सकता: " + "; ".join(problems + last))
    first = next((l for l in lyrics.splitlines() if not l.startswith("[")), word)
    return title.strip() or first[:40], lyrics, "tagger"


def duration_for(lyrics):
    """About 4.5 s a sung line plus music between sections, within SECONDS."""
    sung = sum(1 for l in lyrics.splitlines() if l.strip() and not l.strip().startswith("["))
    tags = sum(1 for l in lyrics.splitlines() if l.strip().startswith("["))
    return float(min(SECONDS[1], max(SECONDS[0], round(sung * 4.5 + tags * 6))))


def finish(raw, dst):
    """Trim silence at both ends, then -14 LUFS with true peak at most -1.5 dBTP (two-pass loudnorm), 192 kbps MP3.
    The trim is its own step to a WAV (areverse + loudnorm + the MP3 encoder in one graph hung ffmpeg)."""
    trim = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.3,areverse,"
            "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=1.0,areverse")
    wav = Path(dst).with_suffix(".trim.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw), "-af", trim, "-ar", "48000",
                    "-c:a", "pcm_s16le", str(wav)], check=True)
    first = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(wav), "-af",
                            "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    m = json.loads(first[first.rfind("{"):first.rfind("}") + 1])
    norm = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(wav), "-af", norm + ",aresample=48000",
                    "-c:a", "libmp3lame", "-b:a", "192k", str(dst)], check=True)
    wav.unlink(missing_ok=True)
    import independent_quality as quality
    lufs, peak = quality.loudness(dst)
    seconds = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                             "csv=p=0", str(dst)], text=True))
    if peak is not None and peak > -1.0:
        raise RuntimeError(f"गाने की आवाज़ फट रही है (true peak {peak} dBTP)")
    if seconds < 60:
        raise RuntimeError(f"गाना बहुत छोटा बना ({seconds:.0f} s)")
    return dict(lufs=lufs, true_peak=peak, seconds=round(seconds, 1))


VIEWS = ("wide view of the flower-decorated shrine at dusk with oil lamps in the foreground",
         "close view of a brass diya and marigolds, the shrine soft in the background",
         "devotees singing together with folded hands before the shrine", "hands playing harmonium and manjira",
         "temple bells and incense smoke in warm lamplight", "a priest offering the aarti flame, devotees behind",
         "a river ghat at dawn with floating diyas and a temple behind", "close view of flower garlands and a conch",
         "an old stone temple gateway with pilgrims walking in", "devotees' faces lit by lamps, eyes closed in prayer",
         "a temple courtyard at night with rows of oil lamps", "final darshan of the decorated idol in soft golden light")
SONG_VIEWS = ("an evocative wide establishing landscape at golden hour", "a quiet close moment that matches the song's feeling",
              "a person walking thoughtfully through a beautiful Indian street", "soft rain on a window with city lights behind",
              "a warm family gathering sharing the moment", "close view of hands holding a cup of tea by a window",
              "a train passing green fields with mountains behind", "a person looking at the sea at sunset",
              "children running through a mustard field", "a lantern-lit lane at night",
              "friends laughing on a terrace at dusk", "the closing view at sunset with gentle light")


def video(work, out, deity, song, seconds, kind="bhajan", title=""):
    """1920×1080: 12 photo-real pictures, each with a real camera move (depth parallax) and a focus pull, joined by
    slow dissolves and a light film grade (owner: "realistic screen, kuch photo ke saath camera ka focus"); without
    the depth model, a plain slow zoom. Plus a 1280×720 thumbnail."""
    import media
    if kind == "song":            # an ordinary song: scenes from its title and mood, not a temple
        lines = [{"image": f"Cinematic scene for a Hindi song called '{title}': {view}."} for view in SONG_VIEWS]
        style = ("Photorealistic cinematic film still, shot on a full-frame camera with a 50mm lens, shallow depth of "
                 "field, natural light, Indian setting, clear foreground and background, no lettering, no text. ")
    else:
        lines = [{"image": f"Devotional {deity} worship in an Indian temple: {view}."} for view in VIEWS]
        style = ("Photorealistic devotional temple scene, shot on a full-frame camera with a 50mm lens, shallow depth "
                 "of field, warm natural lamplight, respectful iconography, clear foreground and background, no "
                 "lettering, no text. ")
    media.make_images(str(work), lines, style=style)
    pictures = [media.image_file(str(work), l["image"]) for l in lines]
    pictures = [p for p in pictures if Path(p).exists()] or pictures
    silent = Path(work) / "pictures.mp4"
    try:
        import depth_camera
        real = depth_camera.available()
    except Exception:  # noqa: BLE001 — numpy/opencv missing: the plain camera
        real = False
    if real:
        camera(pictures, silent, seconds)
    else:
        plain(work, pictures, silent, seconds)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(silent), "-i", str(song), "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags",
                    "+faststart", str(Path(out) / "long.mp4")], check=True)
    from PIL import Image, ImageOps
    with Image.open(pictures[-1]) as im:
        thumb = ImageOps.fit(im.convert("RGB"), (1280, 720))
    # 19 Dec side-by-side: top bhajan thumbnails carry 2–3 huge words ("बजरंगबली की कृपा"); ours had none
    try:
        import independent_quality
        independent_quality.thumb_text(thumb, title, "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf")
    except (OSError, ImportError, KeyError) as exc:
        print(f"थंबनेल पर शीर्षक नहीं लिखा ({type(exc).__name__})", flush=True)
    thumb.save(Path(out) / "thumbnail.jpg", quality=92)
    return real


SHORT_SECONDS = 55.0               # owner: every Short except Rashifal and Katha stays at most 55 s


def short_cut(out, seconds):
    """A vertical Short from the song (owner, 19 Dec: Bhajan Short): 55 s from about a third in, where the first
    chorus usually is, the 16:9 video over a blurred fill of itself, with a soft fade in and out."""
    if seconds < 30:
        return None
    length = min(SHORT_SECONDS, seconds)
    start = max(0.0, min(seconds * 0.3, seconds - length))
    dst = Path(out) / "short.mp4"
    graph = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];"
             "[b]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v];"
             f"[0:a]afade=t=in:d=1,afade=t=out:st={length - 2:.2f}:d=2[a]")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{start:.2f}", "-t", f"{length:.2f}",
                    "-i", str(Path(out) / "long.mp4"), "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(dst)], check=True)
    return dst


FPS = 24
DISSOLVE = 1.0                     # seconds of cross-fade between two pictures


def camera(pictures, dst, seconds, size=(1920, 1080), fps=FPS):
    """Each picture one camera shot (a different move each time) with a focus pull, near → far or far → near."""
    import depth_camera
    from PIL import Image
    n = len(pictures)
    total = int(math.ceil(seconds * fps)) + fps
    per = total / n                                      # frames a picture is on screen, dissolves included
    fade = int(DISSOLVE * fps)
    proc = subprocess.Popen(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(dst)],
                            stdin=subprocess.PIPE)
    shots = []
    for i, p in enumerate(pictures):
        img = Image.open(p).convert("RGB")
        pull = (0.85, 0.3) if i % 2 == 0 else (0.3, 0.85)
        shots.append(depth_camera.FocusShot(img, size, depth_camera.shot_for(i), depth_camera.depth(img), focus=pull))
    try:
        for f in range(total):
            i = min(int(f // per), n - 1)
            begin = i * per - fade if i else 0                  # a picture's shot starts with its fade-in
            u = (f - begin) / (per + fade)
            frame = shots[i].frame(u)
            if i + 1 < n and f >= (i + 1) * per - fade:          # the next picture fades in over this one
                from PIL import Image as I
                t = (f - ((i + 1) * per - fade)) / fade
                frame = I.blend(frame, shots[i + 1].frame(t * fade / (per + fade)), min(1.0, max(0.0, t)))
            proc.stdin.write(depth_camera.grade(frame, strength=0.8, seed=f).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        raise RuntimeError("camera video failed")


def plain(work, pictures, dst, seconds):
    fps = 25
    frames = math.ceil(seconds * fps / len(pictures)) + fps
    for i, picture in enumerate(pictures):
        vf = (f"scale=2112:1188:force_original_aspect_ratio=increase,crop=2112:1188,"
              f"zoompan=z='1+0.08*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1920x1080:fps={fps},"
              f"fade=t=in:st=0:d=0.6,format=yuv420p")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", picture, "-vf", vf, "-frames:v", str(frames),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(Path(work) / f"scene{i}.mp4")], check=True)
    (Path(work) / "scenes.txt").write_text("".join(f"file 'scene{i}.mp4'\n" for i in range(len(pictures))))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                    str(Path(work) / "scenes.txt"), "-c", "copy", str(dst)], check=True)


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("deity", nargs="?", default="")
    a.add_argument("--kind", choices=sorted(KINDS), default="bhajan")
    a.add_argument("--style", default="")
    a.add_argument("--lyrics-file", default="")
    a.add_argument("--title", default="")
    a.add_argument("--out", default="music-out")
    a.add_argument("--daily", action="store_true", help="the day's bhajan: deity by weekday, mood from YouTube search")
    args = a.parse_args(argv)
    deity, title = args.deity.strip(), args.title.strip()[:80]
    theme = ""
    if args.daily:
        deity, theme = daily_pick()
        args.kind, title = "bhajan", ""
        print(f"आज का भजन: {deity}; YouTube खोज से भाव: {theme or '—'}", flush=True)
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"deity={deity}\n")
    own = Path(args.lyrics_file).read_text(encoding="utf-8").strip() if args.lyrics_file else ""
    if args.kind != "song" and not 1 <= len(deity) <= 60:
        raise SystemExit("भजन/आरती के लिए देवता का नाम 1–60 अक्षर में लिखिए।")
    key = os.environ.get("GEMINI_API_KEY")
    if not own and not (key or os.environ.get("SARVAM_API_KEY") or os.environ.get("CF_API_TOKEN")):
        raise SystemExit("बोल लिखने की कोई key नहीं मिली (Gemini, Sarvam या Cloudflare)।")
    out, work = Path(args.out), Path(args.out).parent / "music-work"
    out.mkdir(parents=True, exist_ok=True); work.mkdir(parents=True, exist_ok=True)
    if own:
        title, lyrics, how = polish_lyrics(own, args.kind, key, title=title)
        (out / "mere-bol.txt").write_text(own + "\n", encoding="utf-8")
        credit = ("बोल: चैनल मालिक के अपने, AI (Gemini) से तुक-लय सुधारी गई।" if how == "gemini"
                  else "बोल: चैनल मालिक के अपने।")
    else:
        written, lyrics = write_lyrics(deity, args.kind, key, theme=theme or title)
        title = title or written
        how, credit = "gemini-new", "बोल मौलिक हैं (AI से लिखे)।"
    (out / "bol.txt").write_text(f"{title}\n\n{lyrics}\n", encoding="utf-8")
    print(f"बोल तैयार ({how}): {title}", flush=True)
    caption = (args.style.strip()[:200] + ", " if args.style.strip() else "") + STYLES[args.kind]
    seconds = duration_for(lyrics)
    import gpu_clip
    slug = f"sanatan-music-{os.environ.get('GITHUB_RUN_ID', str(int(time.time())))}"
    rep = gpu_clip.run([("song", b"", caption)], slug, work / "kaggle", time.monotonic() + WAIT_MINUTES * 60,
                       source=kernel_source(caption, lyrics, seconds), what="songs")
    (out / "report.json").write_text(json.dumps({k: v for k, v in rep.items() if k != "trace"}, ensure_ascii=False, indent=1))
    raw = next(iter(sorted((work / "kaggle").glob("song.*"))), None) if (work / "kaggle").exists() else None
    if not raw:
        raise SystemExit(f"Kaggle से गाना नहीं आया ({rep.get('state')}): {str(rep.get('error', ''))[:300]}")
    sound = finish(raw, out / "song.mp3")
    print(f"गाना: {sound}", flush=True)
    video(work, out, deity, out / "song.mp3", sound["seconds"], kind=args.kind, title=title)
    short_cut(out, sound["seconds"])
    about = f"{title} | नया {KINDS[args.kind]}" + (f" | {deity}" if deity else "")
    (out / "youtube.txt").write_text(
        f"{about}\n\n{lyrics}\n\n"
        f"संगीत और गायन AI (ACE-Step 1.5, MIT licence) से बनाए गए हैं; {credit} तस्वीरें AI से बनाई गई हैं।\n",
        encoding="utf-8")
    (out / "music.json").write_text(json.dumps(dict(deity=deity, kind=args.kind, title=title, caption=caption, lyrics_by=how,
                                                    target_seconds=seconds, **sound), ensure_ascii=False, indent=1))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"title={' '.join(title.split())}\n")


if __name__ == "__main__":
    main()
