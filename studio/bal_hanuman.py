"""Daily Bal Hanuman bhakti Short for भजन और भाग्य (owner, 20 Dec: "Haan teeno banao").

The 20 Dec niche scan: 3D Bal Hanuman Shorts of 11–26 s with music only and a new shot every 2–4 s got 3.5–8.6 lakh
views a day, even on channels with under 2,500 subscribers. One short wordless scene a day, in turn: 7 shots of
about 2.8 s each (Cloudflare pictures, moved by the free Hugging Face GPU), our own synthesized music (a temple bell, ॐ and a bansuri bed from
music_bed: no recording, no film song), "जय श्री राम" on top and a one-line blessing at the end. No voice.

    python studio/bal_hanuman.py topic YYYY-MM-DD      → the day's topic line
    python studio/bal_hanuman.py make  YYYY-MM-DD OUT  → OUT/short.mp4, thumbnail.jpg, youtube.txt, script.json
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PREFIX = "बाल हनुमान Short: "
W, H, FPS = 1080, 1920, 25
SHOT_SECONDS = 2.8          # the winners: a new shot every 2–4 s
END_SECONDS = 2.4           # the blessing card on the last picture
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
TOP_TEXT = "जय श्री राम"
COMMENT = "कमेंट में लिखें: जय श्री राम"
# 20 Dec, first real Short: with the long description first, flux drew a face close-up every time, with a different
# face each shot (a monkey, then a human child). Now the action comes first, then this short fixed tag, every
# picture is a wide shot unless the shot says close-up, and one seed per day keeps the look the same.
NAME = "Bal Hanuman"
# 21 Dec: with only the name in the action, flux drew a plain human child in the close-ups; the action now names
# the monkey face itself. Cloudflare's flux-1-schnell refuses a "seed" (HTTP 400), so none is sent.
ACTOR = "Bal Hanuman (a baby monkey with a monkey face and a curled tail)"
CHAR = ("Bal Hanuman is a baby monkey god: monkey face, round monkey ears, long curled monkey tail, golden-orange fur, "
        "red dhoti, small golden crown, the same character in every picture")
MOTHER = "mother Anjana (a gentle mother in a red and gold saree)"
WIDE = "wide shot, full body, the whole scene and its setting visible, the character small to medium in the frame: "
STYLE_EXTRA = ("square picture with the subject in the centre third, warm divine golden light, joyful mood, never a face "
               "close-up unless asked, ")
# 23 Dec (owner: "aisi hi videos bane"): one character portrait goes into every picture as a reference, so the face, fur
# and crown stay the same in all shots and on all days, and every shot is then a real moving clip.
REFERENCE = HERE / "assets" / "bal-hanuman-ref.png"
SAME = "The character is exactly the baby monkey from the reference image: same face, same fur, same crown, same red dhoti. "
LOOK = (" High-end 3D animated feature film still, cinematic light with depth, vertical composition, the main thing in the "
        "centre, nothing important in the top fifth. No text, no letters, no logos.")
# 23 Dec, first real run: he stood before the reference's plain backdrop, and "a small forest shrine" came back with a
# fox in front of it. So every picture names the day's place, and a shot without him says that nobody is in it.
PLACES = ("a high green Himalayan mountain at sunrise with clouds below", "a cosy forest hut in ancient India at night",
          "a lush sunny Indian forest with old banyan trees", "an ancient Indian forest with an old carved stone temple at dusk",
          "a rainy green Indian forest", "a flowery Himalayan valley with rocky hills", "a dewy Indian meadow at sunrise",
          "a sandy Indian riverbank with stone ghats in the morning", "a temple garden full of marigold flowers in ancient India",
          "a Himalayan peak above the clouds at sunrise")
BEHIND = " The background is {p}, rich and detailed, filling the whole frame, never the plain backdrop of the reference image."
ALIVE = ("Anjana", "monk", "sparrow", "calf", "birds", "cow")
# The model also copied the reference's pose (standing, hands folded) into every shot: the action and the camera differ now.
POSE = " Take only his looks from the reference, not his pose: he is in a new, lively pose doing exactly this action{hands}, seen {angle}."
ANGLES = ("in a three-quarter view from the left", "from a low angle, close to him", "from the side", "in a three-quarter view from the right",
          "in a close shot of head and shoulders", "in a wide shot from a little above", "in a medium shot from the front")
EMPTY = " An empty, peaceful place: no animal, no person, no creature anywhere in the picture."
# Cloudflare gives 10,000 free neurons a day. The 9b model takes about 1,500 a picture (6 pictures empty the day, as on
# 23 Dec); the 4b keeps the same face for about 200, so the day's seven leave most of the limit to the other videos.
MODEL = "black-forest-labs/flux-2-klein-4b"
MOTION = ". Gentle natural movement, slow cinematic camera move, the face, crown and clothes stay the same. 3D animated film, high quality."
CLIP_MINUTES = 25           # seven clips take about a minute each; one not back by then keeps its camera move
# (title hook, blessing at the end, 7 shots in order). Wordless moments from the tradition (Ramayana / folk
# devotion) or gentle everyday scenes of a child's devotion; never a new "fact" or a quotation.
SCENES = (
    ("बाल हनुमान ने सूरज को फल समझ लिया", "जय बजरंगबली",
     ("{c} waking up hungry on a mountain at dawn, rubbing his eyes",
      "{c} pointing at the huge red rising sun with wonder, as if it were a ripe mango",
      "{c} crouching to jump, tail up, excited smile",
      "{c} leaping high into the orange sky towards the sun",
      "{c} flying through glowing clouds towards the bright sun, arms stretched out",
      "close-up of {c} laughing in golden sunlight, eyes shining",
      "{c} resting happily in the lap of mother Anjana at sunrise, she smiles lovingly")),
    ("माँ अंजना की गोद में सोते बाल हनुमान", "जय माँ अंजनी के लाल",
     ("mother Anjana rocking a cradle in a forest hut at night, oil lamp glowing",
      "{c} asleep in a wooden cradle, tiny smile",
      "close-up of {c} yawning sleepily",
      "mother Anjana gently stroking {c}'s head",
      "fireflies around the hut window under a full moon",
      "{c} hugging his tiny golden mace in sleep",
      "mother Anjana and {c} asleep together, soft moonlight")),
    ("लड्डू बाँटते बाल हनुमान", "जय हनुमान",
     ("{c} holding a big plate of golden boondi laddoos in a forest",
      "three little monkey friends peeking from behind a tree at the laddoos",
      "{c} smiling and holding out a laddoo to a shy little monkey",
      "the little monkeys happily eating laddoos",
      "{c} laughing with laddoo crumbs on his cheeks",
      "{c} and the little monkeys sitting in a row, sharing the plate",
      "{c} folding his hands in thanks, the friends doing the same")),
    ("बाल हनुमान का दीया राम जी के लिए", "जय श्री राम",
     ("{c} carrying a small clay diya carefully at dusk",
      "{c} protecting the diya flame from the wind with his little hands",
      "a small forest shrine with flowers at dusk, soft golden light",
      "{c} placing the diya before the shrine",
      "close-up of {c} with folded hands and closed eyes, praying",
      "many diyas lighting up around the shrine by themselves, golden glow",
      "{c} smiling with joy in the warm light of the diyas")),
    ("बारिश में चिड़िया को बचाते बाल हनुमान", "जय बजरंगबली",
     ("dark rain clouds over a green forest, first raindrops",
      "a tiny wet sparrow shivering on a branch in the rain",
      "{c} noticing the sparrow, worried face",
      "{c} holding a big leaf over the sparrow like an umbrella",
      "{c} and the sparrow under the leaf, rain all around",
      "the rain stopping, a rainbow over the forest",
      "the sparrow sitting on {c}'s shoulder, both happy")),
    ("बाल हनुमान ने उठाया पूरा पहाड़", "जय पवनपुत्र हनुमान",
     ("{c} looking up at a small rocky hill covered with flowers",
      "{c} rolling up his sleeves with a determined little smile",
      "{c} lifting a big rock with one hand, little monkeys amazed",
      "{c} holding the whole small flowery hill above his head on one palm",
      "little monkey friends cheering and jumping",
      "close-up of {c}'s proud, cheerful face",
      "{c} putting the hill gently back down and bowing")),
    ("बाल हनुमान और गाय का बछड़ा", "जय हनुमान",
     ("a little white calf alone in a meadow at sunrise",
      "{c} walking up to the calf with a bundle of green grass",
      "{c} feeding grass to the calf, gentle smile",
      "the calf nuzzling {c}'s cheek",
      "{c} laughing as the calf licks his face",
      "{c} and the calf running together in the meadow",
      "{c} resting against the mother cow and the calf, peaceful")),
    ("बाल हनुमान की गदा का अभ्यास", "जय बजरंगबली",
     ("{c} holding his small golden mace on a riverbank at morning",
      "{c} swinging the mace in a circle, golden sparkles",
      "close-up of the shining golden mace",
      "{c} balancing the mace on one finger, proud smile",
      "little monkeys clapping on a rock",
      "{c} doing a playful jump with the mace raised",
      "{c} bowing with folded hands after practice")),
    ("राम नाम की माला बनाते बाल हनुमान", "जय सियाराम",
     ("{c} picking marigold flowers in a garden",
      "{c} with a basket full of orange and yellow marigolds",
      "{c} threading flowers into a garland, concentrating",
      "close-up of {c}'s small hands tying the garland",
      "{c} holding up the finished garland with joy",
      "{c} offering the garland before a flower-decked shrine",
      "{c} with folded hands, flower petals falling around him")),
    ("पहाड़ पर ध्यान करते बाल हनुमान", "जय श्री राम",
     ("a mountain peak above the clouds before sunrise",
      "{c} sitting cross-legged on a rock, eyes closed",
      "close-up of {c}'s calm face, a soft smile",
      "the sun rising behind {c}, golden rays",
      "birds flying around {c} in the morning sky",
      "{c} opening his eyes, glowing with joy",
      "{c} with folded hands facing the rising sun")),
)


def scene(day):
    """(title hook, blessing, shots) for a date, in turn, so no scene repeats for len(SCENES) days."""
    return SCENES[date.fromisoformat(day).toordinal() % len(SCENES)]


def topic(day):
    return PREFIX + scene(day)[0]


def prompt(shot):
    """One shot as a picture prompt: the framing and the action first, then the fixed character tag."""
    text = shot.format(c=ACTOR).replace("mother Anjana", MOTHER)
    framing = "" if text.startswith("close-up") else WIDE
    return framing + text + (". " + CHAR if "{c}" in shot else "")


def prompts(day):
    return [prompt(s) for s in scene(day)[2]]


def seed(day):
    """One Cloudflare seed for all the pictures of a day, so they share one look."""
    return date.fromisoformat(day).toordinal() * 7919 % 2_000_000_000


def timings(n_shots, shot=SHOT_SECONDS, end=END_SECONDS):
    """Seconds each picture is on screen; the last one also carries the blessing card."""
    return [shot] * (n_shots - 1) + [shot + end]


def youtube_text(day):
    hook, blessing, _ = scene(day)
    title = f"{hook} 🚩 | {TOP_TEXT}"
    return (f"शीर्षक: {title}\n\n"
            f"{hook} 🙏 {blessing}!\n\n"
            "यह छोटा भक्ति दृश्य AI से बनी 3D तस्वीरों से बना है; संगीत हमारा अपना है (कोई फ़िल्मी गीत या रिकॉर्डिंग नहीं)।\n\n"
            "#हनुमान #बालहनुमान #जयश्रीराम #bhakti #shorts\n\n"
            "टैग: बाल हनुमान, हनुमान जी, जय श्री राम, बजरंगबली, bhakti status, hanuman status, bal hanuman\n\n"
            f"Short का शीर्षक: {title}\n"
            f"पिन करने वाला कमेंट: 🚩 {blessing}! कमेंट में लिखें: जय श्री राम 🙏\n")


def _font(size):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)


def _text(draw, xy, text, size, fill=(255, 214, 90, 255)):
    f = _font(size)
    w = draw.textlength(text, font=f)
    draw.text((xy[0] - w / 2, xy[1]), text, font=f, fill=fill, stroke_width=max(3, size // 14), stroke_fill=(60, 20, 0, 255))


def overlay(path, blessing, end=False):
    """The text layer: "जय श्री राम" on a saffron band at the top; the blessing on the end card."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((W / 2 - 300, 120, W / 2 + 300, 250), 40, fill=(200, 70, 0, 200))
    _text(d, (W / 2, 132), TOP_TEXT, 78, (255, 240, 200, 255))
    if end:
        d.rounded_rectangle((60, H - 600, W - 60, H - 300), 40, fill=(0, 0, 0, 150))
        _text(d, (W / 2, H - 580), blessing, 96)
        _text(d, (W / 2, H - 440), COMMENT, 64, (255, 255, 255, 255))   # owner (20 Dec): a comment call
    im.save(path)
    return path


