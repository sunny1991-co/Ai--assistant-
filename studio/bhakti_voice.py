"""Bhakti channel narration (Katha + Rashifal), chosen by the owner after listening to samples:
Microsoft's Hindi neural voices — Madhur (man) and, in Katha, Swara (woman) taking turns scene by scene —
at a calm but not slow pace. If Microsoft's service fails, the whole video is voiced by Google Gemini TTS
(Charon / Sulafat); if that fails too, by the local Kokoro voice. One provider per video, never a mix."""
import asyncio
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.request
import wave

import limits
import media

BACKOFF = (5, 10, 20)
LAST_PROVIDER = None            # read by independent.py for quality.json
RATE = "-6%"                    # owner: Madhur "katha-dheema" (-14%) was right, but "thoda fast bole"
EDGE = {"man": ("hi-IN-MadhurNeural", "-3Hz"), "woman": ("hi-IN-SwaraNeural", "-2Hz"),
        # owner: "har kirdar ki voice alag, jaisi suit kare" — character voices for kahani, katha and samvad
        "narrator": ("hi-IN-MadhurNeural", "-3Hz"),
        "deep": ("hi-IN-MadhurNeural", "-14Hz"),        # Mahadev, Krishna: grave and calm
        "child": ("hi-IN-SwaraNeural", "+12Hz"),        # Prahlada, a small boy or girl
        "elder": ("hi-IN-MadhurNeural", "-8Hz"),        # an old devotee, a sadhu
        "old-woman": ("hi-IN-SwaraNeural", "-8Hz"),     # an old mother
        "asura": ("hi-IN-MadhurNeural", "-20Hz"),       # an asura king: heavy and harsh
        "divine": ("hi-IN-MadhurNeural", "-18Hz")}      # a deity's voice, with a temple hall
CHARACTER = {"narrator": 0, "deep": 0, "child": 6, "elder": -8, "old-woman": -8, "asura": -6, "divine": -10}   # rate %
VOICE_FX = {"divine": "aecho=0.8:0.6:70|130:0.30|0.18,bass=g=3,loudnorm=I=-16:TP=-1.5",
            "asura": "bass=g=5,acompressor=threshold=0.1:ratio=3,loudnorm=I=-16:TP=-1.5"}
# Master prompt 5.0, module 17: the mood of each line. Microsoft's Hindi voices have no emotion styles, so only
# the pace and pitch move a little: caution slower and lower, hope a touch brighter, God's name slow and soft.
TONE = {"उत्साह": ("-3%", "-1Hz"), "अपनापन": (None, None), "गंभीरता": ("-9%", "-5Hz"),
        "श्रद्धा": ("-10%", "-4Hz"), "प्रेम": ("-5%", "-1Hz"),
        # owner: "bolne ka style aur better" — story feelings (kahani, katha, samvad)
        "क्रोध": ("+2%", "+3Hz"), "डर": ("+4%", "+5Hz"), "करुणा": ("-14%", "-4Hz"),
        "आश्चर्य": ("-6%", "+4Hz"), "रहस्य": ("-16%", "-6Hz")}
GEMINI_MODEL = "gemini-3.8-flash-tts"
GEMINI = {"man": "Charon", "woman": "Sulafat"}
STYLE = ("Read the following Hindi text aloud in natural Indian Hindi, as a calm, warm, devotional kathavachak "
         "telling a sacred story to listeners: steady pace, gentle pauses at commas and full stops, heartfelt but not dramatic.\n\n")
# Owner: "ai voice kahi na lage, ek dum pandit ji jaise" — the style for the voice samples (festival videos)
PANDIT_STYLE = ("Read the following Hindi text aloud as an experienced, elderly North-Indian temple pandit giving a "
                "pravachan to devotees: deep, warm, resonant voice; unhurried pace with natural breaths and pauses; "
                "clear, reverent Sanskrit pronunciation of deity names and tithis; gently rising on questions; "
                "heartfelt and devotional, never theatrical, never like an announcer.\n\n")
# Owner picked from the samples: "C sada aur D mandir dono best" — the festival Short gets C (deep, dry, clear on
# phone speakers over the bed), the long pravachan gets D with the mandir acoustics. Profile -> (Gemini voice, mandir)
PANDIT = {"pandit-short": ("Algenib", False), "pandit-long": ("Sadaltager", True),
          # owner on the daily Rashifal: "Pandit ji wali" — the same C voice (dry), told to keep a brisk, friendly pace
          # because twelve signs must fit two 179 s Shorts
          "pandit-rashifal": ("Algenib", False)}
