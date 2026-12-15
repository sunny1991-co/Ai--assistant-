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

    python3 studio/music_studio.py DEITY [--kind bhajan|aarti] [--style "..."] --out DIR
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
KINDS = {"bhajan": "भजन", "aarti": "आरती"}
STYLES = {"bhajan": "Indian devotional bhajan, warm male lead vocal in Hindi, harmonium, tabla, flute, manjira, "
                    "gentle congregation chorus, peaceful and uplifting, temple ambience",
          "aarti": "Indian temple aarti, devotional Hindi vocals with a congregation, harmonium, dholak, manjira, "
                   "conch and temple bells, rising joyful refrain, traditional and reverent"}

KERNEL = r'''
import inspect, json, os, pathlib, shutil, subprocess, sys, time, traceback
out = pathlib.Path("/kaggle/working"); report = {"model": "ACE-Step 1.5 " + DIT, "clips": {}}
t0 = time.time()
def step(name):
    report.setdefault("steps", []).append([name, round(time.time() - t0)])
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
try:
    root = pathlib.Path("/tmp/ace")            # outside /kaggle/working: models never become notebook output
    # the official install (README "Clone & install"): uv, then uv sync
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
    subprocess.run(["git", "clone", "--depth", "1", REPO, str(root)], check=True)
    subprocess.run(["uv", "sync"], cwd=root, check=True)
    step("installed")
    subprocess.run(["uv", "run", "acestep-download"], cwd=root, check=True)       # README "Model Download"
    step("models")
    job = {"caption": CAPTION, "lyrics": LYRICS, "duration": DURATION, "language": LANGUAGE}
    (root / "job.json").write_text(json.dumps(job, ensure_ascii=False))
    (root / "sing.py").write_text(SING)
    r = subprocess.run(["uv", "run", "python", "sing.py"], cwd=root, capture_output=True, text=True)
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
    res = None
    for language in (job["language"], "unknown"):     # "unknown": the planner detects the language from the lyrics
        params = GenerationParams(caption=job["caption"], lyrics=job["lyrics"], duration=job["duration"],
                                  vocal_language=language, inference_steps=8, shift=3.0)
        config = GenerationConfig(batch_size=1, audio_format="mp3")
        try:
            res = generate_music(dit, llm, params, config, save_dir=str(pathlib.Path.cwd() / "songs"))
        except Exception as exc:
            result.setdefault("tries", []).append([language, repr(exc)[:300]])
            continue
        result["vocal_language"] = language
        if res is not None and res.success and res.audios:
            break
        result.setdefault("tries", []).append([language, str(res.error)[:300]])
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


def write_lyrics(deity, kind, key, ask=None):
    """New Hindi lyrics from Gemini, checked; one more try with the problems named."""
    import writer
    ask = ask or (lambda prompt: writer.gemini_plain(prompt, key)[0])
    word = KINDS[kind]
    prompt = f"""{deity} के लिए एक बिल्कुल नई, मौलिक हिंदी {word} लिखिए (देवनागरी)।
नियम:
- किसी प्रसिद्ध या प्रकाशित {word} की पंक्तियाँ न लें, न थोड़ा बदलकर (कॉपीराइट)। "ॐ जय जगदीश हरे" जैसी ज्ञात पंक्तियाँ नहीं।
- सरल, भक्तिभाव वाली, गाने लायक़ भाषा; हर पंक्ति 5–9 शब्द; तुकबंदी।
- संरचना ACE-Step के टैग में, हर टैग अपनी पंक्ति पर: [Intro], [Verse 1], [Chorus], [Verse 2], [Chorus], [Bridge], [Chorus], [Outro]।
- [Intro] और [Outro] में 1–2 पंक्तियाँ; हर [Verse] 4 पंक्तियाँ; [Chorus] (मुखड़ा) 4 पंक्तियाँ, हर बार वही।
- {deity} के बारे में केवल परंपरा में प्रचलित, सर्वमान्य बातें; कोई चमत्कार का दावा या वादा नहीं।
केवल JSON लौटाइए: {{"title": "छोटा शीर्षक", "lyrics": "पूरे बोल टैग सहित, पंक्तियाँ \\n से अलग"}}"""
    last = []
    for _ in range(2):
        raw = ask(prompt + ("\nपिछली बार की समस्याएँ: " + "; ".join(last) if last else ""))
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        lyrics = data.get("lyrics", "").replace("\\n", "\n").strip()
        last = check_lyrics(lyrics)
        if not last:
            return data.get("title", "").strip() or f"{deity} {word}", lyrics
    raise RuntimeError("बोल ठीक नहीं बने: " + "; ".join(last))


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


VIEWS = ("wide view of the flower-decorated shrine at dusk with oil lamps", "close view of a brass diya and marigolds",
         "devotees singing together with folded hands before the shrine", "hands playing harmonium and manjira",
         "temple bells and incense smoke in warm lamplight", "final darshan of the decorated idol in soft golden light")


def video(work, out, deity, song, seconds):
    """1920×1080: each picture slowly zooms in, the song under it; plus a 1280×720 thumbnail."""
    import media
    lines = [{"image": f"Devotional {deity} worship in an Indian temple: {view}."} for view in VIEWS]
    media.make_images(str(work), lines, style="Photorealistic devotional temple scene, warm natural light, respectful "
                                              "iconography, wide shot, no lettering, no text. ")
    pictures = [media.image_file(str(work), l["image"]) for l in lines]
    fps = 25
    frames = math.ceil(seconds * fps / len(pictures))
    for i, picture in enumerate(pictures):
        vf = (f"scale=2112:1188:force_original_aspect_ratio=increase,crop=2112:1188,"
              f"zoompan=z='1+0.08*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1920x1080:fps={fps},"
              f"fade=t=in:st=0:d=0.6,format=yuv420p")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", picture, "-vf", vf, "-frames:v", str(frames),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(Path(work) / f"scene{i}.mp4")], check=True)
    (Path(work) / "scenes.txt").write_text("".join(f"file 'scene{i}.mp4'\n" for i in range(len(pictures))))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(Path(work) / "scenes.txt"),
                    "-i", str(song), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(Path(out) / "long.mp4")], check=True)
    from PIL import Image, ImageOps
    with Image.open(pictures[-1]) as im:
        ImageOps.fit(im.convert("RGB"), (1280, 720)).save(Path(out) / "thumbnail.jpg", quality=92)


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("deity")
    a.add_argument("--kind", choices=sorted(KINDS), default="bhajan")
    a.add_argument("--style", default="")
    a.add_argument("--out", default="music-out")
    args = a.parse_args(argv)
    deity = args.deity.strip()
    if not 1 <= len(deity) <= 60:
        raise SystemExit("देवता का नाम 1–60 अक्षर में लिखिए।")
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Gemini key नहीं मिली (GitHub Secret GEMINI_API_KEY)।")
    out, work = Path(args.out), Path(args.out).parent / "music-work"
    out.mkdir(parents=True, exist_ok=True); work.mkdir(parents=True, exist_ok=True)
    title, lyrics = write_lyrics(deity, args.kind, key)
    (out / "bol.txt").write_text(f"{title}\n\n{lyrics}\n", encoding="utf-8")
    print(f"बोल तैयार: {title}", flush=True)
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
    video(work, out, deity, out / "song.mp3", sound["seconds"])
    (out / "youtube.txt").write_text(
        f"{title} | नया {KINDS[args.kind]} | {deity}\n\n{lyrics}\n\n"
        "संगीत और गायन AI (ACE-Step 1.5, MIT licence) से बनाए गए हैं; बोल मौलिक हैं। तस्वीरें AI से बनाई गई हैं।\n",
        encoding="utf-8")
    (out / "music.json").write_text(json.dumps(dict(deity=deity, kind=args.kind, title=title, caption=caption,
                                                    target_seconds=seconds, **sound), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