def _run(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def shot_clip(image, seconds, index, text_png, dst):
    """One picture as a vertical shot: cover the frame, a slow push-in (independent.beat_zoompan), the text layer."""
    import independent
    frames = round(seconds * FPS)
    zp = independent.beat_zoompan(frames, FPS, index, W, H)
    graph = (f"[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},{zp},"
             f"format=rgba[v];[v][1:v]overlay=0:0,format=yuv420p[out]")
    _run("-i", image, "-i", text_png, "-filter_complex", graph, "-map", "[out]", "-frames:v", frames, "-r", FPS,
         "-c:v", "libx264", "-preset", "fast", "-crf", "19", dst)


def moving_shot(clip, seconds, text_png, dst):
    """One real-motion clip as a vertical shot: 16 fps made smooth, at most a third slower, the last frame held if the
    shot is longer (the blessing card), then the text layer."""
    have = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                          str(clip)]))
    slow = min(1.35, max(1.0, seconds / have))
    graph = (f"[0:v]setpts=PTS*{slow:.4f},minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
             f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:.5,"
             f"tpad=stop_mode=clone:stop_duration={seconds:.2f},format=rgba[v];[v][1:v]overlay=0:0,format=yuv420p[out]")
    _run("-i", clip, "-i", text_png, "-filter_complex", graph, "-map", "[out]", "-frames:v", round(seconds * FPS), "-r", FPS,
         "-c:v", "libx264", "-preset", "fast", "-crf", "19", dst)