RASHIFAL_PANDIT_STYLE = ("Read the following Hindi text aloud as an experienced North-Indian pandit ji giving the daily "
                         "rashifal to his regular listeners: deep, warm, trustworthy voice; brisk, lively, friendly pace like "
                         "talking to family, with only short natural pauses; clear pronunciation of rashi, graha and nakshatra "
                         "names; gently rising on questions; never slow, never theatrical, never like an announcer.\n\n")
PANDIT_STYLES = {"pandit-rashifal": RASHIFAL_PANDIT_STYLE}
# Owner: "bolne ka style logon ko attract kare, log shuru se last tak sunen" — the same Pandit ji, but each line gets
# its own delivery (a line's "say_as"), so the Short moves: a curious start, good news with a smile, care where
# patience is needed, a blessing at the end. Only for the Pandit voice; the Microsoft backup keeps TONE.
SAY_AS = {
    "hook": "curious and lively, as if sharing a little secret; lean in on the question",
    "good": "happy, with a smile in the voice; the upay clear and a touch slower",
    "care": "caring, gentle and reassuring, never grave; the upay clear and a touch slower",
    "warm": "warm and conversational; the upay clear and a touch slower",
    "bless": "joyful and affectionate, a heartfelt blessing",
    "close": "warm and a little slower, a blessing, then a smiling invitation",
}

def line_style(style, line):
    """The profile's style with this line's delivery added (unchanged when the line has none)."""
    how = SAY_AS.get(line.get("say_as"))
    if not how:
        return style
    # the delivery goes inside the instruction, and the model is told to speak only the Hindi text
    return (style.rstrip().rstrip(".:") + f". Mood for this line: {how}. Speak only the Hindi text below, "
            "never these instructions.\n\n")

def too_long(text, seconds):
    """A line far longer than its words need (the model read instructions or drifted): about 5+ Hindi
    characters a second is the slowest real speech."""
    return seconds > max(6.0, len(text) / 5.0)
PANDIT_BACKUP = {"pandit-rashifal": "rashifal"}   # Microsoft pace when the pandit voice is out (default: pravachan)
# Owner: "Gemini ki awaaz" and "har kirdar ki apni awaaz" — Gemini's own voices per character (episodes). The
# storyteller is the owner's chosen Algenib; the rest follow Google's voice notes (Leda youthful, Gacrux mature, ...).
GEMINI_CAST = {"narrator": "Algenib", "man": "Orus", "woman": "Sulafat", "deep": "Charon", "child": "Leda",
               "elder": "Gacrux", "old-woman": "Vindemiatrix", "asura": "Alnilam", "divine": "Schedar"}
CAST_STYLE = {"narrator": STYLE,
              "child": "Say this Hindi line as a small Indian child in a story, innocent and natural, not cartoonish:\n\n",
              "elder": "Say this Hindi line as an old Indian villager in a story, slow, tired but warm:\n\n",
              "old-woman": "Say this Hindi line as an old Indian mother in a story, soft and loving:\n\n",
              "divine": "Say this Hindi line as a calm, compassionate divine voice, slow and serene:\n\n",
              "asura": "Say this Hindi line as a proud, harsh king in an old story, heavy and slow:\n\n"}
CAST_DEFAULT = "Say this Hindi line as a character in an Indian story, natural and heartfelt, never theatrical:\n\n"
TAIL = 0.5                      # seconds of silence after each scene (Gemini backup)
# Owner: "voice thik hai, bas thahrav ki kami hai" — rests at sentence ends and commas, words keep their pace.
# Owner: "bas 1 sec ka thahrav ho, lage koi human pravachan de raha hai" — 1 s after every sentence.
PAUSE = {"katha": dict(sentence=1.0, comma=0.3, tail=1.0),
         "pravachan": dict(sentence=1.0, comma=0.3, tail=1.0),
         # owner: all twelve signs in one 2.5 min Short — short rests and a slightly quicker Madhur
         "rashifal": dict(sentence=0.45, comma=0.2, tail=1.0),
         # only when the day's twelve readings are too long for 179 s at the usual Rashifal pace
         "rashifal-fast": dict(sentence=0.45, comma=0.2, tail=1.0),
         "rashifal-faster": dict(sentence=0.45, comma=0.2, tail=1.0)}
PACE_RATE = {"rashifal": 17, "rashifal-fast": 25, "rashifal-faster": 33}     # percent faster than RATE for this profile (every tone moves with it)

def speakers(lines, profile):
    """Katha: man and woman take turns scene by scene. Everything else: the man's voice.
    A line may name its own voice ("who": any EDGE key), as in a samvad or a story's dialogue."""
    if any(x.get("who") in EDGE for x in lines):
        return [x.get("who") if x.get("who") in EDGE else "man" for x in lines]
    return ["woman" if profile == "katha" and i % 2 else "man" for i in range(len(lines))]

def spoken(text):
    t = text.replace("ॐ", "ओम").replace("…", ",").replace("—", ",")
    return re.sub(r"\s*,(\s*,)*", ",", t).strip()

def _wav(src, dst, raw=None, trim=0.0):
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *(raw or []), "-i", str(src), "-af",
            (f"atrim=start={trim},asetpts=N/SR/TB,afade=t=in:d=0.04," if trim else "") + f"apad=pad_dur={TAIL}",
            "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)]
    subprocess.run(args, check=True)

def _seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()

def _clean(word):
    return re.sub(r"[^\w\u0900-\u097F]", "", word).replace("।", "").replace("॥", "")

def pause_marks(text):
    """[(word, kind)] for the spoken words; kind is 'sentence', 'comma' or None."""
    out = []
    for raw in text.split():
        word = _clean(raw)
        kind = ("sentence" if re.search(r"[।॥?!.]$", raw) else "beat" if raw.endswith("…") else
                "comma" if re.search(r"[,;:]$", raw) else None)
        if word:
            out.append((word, kind))
        elif kind and out:                       # a lone "।" after the last word
            out[-1] = (out[-1][0], kind)
    return out

def pause_points(text, words, pause):
    """[(seconds, silence)] between words; words are Microsoft's (text, start, end) in seconds.
    Text words are lined up with Microsoft's in order; anything that does not line up gets no pause."""
    marks, points, j = pause_marks(text), [], 0
    for i, (word, kind) in enumerate(marks):
        k = next((k for k in range(j, min(j + 3, len(words))) if _clean(words[k][0]) == word), None)
        if k is None:
            continue
        j = k + 1
        if kind and i < len(marks) - 1 and k + 1 < len(words):
            points.append(((words[k][2] + words[k + 1][1]) / 2, pause.get(kind, pause["comma"] * 2.2)))
    return points

def _cut(src, dst, points, tail):
    cuts = [0.0] + [at for at, _ in points]
    gaps = [gap for _, gap in points]
    n = len(cuts)
    graph = f"[0:a]aresample=24000,aformat=sample_fmts=s16:channel_layouts=mono,asplit={n}" + "".join(f"[s{i}]" for i in range(n)) + ";"
    parts = []
    for i, start in enumerate(cuts):
        end = f":end={cuts[i + 1]:.3f}" if i + 1 < n else ""
        graph += f"[s{i}]atrim=start={start:.3f}{end},asetpts=N/SR/TB[v{i}];"
        parts.append(f"[v{i}]")
        if i < len(gaps):
            graph += f"aevalsrc=0:d={gaps[i]}:s=24000:c=mono,aformat=sample_fmts=s16[g{i}];"
            parts.append(f"[g{i}]")
    graph += "".join(parts) + f"concat=n={len(parts)}:v=0:a=1,apad=pad_dur={tail}[out]"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-filter_complex", graph,
                    "-map", "[out]", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)], check=True)

async def _edge(text, voice, pitch, path, rate=None):
    """Saves the mp3 and returns Microsoft's word timings [(text, start, end)] in seconds."""
    import edge_tts
    words = []
    async def go():
        with open(path, "wb") as f:
            async for chunk in edge_tts.Communicate(text, voice, rate=rate or RATE, pitch=pitch, boundary="WordBoundary").stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append((chunk["text"], chunk["offset"] / 1e7, (chunk["offset"] + chunk["duration"]) / 1e7))
    await asyncio.wait_for(go(), timeout=90)
    return words

def _faster(rate, extra):
    return f"{int((rate or RATE).rstrip('%')) + extra:+d}%" if extra else rate