def picture_prompt(shot, place=PLACES[0], angle=ANGLES[0]):
    """(prompt, needs the reference picture) for FLUX.2."""
    text = shot.format(c="the baby monkey Bal Hanuman").replace("mother Anjana", MOTHER)
    return ((SAME if "{c}" in shot else "") + text[0].upper() + text[1:] + "."
            + (POSE.format(angle="close up" if shot.startswith("close-up") else angle,
                           hands="" if "hands" in shot or "bow" in shot else ", his hands not folded") if "{c}" in shot else "")
            + BEHIND.format(p=place).replace(", never the plain backdrop of the reference image" if "{c}" not in shot else "\0", "")
            + ("" if "{c}" in shot or any(w in shot for w in ALIVE) else EMPTY) + LOOK), "{c}" in shot


def same_face_pictures(work, day, draw=None):
    """The day's seven pictures (FLUX.2 on Cloudflare's free limit) with the same character; [] when they cannot all be
    made, so the caller uses the older pictures."""
    import io
    from PIL import Image
    import makeover_stages
    draw = draw or makeover_stages._cf
    made = []
    for i, shot in enumerate(scene(day)[2]):
        text, needs = picture_prompt(shot, PLACES[date.fromisoformat(day).toordinal() % len(SCENES)], ANGLES[i])
        form = {"prompt": text, "width": "768", "height": "1344", "seed": str((seed(day) + i + 7919 * int(os.environ.get("TRY") or 0)) % 2_000_000_000)}
        if needs:
            form["input_image_0"] = REFERENCE.read_bytes()
        dst = Path(work) / f"face-{i}.jpg"
        if dst.exists():             # kept from an earlier try: only the shots named in REDO are made again
            made.append(str(dst))
            continue
        for _ in range(3):
            try:
                Image.open(io.BytesIO(draw(MODEL, form=form))).convert("RGB").save(dst, quality=94)
                made.append(str(dst))
                break
            except Exception as exc:  # noqa: BLE001
                print(f"picture {i + 1}: {str(exc)[:140]}", flush=True)
                second = [os.environ.get(k) for k in ("CF_ACCOUNT_ID_2", "CF_API_TOKEN_2")]
                if "429" in str(exc) and all(second) and second[0] != os.environ.get("CF_ACCOUNT_ID"):
                    print("the common picture account takes over", flush=True)      # allowed for this channel (16 Dec)
                    os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"] = second
        else:
            return []
    return made


def forget(work, redo):
    """REDO="3,5": shots 3 and 5 are made again; every other picture and clip of an earlier try is used again, so a
    repair costs one or two shots of the free limits, not seven."""
    for n in re.findall(r"\d+", redo or ""):
        for f in (Path(work) / f"face-{int(n) - 1}.jpg", Path(work) / "gpu" / f"hanuman-{int(n) - 1}.mp4"):
            f.unlink(missing_ok=True)


def moving(images, day, work, run=None):
    """{shot number: clip path} from the free GPUs; {} when they give nothing. The opening and the closing shot come
    first, so the free limit goes where it matters."""
    import io
    from PIL import Image, ImageOps
    try:
        import gpu_pool
        shots = scene(day)[2]
        order = list(dict.fromkeys([0, len(images) - 1, *range(len(images))]))
        jobs = []
        folder = Path(work) / "gpu"
        for i in order:
            if (folder / f"hanuman-{i}.mp4").exists():
                continue
            buf = io.BytesIO()
            ImageOps.fit(Image.open(images[i]).convert("RGB"), (480, 832), Image.LANCZOS).save(buf, "JPEG", quality=93)
            jobs.append((f"hanuman-{i}", buf.getvalue(), shots[i].format(c="the baby monkey").replace("mother Anjana", MOTHER) + MOTION))
        deadline = time.monotonic() + CLIP_MINUTES * 60
        if jobs:
            (run or (lambda j, o, d: gpu_pool.run(j, o, d, found=gpu_pool.providers(size=(480, 832), only=("huggingface",)))))(jobs, folder, deadline)
        return {i: folder / f"hanuman-{i}.mp4" for i in order if (folder / f"hanuman-{i}.mp4").exists()}
    except Exception as exc:  # noqa: BLE001 — the Short never fails because of the GPU
        print(f"clips: {type(exc).__name__}", flush=True)
        return {}