def edge_raw(text, who, mp3, tone=None, faster=0):
    """Microsoft audio (mp3) for one scene plus its word timings, saved next to it as JSON."""
    voice, pitch = EDGE[who]
    rate, tpitch = TONE.get(tone, (None, None))
    rate = _faster(rate, faster + CHARACTER.get(who, 0))
    if who not in CHARACTER:
        pitch = tpitch or pitch
    elif tpitch:                          # a character keeps its own voice; the feeling bends it a little
        pitch = f"{int(pitch.rstrip('Hz')) + int(tpitch.rstrip('Hz')) // 2:+d}Hz"
    tmp = Path(mp3).with_suffix(".part.mp3")
    for attempt, wait in enumerate((*BACKOFF, None), 1):
        try:
            words = asyncio.run(_edge(spoken(text), voice, pitch, tmp, rate))
            break
        except Exception as exc:          # network / service errors: retry, then give up for the whole video
            if wait is None:
                raise RuntimeError(f"Microsoft voice failed: {type(exc).__name__}") from exc
            print(f"Bhakti voice attempt {attempt} failed ({type(exc).__name__}); retry in {wait}s", flush=True)
            time.sleep(wait)
    Path(mp3).with_suffix(".json").write_text(json.dumps(words, ensure_ascii=False))
    tmp.replace(mp3)

def _duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())

def _edge_all(folder, lines, who, pace, budget=None, slots=None):
    """All scenes by Microsoft with rests. With a budget (a Short), the rests shrink evenly until the voice fits.
    With slots (seconds per line), only a line longer than its slot gets shorter rests."""
    folder.mkdir(parents=True, exist_ok=True)
    raw = []
    for line, w in zip(lines, who):
        tone = line.get("bhav") if TONE.get(line.get("bhav"), (None, None)) != (None, None) else None
        fast = PACE_RATE.get(pace, 0)
        mp3 = Path(media.voice_file(str(folder), line, f"edge-raw-{w}-{RATE}" + (f"-{tone}" if tone else "") + (f"-f{fast}" if fast else ""))).with_suffix(".mp3")
        if not mp3.exists():
            edge_raw(line["text"], w, mp3, tone, fast)
        # story voices keep "…" as a longer, dramatic rest; everything else reads it as a comma
        say = spoken(line["text"].replace("…", "⁂")).replace("⁂", "…") if w in CHARACTER else spoken(line["text"])
        raw.append((mp3, json.loads(mp3.with_suffix(".json").read_text()), say))
    pause = dict(PAUSE[pace])
    if budget:
        base = sum(_duration(m) for m, _, _ in raw)
        rests = sum(g for m, words, say in raw for _, g in pause_points(say, words, pause)) + len(raw) * pause["tail"]
        scale = max(0.0, min(1.0, (budget - base) / rests)) if rests else 1.0
        if scale < 1:
            print(f"Bhakti voice: {base:.1f}s of speech, rests scaled to {scale:.2f} to fit {budget:.0f}s", flush=True)
        pause = {k: round(v * scale, 3) for k, v in pause.items()}
        pause["tail"] = max(pause["tail"], 0.25)
    out = []
    for k, ((mp3, words, say), line, w) in enumerate(zip(raw, lines, who)):
        mine = dict(pause)
        if slots and slots[k]:
            mine["tail"] = 0.25            # the slot's own padding follows
            base, gaps = _duration(mp3), sum(g for _, g in pause_points(say, words, mine))
            if gaps and base + gaps + mine["tail"] > slots[k]:
                scale = max(0.0, min(1.0, (slots[k] - base - mine["tail"]) / gaps))
                mine = {key: (round(v * scale, 3) if key != "tail" else v) for key, v in mine.items()}
        path = Path(media.voice_file(str(folder), line, f"edge-v2-{w}-{RATE}-{json.dumps(mine, sort_keys=True)}"))
        if not path.exists():
            tmp = path.with_suffix(".part.wav")
            _cut(mp3, tmp, pause_points(say, words, mine), mine["tail"])
            tmp.replace(path)
        if line.get("lead"):                  # a breath before the line: a character starts, the story turns
            led = path.with_name(path.stem + f"-lead{line['lead']}.wav")
            if not led.exists():
                ms = int(line["lead"] * 1000)
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-af",
                                f"adelay={ms}:all=1", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(led)], check=True)
            path = led
        if w in VOICE_FX:                     # a deity's hall, an asura's weight
            fx = path.with_name(path.stem + f"-{w}.wav")
            if not fx.exists():
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-af", VOICE_FX[w],
                                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(fx)], check=True)
            path = fx
        out.append((str(path), _seconds(path)))
    return out

def gemini_audio(text, who, key, style=None, voice=None):
    """Returns (bytes, is_wav, rate). Some replies are WAV files, others raw 16-bit PCM."""
    body = {"contents": [{"parts": [{"text": (style or STYLE) + spoken(text)}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice or GEMINI.get(who, GEMINI[
                                     "woman" if EDGE.get(who, ("",))[0].startswith("hi-IN-Swara") else "man"])}}}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                                 json.dumps(body, ensure_ascii=False).encode(),
                                 {"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=180) as r:
        part = json.loads(r.read())["candidates"][0]["content"]["parts"][0]["inlineData"]
    data = base64.b64decode(part["data"])
    rate = re.search(r"rate=(\d+)", part.get("mimeType", ""))
    return data, data[:4] == b"RIFF", rate.group(1) if rate else "24000"

def pandit_ready(key=None, audio=None):
    """One tiny request: can the Gemini pandit voice (Algenib) speak right now? False only when Gemini refuses
    (429 daily limit / 403); no key or any other error is not a reason to wait."""
    key = key or os.environ.get("GEMINI_API_KEY")
    if not key:
        return True
    try:
        (audio or gemini_audio)("ॐ नमः शिवाय", "narrator", key, RASHIFAL_PANDIT_STYLE, "Algenib")
        limits.note("gemini", "ok", "Pandit voice available")
        return True
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            limits.note("gemini", "used-up", f"Gemini said {exc.code}")
        return exc.code not in (403, 429)
    except Exception:
        return True

RATE_LIMIT_WAIT = 65           # Gemini TTS counts requests per minute: after a 429, wait the minute out

def gemini_line(text, who, dst, key, style=None, voice=None):
    for attempt, wait in enumerate((*BACKOFF, None), 1):
        try:
            data, is_wav, rate = gemini_audio(text, who, key, style, voice)
            break
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError) as exc:
            code = getattr(exc, "code", None)
            why = f"{type(exc).__name__}{f' {code}' if code else ''}"
            if wait is None:
                if code in (403, 429):
                    limits.note("gemini", "used-up", f"Gemini said {code}")
                raise RuntimeError(f"Gemini voice failed: {why}") from exc
            if code == 429:
                wait = max(wait, RATE_LIMIT_WAIT)
            print(f"Gemini voice attempt {attempt} failed ({why}); retry in {wait}s", flush=True)
            time.sleep(wait)
    limits.note("gemini", "ok", "Pandit voice made")
    raw = Path(dst).with_suffix(".tmp.wav" if is_wav else ".tmp.pcm")
    raw.write_bytes(data)
    _wav(raw, dst, None if is_wav else ["-f", "s16le", "-ar", rate, "-ac", "1"], trim=0.09)   # 3.8 TTS clicks at the start
    raw.unlink(missing_ok=True)

MANDIR = ("highpass=f=70,equalizer=f=180:t=q:w=1.1:g=3,equalizer=f=3200:t=q:w=1.5:g=-2,"
          "aecho=0.8:0.55:60|110|170:0.22|0.15|0.09,loudnorm=I=-16:TP=-1.5:LRA=11")

def mandir(src, dst):
    """'Mandir acoustics' for a dry voice: a little low-mid warmth, softer sibilance and a short, light hall
    (three early reflections) so it sounds spoken in a room, not from a speech engine."""
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-af", MANDIR,
                    "-ar", "48000", "-ac", "1", str(dst)], check=True)
    return dst