def music(path, seconds, seed):
    """Our own sound: a temple bell and ॐ at the start, the bansuri-veena bed (music_bed), a bell at the end."""
    import numpy as np
    import soundfile
    import music_bed
    tmp = Path(path).with_suffix(".bed.wav")
    music_bed.make(tmp, seconds, seed=seed)
    bed, rate = soundfile.read(str(tmp))
    tmp.unlink()
    n = len(bed)
    mix = bed * 1.0
    for at, sig, gain in ((0.0, music_bed.bell(3.0), .45), (0.15, music_bed.om(1.9), .55),
                          (max(0.0, seconds - END_SECONDS - .2), music_bed.bell(2.2, 900.0), .35)):
        i = int(at * rate)
        if i < n:
            mix[i:i + len(sig)] += gain * sig[:n - i]
    mix = mix / (np.abs(mix).max() or 1) * .8
    soundfile.write(str(path), mix.astype(np.float32), rate)
    return path


def thumbnail(image, hook, dst):
    from PIL import Image, ImageOps
    import independent_quality
    canvas = ImageOps.fit(Image.open(image).convert("RGB"), (1280, 720), Image.LANCZOS, centering=(.5, .4))
    independent_quality.thumb_text(canvas, hook, FONT)
    canvas.save(dst, quality=92)
    return dst


def make(day, out, work=None, pictures=None, run=None):
    """Make the day's Short. pictures(work_dir, lines) makes the images (default: the same-face pictures, else
    media.make_images); run: the clip maker (gpu_pool.run), only called for the default pictures or when given."""
    import media
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(work or out.parent / f"{out.name}-work")   # outside OUT: only the finished files are checked and kept
    work.mkdir(parents=True, exist_ok=True)
    hook, blessing, _ = scene(day)
    lines = [{"image": p} for p in prompts(day)]
    forget(work, os.environ.get("REDO"))
    images = [] if pictures else same_face_pictures(work, day)
    clips_in = work if images else work / "old"        # clips of the older pictures never mix with the same-face ones
    if not images:
        (pictures or (lambda d, ls: media.make_images(str(d), ls, style=media.STYLE + STYLE_EXTRA)))(work, lines)
        images = [media.image_file(str(work), line["image"]) for line in lines]
    clip = moving(images, day, clips_in, run) if run or not pictures else {}
    print(f"moving shots: {len(clip)} of {len(images)}", flush=True)
    secs = timings(len(images))
    top, end = overlay(work / "top.png", blessing), overlay(work / "end.png", blessing, end=True)
    clips = []
    for i, (image, s) in enumerate(zip(images, secs)):
        dst = work / f"shot-{i:02d}.mp4"
        text = end if i == len(images) - 1 else top
        if i in clip:
            moving_shot(clip[i], s, text, dst)
        else:
            shot_clip(image, s, i, text, dst)
        clips.append(dst)
    (work / "list.txt").write_text("".join(f"file '{c.resolve()}'\n" for c in clips), encoding="utf-8")
    total = sum(secs)
    sound = music(work / "music.wav", total, seed=date.fromisoformat(day).toordinal() % 97)
    _run("-f", "concat", "-safe", "0", "-i", work / "list.txt", "-i", sound,
         "-filter_complex", "[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]", "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{total:.2f}", "-movflags", "+faststart",
         out / "short.mp4")
    thumbnail(images[0], hook, out / "thumbnail.jpg")
    (out / "youtube.txt").write_text(youtube_text(day), encoding="utf-8")
    (out / "script.json").write_text(json.dumps(dict(day=day, topic=topic(day), seconds=round(total, 1),
                                                     moving=sorted(clip), shots=prompts(day), voice="none (music only)",
                                                     music="original, synthesized (music_bed)"),
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    return out / "short.mp4"


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "topic":
        print(topic(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] == "make":
        print(make(sys.argv[2], sys.argv[3]))
    else:
        raise SystemExit(__doc__)