def _all(folder, lines, who, provider, make, whole=False):
    """whole: make() gets the whole line (for its say_as), not only its text."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    out = []
    for line, w in zip(lines, who):
        path = Path(media.voice_file(str(folder), {"mood": "normal", **line}, f"{provider}-{w}-{RATE}-{line.get('say_as', '')}"))
        if not path.exists():
            tmp = path.with_suffix(".part.wav")
            make(line if whole else line["text"], w, tmp)
            tmp.replace(path)
        out.append((str(path), _seconds(path)))
    return out

def _gemini_cast(folder, lines, who, key):
    """Every line in Gemini, each character with its own voice and a short direction; the same breath before a
    line and the same hall/weight effects as the Microsoft path. One failed line fails the whole set (one voice
    family per video)."""
    out = []
    for (path, _), line, w in zip(_all(folder, lines, ["narrator" if x == "man" else x for x in who],
                                      f"gemini-cast-v1-{GEMINI_MODEL}",
                                      lambda t, x, d: gemini_line(t, x, d, key, style=CAST_STYLE.get(x, CAST_DEFAULT),
                                                                  voice=GEMINI_CAST.get(x, "Algenib"))),
                                  lines, who):
        path = Path(path)
        if line.get("lead"):
            led = path.with_name(path.stem + f"-lead{line['lead']}.wav")
            if not led.exists():
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-af",
                                f"adelay={int(line['lead'] * 1000)}:all=1", "-ar", "24000", "-ac", "1",
                                "-c:a", "pcm_s16le", str(led)], check=True)
            path = led
        if w in VOICE_FX:
            fx = path.with_name(path.stem + f"-{w}.wav")
            if not fx.exists():
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path), "-af", VOICE_FX[w],
                                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(fx)], check=True)
            path = fx
        out.append((str(path), _seconds(path)))
    return out

def _with_hall(path):
    """The line with the mandir acoustics (cached next to the dry line)."""
    hall = Path(path).with_name(Path(path).stem + "-mandir.wav")
    if not hall.exists():
        mandir(path, hall)
    return str(hall), _seconds(hall)

def _pandit_line(line, who, dst, key, style, voice):
    """One Pandit line with its own delivery; if it comes out far too long, once more with the plain style."""
    gemini_line(line["text"], who, dst, key, style=line_style(style, line), voice=voice)
    # 19 Dec: a Parv Short came out at 160 s because drifting lines without say_as were never checked
    sec = _seconds(dst)
    if too_long(line["text"], sec):
        print(f"Pandit line too long ({sec:.0f}s); made again with the plain style", flush=True)
        gemini_line(line["text"], who, dst, key, style=style, voice=voice)
        sec = _seconds(dst)
        if too_long(line["text"], sec):
            # still drifting: the whole video goes to Microsoft (one voice per video); the bad file is never cached
            raise RuntimeError(f"Pandit line still too long ({sec:.0f}s for {len(line['text'])} characters)")

def make_voices(directory, lines, profile="pravachan", budget=None, slots=None):
    """Same contract as independent_voice.make_voices: [(wav path, seconds)] in line order.
    budget: seconds the whole narration should fit in (Shorts); only the Microsoft rests shrink for it."""
    global LAST_PROVIDER
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    who = speakers(lines, profile)
    key = os.environ.get("GEMINI_API_KEY")
    if profile in PANDIT:
        voice, hall = PANDIT[profile]
        style = PANDIT_STYLES.get(profile, PANDIT_STYLE)
        name = "pandit" if style is PANDIT_STYLE else profile
        if key:
            try:
                out = _all(folder / "gemini-pandit", lines, who, f"gemini-{voice}-{name}-v3-{GEMINI_MODEL}",
                           lambda l, w, d: _pandit_line(l, w, d, key, style, voice), whole=True)
                if hall:
                    out = [_with_hall(a) for a, _ in out]
                LAST_PROVIDER = f"gemini-{voice.lower()}-pandit" + ("+mandir" if hall else "")
                return out
            except Exception as exc:
                print(f"Pandit voice (Gemini {voice}) unavailable ({exc}); the whole video uses Microsoft Madhur", flush=True)
        profile = PANDIT_BACKUP.get(profile, "pravachan")
    if profile == "katha-gemini":
        if key:
            try:
                out = _gemini_cast(folder / "gemini-cast", lines, who, key)
                LAST_PROVIDER = "gemini-algenib+characters" if set(who) - {"narrator", "man"} else "gemini-algenib"
                return out
            except Exception as exc:
                print(f"Gemini character voices unavailable ({exc}); the whole video uses Microsoft Madhur", flush=True)
        profile = "katha"
    try:
        out = _edge_all(folder / "edge", lines, who, profile if profile in PAUSE else "pravachan", budget, slots)
        LAST_PROVIDER = "microsoft-madhur" + ("+swara" if any(EDGE[w][0].endswith("SwaraNeural") for w in who) else "") \
            + ("+characters" if set(who) & set(CHARACTER) - {"narrator"} else "")
        return out
    except Exception as exc:
        print(f"Microsoft voice unavailable ({exc}); the whole video uses Gemini TTS", flush=True)
    if key:
        try:
            out = _all(folder / "gemini", lines, who, "gemini-v1-" + GEMINI_MODEL, lambda t, w, d: gemini_line(t, w, d, key))
            LAST_PROVIDER = "gemini-charon" + ("+sulafat" if "woman" in who else "")
            return out
        except Exception as exc:
            print(f"Gemini voice unavailable ({exc}); the whole video uses the local Kokoro voice", flush=True)
    import independent_voice
    LAST_PROVIDER = "kokoro-" + profile
    return independent_voice.make_voices(str(folder / "kokoro"), lines, profile=profile)
