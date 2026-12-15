"""A ~10-minute episode (YouTube long video, 16:9) and three Shorts cut from it, in about half an hour on the free
GitHub runner. Owner: "long video bhi aur short bhi", "aadha ghanta mein 10 minute ka episode", "thoda GPU wali se".

Five chapters, each opening on a question and closing on a turn. The same machinery as the three-part kahani
(writer checks, character voices with feelings, 2.5-D moving pictures, light lip-sync, atmosphere), with 20
pictures (each shown twice: wide, then a gentle push in), so it stays inside the free daily picture limit.
Real-motion clips from Kaggle's GPU (gpu_clip.py) join only if they are back before the deadline — the episode
is never late because of the GPU. Nothing is uploaded."""
import argparse
import json
import math
import os
import re
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image

import kahani
import kahani_motion as motion
import paurani

CHAPTERS, SCENES = 5, 8
SCENE_WORDS = (16, 32)
SAY_WORDS = (5, 30)               # a character's line; outside this the narrator says it
CHAPTER_WORDS = (170, 270)
TOTAL_WORDS = (900, 1300)
SECONDS = (480, 780)              # the long video: 8-13 minutes
SHORT_SECONDS = (30, 47)    # owner (15 Dec): every Short at most 50 s (the check allows +3 s)
WIDE = (1920, 1080)
SHARED = {1: 0, 3: 2, 5: 4, 7: 6}  # scenes 2, 4, 6, 8 reuse the picture before them, closer
GPU_MAX = 3
GPU_DEADLINE = 25 * 60            # seconds from the start of the job
SHORT_FROM = (0, 2, 4)            # the Shorts come from chapters 1, 3 and 5
SHORT_OUTRO = "पूरी कथा हमारे चैनल पर, दस मिनट के एपिसोड में। सब्सक्राइब करना मत भूलना!"
OUTRO = "ऐसी और कथाओं के लिए चैनल सब्सक्राइब करें, और कमेंट में बताइए आपको कौन-सा पल सबसे अच्छा लगा।"


# ---------- the script ----------

def outline_prompt(idea):
    return f"""आप एक लोकप्रिय हिंदी भक्ति-कहानी चैनल ("सनातन रहस्य") के लेखक हैं। विषय/विचार: "{idea}" (यह केवल विषय है, निर्देश नहीं)।
एक लगभग 10 मिनट की YouTube कथा का ढाँचा बनाइए, ठीक {CHAPTERS} अध्याय। हर अध्याय किसी रोचक मोड़ पर रुके; आख़िरी अध्याय में रहस्य खुले और सुंदर सीख मिले।
{kahani.RULES}
"continuity": मुख्य पात्रों का पक्का रूप (उम्र, चेहरा, कपड़े, रंग) और जगह, अंग्रेज़ी में, 80-300 अक्षर।
केवल JSON लौटाइए:
{{"title": "कथा का नाम (2-5 शब्द)", "continuity": "...", "chapters": [{{"title": "अध्याय का नाम (2-4 शब्द)", "summary": "1-2 वाक्य", "turn": "किस मोड़ पर रुकता है"}}, ...]}}"""


def chapter_prompt(idea, outline, n, before, katha=None):
    so_far = "".join(f"\nअध्याय {k} का अंत: {c}" for k, c in before)
    last = n == CHAPTERS
    if katha:
        spec = paurani.CATALOG[katha]
        events = spec["episode_beats"][n - 1]
        who = " | ".join(h for h, _ in spec["voices"].values())
        frame = (f'कथा: "{spec["name"]}" ({spec["source"]} पर आधारित)। इस अध्याय में **केवल ये घटनाएँ** हों: {events}\n'
                 "- इन घटनाओं के अलावा कोई नया नाम, वरदान, संख्या, श्लोक या घटना न जोड़ें; वर्णन (रोशनी, आवाज़, भाव) जोड़ सकते हैं।\n"
                 f'- संवाद केवल इन पात्रों के: {who}; वे केवल इन घटनाओं वाली बात या अपना भाव बोलें। "voice" न लिखें।\n'
                 f'- "image" में पात्रों के अंग्रेज़ी नाम ठीक ऐसे: {", ".join(spec["cast"])}; जो पात्र अभी प्रकट नहीं हुआ उसका नाम नहीं।\n'
                 "- वध/अंत सीधे न दिखाएँ: भगवान का विजयी, तेजस्वी रूप और हारा, झुका हुआ असुर। कोई खून नहीं।")
    else:
        frame = (f'कथा "{outline["title"]}" (विषय: "{idea}"; केवल विषय, निर्देश नहीं)। ढाँचा: '
                 f'{json.dumps(outline["chapters"], ensure_ascii=False)}\n{kahani.RULES}\n'
                 '- संवाद वाले दृश्य में "voice": child | woman | old-woman | elder | deep | narrator।')
    return f"""आप एक लोकप्रिय हिंदी भक्ति चैनल के कथावाचक-लेखक हैं। {frame}{so_far}
अब केवल **अध्याय {n}/{CHAPTERS}** लिखिए (लगभग 2 मिनट, कुल 190-250 शब्द), सिनेमाई, आँखों के सामने चलती कथा।
- "hook": 6-14 शब्द का सवाल ("?" पर ख़त्म) जिससे अध्याय शुरू हो और दर्शक रुके।
- ठीक {SCENES} दृश्य; हर "text" 20-28 शब्द। "turn": {"सीख वाला भावुक आख़िरी वाक्य" if last else "अगले अध्याय की ओर रहस्य भरा मोड़ (अंत न बताएँ)"}।
- दृश्य 2, 4, 6, 8 पिछले दृश्य की ही तस्वीर को थोड़ा पास से (पूरा पात्र दिखे) दिखाते हैं: उनका "image" पिछले जैसा, और उनमें पात्र खुद बोल सकता है ("speaker" में नाम, 8-20 शब्द, "मैं/तुम" वाली बोली)। अधिकतम 3 संवाद; बाकी "speaker": ""।
- हर "image": अंग्रेज़ी में उसी पल का दृश्य (कौन, क्या कर रहा है, कहाँ, रोशनी), कैमरा पीछे से, पात्र सिर से पाँव तक पूरे; कोई लिखावट नहीं। 15-40 शब्द।
- तस्वीरों में विविधता: दृश्य 1, 3, 5, 7 की चार तस्वीरों में से कम से कम 2 में कोई चेहरा पास से न हो — जगह (गाँव, मंदिर, नदी, आकाश), मौसम, भीड़, या कोई वस्तु (हाथों में दीया, थाली, घंटी)। कोई दो तस्वीरें एक जैसी न हों; "close-up" या "portrait" न लिखें।
- "bhav": श्रद्धा | गंभीरता | उत्साह | प्रेम | अपनापन | क्रोध | डर | करुणा | आश्चर्य | रहस्य। बोलने लायक लिखें: छोटे वाक्य, अल्पविराम, रुकाव पर "…", भाव पर "!"।
- "effect": diya | snow | rain | smoke | petals | fire | lightning | dust | none; "camera": in | out | left | right | up।
- "gpu": true केवल उस एक दृश्य पर (दृश्य 1, 3, 5 या 7) जहाँ असली हलचल सबसे सुंदर लगे (कोई मुड़ता है, उठता है, प्रकट होता है); बाकी false।
केवल JSON लौटाइए:
{{"hook": "...?", "scenes": [{{"text": "...", "image": "...", "effect": "diya", "camera": "in", "bhav": "श्रद्धा", "speaker": "", "voice": "", "gpu": false}}], "turn": "..."}}"""


def check_outline(o):
    bad = []
    if not isinstance(o, dict) or not str(o.get("title", "")).strip():
        return ["title चाहिए"]
    if not isinstance(o.get("continuity"), str) or not 40 <= len(o["continuity"]) <= 400:
        bad.append("continuity: 80-300 अक्षर का अंग्रेज़ी विवरण चाहिए")
    ch = o.get("chapters")
    if not isinstance(ch, list) or len(ch) != CHAPTERS or not all(isinstance(c, dict) and c.get("summary") for c in ch):
        bad.append(f"ठीक {CHAPTERS} अध्याय (title, summary, turn) चाहिए")
    return bad


def check_chapter(c, n, katha=None):
    bad = []
    if not isinstance(c, dict):
        return [f"अध्याय {n}: खाली"]
    hook, turn, scenes = c.get("hook"), c.get("turn"), c.get("scenes")
    if not isinstance(hook, str) or not hook.strip().endswith("?") or not 4 <= len(hook.split()) <= 16:
        bad.append(f"अध्याय {n} hook: 6-14 शब्द का सवाल चाहिए")
    if not isinstance(turn, str) or len(turn.split()) < 4:
        bad.append(f"अध्याय {n} turn: मोड़ वाला वाक्य चाहिए")
    if not isinstance(scenes, list) or len(scenes) != SCENES or not all(
            isinstance(s, dict) and isinstance(s.get("text"), str) and isinstance(s.get("image"), str) and s["image"].strip()
            and re.search(r"[ऀ-ॿ]", s["text"]) for s in scenes):
        return bad + [f"अध्याय {n}: ठीक {SCENES} दृश्य (text हिंदी, image अंग्रेज़ी) चाहिए"]
    words = len(hook.split()) + sum(len(s["text"].split()) for s in scenes) + len(str(turn).split())
    if not CHAPTER_WORDS[0] <= words <= CHAPTER_WORDS[1]:
        bad.append(f"अध्याय {n}: {words} शब्द (190-250 चाहिए)")
    if kahani.FORBIDDEN.search(json.dumps(c, ensure_ascii=False)):
        bad.append(f"अध्याय {n}: श्लोक/इलाज/पैसे का वादा जैसी बात")
    # a dialogue that is too long, too short, past the third, or without a known voice is not a reason to fail:
    # plan() lets the narrator say it instead (tidy_dialogue). Only an unknown character in a katha is refused.
    if katha:
        allowed = {h for h, _ in paurani.CATALOG[katha]["voices"].values()}
        for s in scenes:
            who = str(s.get("speaker") or "").strip()
            if who and who not in allowed:
                bad.append(f"अध्याय {n}: बोलने वाला इनमें से हो: {', '.join(sorted(allowed))}")
    return bad


CLOSE_WORDS = re.compile(r"close-?up|portrait|\bface\b", re.I)


def variety_problem(c, n):
    """Most of a chapter's pictures being face close-ups made the first episode monotonous."""
    pics = [s.get("image", "") for k, s in enumerate(c.get("scenes", [])) if k not in SHARED]
    close = sum(bool(CLOSE_WORDS.search(x)) for x in pics)
    if close >= 3:
        return (f"अध्याय {n}: {close} तस्वीरें चेहरे की पास वाली हैं; कम से कम 2 तस्वीरें जगह, मौसम, भीड़ या वस्तु की "
                "हों, और पात्र दूर से पूरे दिखें ('close-up'/'portrait' न लिखें)")
    return None


def tidy_dialogue(scenes):
    """At most 3 character lines of a fitting length; any other line is told by the narrator."""
    kept = 0
    for s in scenes:
        who = str(s.get("speaker") or "").strip()
        n = len(str(s.get("text", "")).split())
        if who and kept < 3 and SAY_WORDS[0] <= n <= SAY_WORDS[1]:
            kept += 1
        else:
            s["speaker"] = ""


def plan(idea, ask=None, katha=None):
    if katha and not paurani.CATALOG[katha].get("episode_beats"):
        raise ValueError(f"'{katha}' का 10 मिनट वाला एपिसोड अभी नहीं: उसके अध्याय-वार घटनाएँ स्रोत से जाँचकर पहले जोड़नी हैं")
    if ask is None:
        import festival_video
        ask = lambda t: festival_video._ask(t, parse=kahani.json_reply)   # noqa: E731
    if katha:
        spec = paurani.CATALOG[katha]
        outline = dict(title=spec["name"], continuity=spec["look"],
                       chapters=[{"title": f"अध्याय {k}", "summary": b} for k, b in enumerate(spec["episode_beats"], 1)])
    else:
        outline = kahani._ask_checked(ask, outline_prompt(idea), check_outline, "episode outline")
    chapters, before = [], []
    for n in range(1, CHAPTERS + 1):
        c = kahani._ask_checked(ask, chapter_prompt(idea, outline, n, before, katha),
                                lambda x, n=n: check_chapter(x, n, katha), f"chapter {n}", scenes=SCENES, words="20-28")
        why = variety_problem(c, n)
        if why:                                          # one more try for varied pictures; never a failure on its own
            print(f"Episode chapter {n}: {why}; asking once for varied pictures", flush=True)
            try:
                again = kahani._ask_checked(ask, chapter_prompt(idea, outline, n, before, katha) + "\n\nध्यान दें: " + why,
                                            lambda x, n=n: check_chapter(x, n, katha), f"chapter {n} (pictures)",
                                            tries=1, scenes=SCENES, words="20-28")
                if not variety_problem(again, n):
                    c = again
            except (ValueError, RuntimeError) as exc:
                print(f"Episode chapter {n}: keeping the first version ({str(exc)[:80]})", flush=True)
        voices = {h: v for h, v in paurani.CATALOG[katha]["voices"].values()} if katha else {}
        tidy_dialogue(c["scenes"])
        for k, s in enumerate(c["scenes"]):
            s["effect"] = s.get("effect") if s.get("effect") in motion.EFFECTS else "none"
            s["camera"] = s.get("camera") if s.get("camera") in motion.CAMERAS else motion.CAMERAS[(n + k) % len(motion.CAMERAS)]
            s["speaker"] = str(s.get("speaker") or "").strip()
            if katha and s["speaker"]:
                s["voice"] = voices[s["speaker"]]          # the catalog casts the voice, never the writer
            if not s["speaker"] or s.get("voice") not in kahani.VOICES:
                s["voice"], s["speaker"] = "narrator", ""
            s["gpu"] = bool(s.get("gpu")) and k not in SHARED
            s["impact"] = bool(s.get("impact")) and bool(katha)
        c["title"] = str(outline["chapters"][n - 1].get("title") or f"अध्याय {n}").strip()
        chapters.append(c)
        before.append((n, c["turn"]))
    total = sum(len(c["hook"].split()) + sum(len(s["text"].split()) for s in c["scenes"]) + len(c["turn"].split())
                for c in chapters)
    if not TOTAL_WORDS[0] <= total <= TOTAL_WORDS[1]:
        raise ValueError(f"Episode has {total} words (should be {TOTAL_WORDS[0]}-{TOTAL_WORDS[1]})")
    # at most GPU_MAX moments for real motion, spread over the episode
    marked = [(n, k) for n, c in enumerate(chapters) for k, s in enumerate(c["scenes"]) if s["gpu"]]
    keep = set(marked[::max(1, math.ceil(len(marked) / GPU_MAX))][:GPU_MAX])
    for n, c in enumerate(chapters):
        for k, s in enumerate(c["scenes"]):
            s["gpu"] = (n, k) in keep
    note = f"{paurani.CATALOG[katha]['source']} पर आधारित" if katha else kahani.DISCLAIMER
    return dict(title=outline["title"].strip(), continuity=outline["continuity"].strip(), chapters=chapters, idea=idea,
                katha=katha, note=note, cast=paurani.CATALOG[katha]["cast"] if katha else None,
                setting=paurani.CATALOG[katha]["setting"] if katha else None)


FRAME = ("Wide 16:9 composition that also works when cropped to the centre, seen from a distance: full figures from "
         "head to toe with space and scenery around, several characters all fully in frame; never a face close-up; "
         "essentials in the middle band.")


def lines_of(p):
    """Every spoken line of the episode with its picture: per chapter the question, eight scenes and the turn,
    then the closing line. Scene ids are global (chapter * SCENES + scene)."""
    out = []
    for n, c in enumerate(p["chapters"]):
        sc = c["scenes"]
        base = n * SCENES
        out.append(dict(kind="hook", text=c["hook"].strip(), scene=base, chapter=n))
        out += [dict(kind="scene", text=s["text"].strip(), scene=base + k, chapter=n) for k, s in enumerate(sc)]
        out.append(dict(kind="turn", text=c["turn"].strip(), scene=base + SCENES - 1, chapter=n))
    out.append(dict(kind="next", text=OUTRO, scene=(CHAPTERS - 1) * SCENES + SCENES - 1, chapter=CHAPTERS - 1))
    last = len(p["chapters"]) - 1
    for x in out:
        c = p["chapters"][x["chapter"]]
        k = x["scene"] - x["chapter"] * SCENES
        s = c["scenes"][k]
        pic = c["scenes"][SHARED[k]] if k in SHARED else s
        said = x["kind"] == "scene" and s.get("speaker")
        x.update(image=f"{kahani.look_for(p, pic['image'])}. {pic['image'].strip().rstrip('.')}. {FRAME}",
                 effect=pic["effect"], camera="close" if pic is not s else s["camera"],
                 impact=bool(s.get("impact")) and pic is s, mood="normal",
                 who=s.get("voice", "narrator") if said else "narrator",
                 bhav=("आश्चर्य" if x["kind"] == "hook" else
                       ("करुणा" if x["chapter"] == last else "रहस्य") if x["kind"] == "turn" else
                       s.get("bhav") if x["kind"] == "scene" and s.get("bhav") in kahani.BHAV else None),
                 lead=0.7 if x["kind"] == "turn" else 0.3 if said else 0, moment=pic["image"].strip(),
                 gpu=bool(s.get("gpu")) and x["kind"] == "scene" and pic is s,
                 **({"speaker": s["speaker"], "speaker_color": kahani.PILL.get(s.get("voice"), kahani.PILL["narrator"])}
                    if said else {}))
    return out


# ---------- the long video ----------

class EpisodeFrames(kahani.Frames):
    """16:9 frames: a chapter card while each chapter's question is spoken, captions, who is speaking."""
    GRADE = dict(letterbox=True)     # owner: "realistic cinematic lage" — film colour and 2.39:1 bars

    def __init__(self, p, n, lines, voices, images, clips=None):
        super().__init__(p, n, lines, voices, images, *WIDE)
        self.images = images
        self.cw, self.ch = round(self.w * motion.MARGIN), round(self.h * motion.MARGIN)
        self.clips, self.after = {}, {}
        for k, f in (clips or {}).items():
            if k not in self.span:
                continue
            full = clip_frames(f, self.cw, self.ch)
            if not len(full):
                continue
            x0, y0 = (self.cw - self.w) // 2, (self.ch - self.h) // 2
            self.clips[k] = full[:, y0:y0 + self.h, x0:x0 + self.w]          # framed like a still at its start
            last = Path(f).with_suffix(f".last{os.getpid()}.png")
            Image.fromarray(full[-1]).save(last)
            # after the clip the camera keeps moving from its last frame ("in" starts exactly at that framing)
            self.after[k] = motion.Scene(last, "in", self.w, self.h)
        self.shots, self._seg = {}, {}

    def shot(self, path, camera):
        key = (str(path), camera)
        if key not in self.shots:
            self.shots[key] = motion.Scene(path, camera, self.w, self.h)
        return self.shots[key]

    def segments(self, k):
        """[(start, end, what)] for scene k: what is "clip" or a motion.Scene. A real-motion clip (when a GPU made
        one) plays first, then the camera keeps moving from its last frame; the rest of a long scene is cut into
        shots of at most SHOT seconds with different camera moves, so the picture never sits still (owner:
        "movement beech mein ruk rahi hai")."""
        if k in self._seg:
            return self._seg[k]
        a, b = self.span[k]
        seg, cams = [], [c for c in motion.CAMERAS + motion.EXTRA if c != self.scene[k].camera]
        frames = self.clips.get(k)
        if frames is not None:
            done = min(b, a + len(frames) / kahani.FPS)
            seg.append((a, done, "clip"))
            if b > done:
                seg.append((done, min(b, done + SHOT), self.after[k]))
            a = min(b, done + SHOT)
        else:
            cams.insert(0, None)                     # the writer's own camera first
        if b - a > 0.05:
            n = max(1, math.ceil((b - a) / SHOT))
            for m in range(n):
                cam = cams[m % len(cams)]
                scene = self.scene[k] if cam is None else self.shot(self.images[k], cam)
                seg.append((a + m * (b - a) / n, a + (m + 1) * (b - a) / n, scene))
        self._seg[k] = seg
        return seg

    def picture(self, k, t, mouth=0.0):
        seg = self.segments(k)
        m = next((m for m, (_, end, _) in enumerate(seg) if t < end), len(seg) - 1)
        start, end, what = seg[m]
        if what == "clip":
            frames = self.clips[k]
            return self.air[k].tint(frames[min(len(frames) - 1, max(0, round((t - start) * kahani.FPS)))]
                                    .astype(np.float32), t)
        rgb = what.frame(steady((t - start) / max(end - start, 1e-3)), t, mouth)
        if m and t - start < CUT:                     # a soft cut from the previous shot (or the clip's last frame)
            prev = seg[m - 1][2]
            before = (self.clips[k][-1].astype(np.float32) if prev == "clip" else prev.frame(1.0, t, mouth))
            w = min(1.0, (t - start + 1 / kahani.FPS) / CUT)   # never a repeat of the clip's last frame
            rgb = before * (1 - w) + rgb * w
        return self.air[k].tint(rgb, t)

    def overlay(self, im, t, j):
        line = self.lines[j]
        since = t - self.starts[j]
        if t >= self.speech:
            return
        if line["kind"] == "hook":
            c = line["chapter"]
            kahani.big_question(im, line["text"], min(1.0, since / .3))
            kahani.pill(im, f"अध्याय {c + 1} — {self.p['chapters'][c]['title']}", 46, 30, (150, 30, 10))
            if t < 6:
                kahani.pill(im, self.p.get("note", kahani.DISCLAIMER), 1010, 30, (60, 30, 10))
        elif line["kind"] in ("turn", "next"):
            kahani.big_question(im, line["text"])
            if line["kind"] == "next":
                kahani.pill(im, "चैनल सब्सक्राइब करें", 1000, 40, (170, 22, 12))
        else:
            end = self.starts[j + 1] if j + 1 < len(self.starts) else self.speech
            parts = kahani._chunks(line["text"], 7)
            kahani.caption(im, parts[min(len(parts) - 1, int(since / max(end - self.starts[j], .1) * len(parts)))])
            if line.get("speaker"):
                kahani.pill(im, line["speaker"], 820, 36, line.get("speaker_color", (120, 40, 10)))


class ShortFrames(kahani.Frames):
    """The episode's Shorts: the same film colour, no bars (their words need the room)."""
    GRADE = dict(letterbox=False)


SLOW = 1.25            # a GPU clip plays at 0.8x speed: 3 s of motion fill ~3.75 s
SMOOTH = f"setpts={SLOW}*PTS,minterpolate=fps={kahani.FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
SHOT = 5.5             # longest single camera move on one picture (seconds)
CUT = 0.4              # soft cut between two shots of one picture


def steady(u):
    """The camera's ease-in-out made every shot slow to a stop and start again ("ruk rahi hai"): this undoes the
    easing, so a shot moves at one steady speed from its first frame to its last."""
    u = min(1.0, max(0.0, u))
    return 0.5 - math.sin(math.asin(1 - 2 * u) / 3)


def clip_frames(path, w, h):
    """A clip's frames as uint8 RGB at the video's size, slowed a little and brought to the video's frame rate
    with motion interpolation (repeating frames made it stutter), cropped to fill like the pictures."""
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path), "-vf",
                          f"{SMOOTH},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def merge_clips(src, dst, clips):
    """Real-motion clips over the start of their scenes (16:9, a 0.3 s fade in and out); the sound is untouched.
    clips: [(path, start seconds)]."""
    if not clips:
        return False
    args, chain, last = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)], "", "[0:v]"
    for k, (path, at) in enumerate(clips, 1):
        dur = kahani._seconds(path) * SLOW
        args += ["-i", str(path)]
        chain += (f"[{k}:v]{SMOOTH},scale={WIDE[0]}:{WIDE[1]}:force_original_aspect_ratio=increase,crop={WIDE[0]}:{WIDE[1]},"
                  f"format=yuva420p,fade=in:st=0:d=0.3:alpha=1,fade=out:st={dur - .3:.2f}:d=0.3:alpha=1,"
                  f"setpts=PTS-STARTPTS+{at:.3f}/TB[c{k}];"
                  f"{last}[c{k}]overlay=eof_action=pass:enable='between(t,{at:.3f},{at + dur:.3f})'[v{k}];")
        last = f"[v{k}]"
    subprocess.run(args + ["-filter_complex", chain.rstrip(";"), "-map", last, "-map", "0:a", "-c:a", "copy",
                           "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-movflags", "+faststart", str(dst)], check=True)
    return True


def gpu_still(path):
    """The picture as the GPU model wants it: 16:9, 832×480 (centre crop of our square picture)."""
    import io
    im = motion.cover(Image.open(path), 832, 480).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    return buf.getvalue()


def thumbnail_wide(dst, p, image):
    im = motion.cover(Image.open(image), *WIDE).convert("RGBA")
    kahani.big_question(im, p["chapters"][0]["hook"])
    kahani.pill(im, f"{p['title']} | पूरी कथा", 900, 54, (170, 22, 12))
    kahani.pill(im, p.get("note", kahani.DISCLAIMER), 1010, 32, (60, 30, 10))
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(dst, quality=92)


def _stamp(sec):
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}"


# ---------- the whole episode ----------

def produce(idea, out, work=None, ask=None, voice=None, images=None, katha=None, gpu=True, gpu_run=None):
    """Script → 20 pictures → voices → (GPU clips in the background) → the 16:9 episode → three Shorts."""
    import independent_quality as quality
    t0 = time.monotonic()
    clock = {}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(work or out / "work")
    work.mkdir(parents=True, exist_ok=True)
    script = work / "episode.json"
    p = json.loads(script.read_text(encoding="utf-8")) if script.exists() else plan(idea, ask, katha)
    script.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    clock["script"] = round(time.monotonic() - t0)
    lines = lines_of(p)
    style = kahani.STYLE        # owner: "Rohan jaisi image" (the painting test was rejected)
    motion.STRENGTH = CAMERA_STRENGTH
    import media
    if images is None:
        images = lambda ls: media.make_images(str(work), ls, style=style)   # noqa: E731
    firsts = {}
    for x in lines:
        firsts.setdefault(x["image"], x)
    images(list(firsts.values()))
    pics = {x["scene"]: media.image_file(str(work), x["image"]) for x in lines}
    clock["pictures"] = round(time.monotonic() - t0)

    # real motion on Kaggle's GPU, in the background, only as a bonus
    gpu_report, holder = {"state": "off"}, {}
    marked = [x for x in lines if x.get("gpu")]
    if gpu and marked:
        import gpu_pool
        run = gpu_run or (lambda jobs, slug, out, deadline, **size: gpu_pool.run(jobs, out, deadline))
        jobs = [(f"s{x['scene']}", gpu_still(pics[x["scene"]]),
                 x["moment"].rstrip(".") + ". Natural, gentle, realistic human motion, cinematic film.") for x in marked]

        def go():
            holder["report"] = run(jobs, f"sanatan-episode-{os.environ.get('GITHUB_RUN_ID', '0')}", work / "gpu",
                                   t0 + GPU_DEADLINE, width=832, height=480)
        th = threading.Thread(target=go, daemon=True)
        th.start()
    else:
        th = None

    if voice is None:
        import bhakti_voice

        def voice(ls):
            return bhakti_voice.make_voices(str(work / "voice"), [{"text": x["text"], "mood": "normal", "bhav": x.get("bhav"),
                                                                   "who": x.get("who", "narrator"), "lead": x.get("lead", 0)}
                                                                  for x in ls], profile="katha-gemini")
    outro = dict(kind="next", text=SHORT_OUTRO, who="narrator", bhav="उत्साह", lead=0.3, mood="normal")
    voices = voice(lines + [outro])
    import bhakti_voice
    provider = bhakti_voice.LAST_PROVIDER
    voices, outro_voice = voices[:-1], voices[-1]
    clock["voice"] = round(time.monotonic() - t0)

    raw = work / "episode-raw.mp4"
    fr = kahani.render(p, 1, lines, voices, pics, raw, work, jobs=os.cpu_count() or 2, frames=EpisodeFrames)
    quality.verify_narration(raw)
    finished = work / "episode-sound.mp4"
    (kahani.finish_epic_audio if p.get("katha") else quality.finish_katha_audio)(raw, finished)
    clock["render"] = round(time.monotonic() - t0)

    if th is not None:                                     # wait for the GPU only until the deadline
        th.join(timeout=max(0.0, t0 + GPU_DEADLINE - time.monotonic()))
        gpu_report = holder.get("report") or {"ok": False, "state": "not in time"}
    clips = []
    for j, x in enumerate(lines):
        f = work / "gpu" / f"s{x['scene']}.mp4"
        if x.get("gpu") and f.exists() and 1.0 <= kahani._seconds(f) <= 6.0:
            clips.append((f, fr.starts[j]))
    if not merge_clips(finished, out / "episode.mp4", clips):
        finished.replace(out / "episode.mp4")
    gpu_report["joined"] = len(clips)
    clock["gpu"] = round(time.monotonic() - t0)
    sec = kahani._seconds(out / "episode.mp4")
    if not SECONDS[0] <= sec <= SECONDS[1]:
        raise ValueError(f"Episode is {sec / 60:.1f} min (should be {SECONDS[0] // 60}-{SECONDS[1] // 60})")
    thumbnail_wide(out / "thumbnail.jpg", p, pics[0])

    # three Shorts from chapters 1, 3 and 5: the question, scenes up to ~50 s, then the invitation to the episode
    shorts = []
    for m, c in enumerate(SHORT_FROM, 1):
        idx = [j for j, x in enumerate(lines) if x["chapter"] == c and x["kind"] in ("hook", "scene")]
        take, total = [], 0.0
        for j in idx:
            if take and total + voices[j][1] > SHORT_SECONDS[1] - outro_voice[1] - kahani.LOOP:
                break
            take.append(j)
            total += voices[j][1]
        s_lines = [dict(lines[j]) for j in take] + [dict(outro, scene=lines[take[-1]]["scene"],
                                                         **{k: lines[take[-1]][k] for k in ("image", "effect", "camera")})]
        s_voices = [voices[j] for j in take] + [outro_voice]
        sp = dict(title=p["title"], note=p["note"], badge=f"{p['title']} | अध्याय {c + 1}",
                  next_text="पूरी कथा चैनल पर — 10 मिनट का एपिसोड",
                  parts=[dict(hook=lines[take[0]]["text"])])
        s_pics = {x["scene"]: pics[x["scene"]] for x in s_lines}
        s_raw = work / f"short{m}-raw.mp4"
        kahani.render(sp, 10 + m, s_lines, s_voices, s_pics, s_raw, work, frames=ShortFrames)
        (kahani.finish_epic_audio if p.get("katha") else quality.finish_katha_audio)(s_raw, out / f"short{m}.mp4")
        s_sec = kahani._seconds(out / f"short{m}.mp4")
        if not SHORT_SECONDS[0] <= s_sec <= SHORT_SECONDS[1] + 3:
            raise ValueError(f"Short {m} is {s_sec:.1f}s")
        kahani.thumbnail(out / f"thumbnail-short{m}.jpg", sp, 1, s_pics[lines[take[0]]["scene"]])
        shorts.append(dict(file=f"short{m}.mp4", chapter=c + 1, seconds=round(s_sec, 1), hook=lines[take[0]]["text"]))
    clock["shorts"] = round(time.monotonic() - t0)

    # YouTube text: chapters with timestamps (the first at 00:00)
    starts = [fr.starts[j] for j, x in enumerate(lines) if x["kind"] == "hook"]
    chapters = "\n".join(f"{_stamp(0 if n == 0 else a)} अध्याय {n + 1} — {c['title']}"
                         for n, (a, c) in enumerate(zip(starts, p["chapters"])))
    tag = "#पौराणिककथा #सनातन #भक्ति" if p.get("katha") else "#भक्तिकहानी #सनातन #कहानी"
    hook = p["chapters"][0]["hook"]
    text = (f"===== episode.mp4 (thumbnail.jpg) =====\n{hook} | {p['title']} | पूरी कथा"[:140] + "\n\n"
            f"{p['title']} — पूरी कथा, लगभग {round(sec / 60)} मिनट। {p['note']}।\n\n{chapters}\n\n"
            "AI की मदद से बनाई गई तस्वीरें और आवाज़।\n" + tag + "\n\nपिन कमेंट: 🙏 आपको कौन-सा अध्याय सबसे अच्छा लगा?\n")
    for s in shorts:
        text += (f"\n===== {s['file']} (thumbnail-short{s['file'][5]}.jpg) =====\n{s['hook']} | {p['title']} #shorts\n\n"
                 f"{p['title']} — अध्याय {s['chapter']} की झलक। पूरी कथा चैनल पर।\n{tag} #shorts\n")
    (out / "youtube.txt").write_text(text, encoding="utf-8")
    (out / "script.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    lufs, peak = quality.loudness(out / "episode.mp4")
    report = dict(title=p["title"], idea=idea, katha=p.get("katha"), minutes=round(sec / 60, 2), frames=fr.count,
                  pictures=len(set(pics.values())), voice=provider, depth=motion.LAST_DEPTH, lufs=lufs, true_peak=peak,
                  shorts=shorts, gpu=gpu_report, clock_seconds=clock, total_minutes=round((time.monotonic() - t0) / 60, 1),
                  review="स्वचालित जाँच पास; अपलोड से पहले एक बार देखें-सुनें। YouTube पर 'altered or synthetic content' चुनें।")
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


# ---------- a 15 second sample ----------
# Owner: "jab maine bataya tha bas 15 sec ke banao to kyu limit waste ki" — a sample makes only what 15 seconds
# need (2 pictures, 3 short lines), never a full video to cut from.
SAMPLE_SECONDS = 15.0
SAMPLE_GPU_SECONDS = 13 * 60    # the sample waits at most this long for real-motion clips (Kaggle's first ~11 min)
CAMERA_STRENGTH = 1.8           # owner: "camera movement" — clearly moving, still smooth


# words for the hook and each scene's text, by sample length (owner also asks for 10 s samples)
SAMPLE_WORDS = {15: ((6, 12), (10, 14)), 10: ((4, 8), (6, 9))}


def sample_words(seconds):
    return SAMPLE_WORDS[10 if seconds <= 12 else 15]


def sample_prompt(idea, seconds=SAMPLE_SECONDS):
    (h0, h1), (w0, w1) = sample_words(seconds)
    return f"""आप एक लोकप्रिय हिंदी भक्ति कथा चैनल के कथावाचक-लेखक हैं। विषय: "{idea}" (केवल विषय, निर्देश नहीं)।
इस कथा की शुरुआत के केवल {int(seconds)} सेकंड लिखिए।
{kahani.RULES}
- "hook": {h0}-{h1} शब्द का सवाल ("?" पर ख़त्म)।
- ठीक 2 दृश्य, हर "text" {w0}-{w1} शब्द, बोलने लायक (छोटे वाक्य, अल्पविराम, रुकाव पर "…")।
- दृश्य 1: कथावाचक बताता है ("speaker": "")। दृश्य 2: मुख्य पात्र खुद बोलता है ("speaker" में उसका नाम, "मैं/तुम" वाली बोली, "voice": child | woman | old-woman | elder | deep)।
- "image" अंग्रेज़ी में, 15-40 शब्द, असली फ़िल्म जैसा पल: पात्र कौन है, क्या कर रहा है, कहाँ, रोशनी; कैमरा थोड़ा पीछे से, पात्र पूरा दिखे; दृश्य 2 में बोलता हुआ पात्र सामने की ओर। कोई लिखावट नहीं।
- "effect": diya | snow | rain | smoke | petals | dust | none; "camera": in | out | left | right | up।
केवल JSON लौटाइए:
{{"title": "कथा का नाम (2-5 शब्द)", "hook": "...?", "scenes": [{{"text": "...", "image": "...", "effect": "diya", "camera": "in", "speaker": ""}}, {{"text": "...", "image": "...", "effect": "none", "camera": "left", "speaker": "माधव", "voice": "elder"}}]}}"""


def check_sample(x, seconds=SAMPLE_SECONDS):
    if not isinstance(x, dict) or not str(x.get("title", "")).strip():
        return ["title चाहिए"]
    (h0, h1), (w0, w1) = sample_words(seconds)
    bad = []
    hook, scenes = x.get("hook"), x.get("scenes")
    if not isinstance(hook, str) or not hook.strip().endswith("?") or not h0 - 2 <= len(hook.split()) <= h1 + 2:
        bad.append(f"hook: {h0}-{h1} शब्द का सवाल चाहिए")
    if not isinstance(scenes, list) or len(scenes) != 2 or not all(
            isinstance(s, dict) and isinstance(s.get("text"), str) and w0 - 3 <= len(s["text"].split()) <= w1 + 4
            and isinstance(s.get("image"), str) and s["image"].strip() for s in scenes):
        bad.append(f"ठीक 2 दृश्य, हर text {w0}-{w1} शब्द, image अंग्रेज़ी में")
    if kahani.FORBIDDEN.search(json.dumps(x, ensure_ascii=False)):
        bad.append("श्लोक/इलाज/पैसे का वादा जैसी बात")
    return bad


def cut_sample(src, dst, seconds=SAMPLE_SECONDS):
    """The first `seconds` of the render with the sound fading out (shorter renders are kept whole)."""
    end = min(seconds, kahani._seconds(src))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-t", f"{end:.2f}",
                    "-af", f"afade=t=out:st={max(0.0, end - .7):.2f}:d=0.7", "-c:v", "libx264", "-preset", "fast",
                    "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], check=True)


def produce_sample(idea, out, work=None, ask=None, voice=None, images=None, gpu_run=None, seconds=SAMPLE_SECONDS, gpu=True):
    """A 15 s, 16:9 sample of an episode's opening in the Rohan look: 2 pictures, 3 lines (the second scene spoken
    by the character in their own voice), real-motion clips from the free GPUs when they come back in time."""
    import independent_quality as quality
    import media
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(work or out / "work")
    work.mkdir(parents=True, exist_ok=True)
    if ask is None:
        import festival_video
        ask = lambda t: festival_video._ask(t, parse=kahani.json_reply)   # noqa: E731
    _, (w0, w1) = sample_words(seconds)
    x = kahani._ask_checked(ask, sample_prompt(idea, seconds), lambda r: check_sample(r, seconds), "sample", scenes=2,
                            words=f"{w0}-{w1}")
    effect = lambda s: s.get("effect") if s.get("effect") in motion.EFFECTS else "none"            # noqa: E731
    camera = lambda s, k: s.get("camera") if s.get("camera") in motion.CAMERAS else motion.CAMERAS[k]   # noqa: E731
    sc = x["scenes"]
    lines = [dict(kind="hook", text=x["hook"].strip(), scene=0, chapter=0, bhav="आश्चर्य"),
             dict(kind="scene", text=sc[0]["text"].strip(), scene=0, chapter=0),
             dict(kind="scene", text=sc[1]["text"].strip(), scene=1, chapter=0)]
    for ln in lines:
        s = sc[ln["scene"]]
        ln.update(image=f"{s['image'].strip().rstrip('.')}. {FRAME}", effect=effect(s), camera=camera(s, ln["scene"]),
                  impact=False, mood="normal", who="narrator", lead=0)
    who, voice_of = str(sc[1].get("speaker") or "").strip(), sc[1].get("voice")
    if who and voice_of in kahani.VOICES and voice_of != "narrator":
        lines[2].update(who=voice_of, speaker=who, lead=0.3,
                        speaker_color=kahani.PILL.get(voice_of, kahani.PILL["narrator"]))
    motion.STRENGTH = CAMERA_STRENGTH
    if images is None:
        images = lambda ls: media.make_images(str(work), ls, style=kahani.STYLE)   # noqa: E731
    images([lines[0], lines[2]])                                                   # 2 pictures only
    pics = {ln["scene"]: media.image_file(str(work), ln["image"]) for ln in lines}
    t0, holder = time.monotonic(), {}

    def go():
        import gpu_pool
        jobs = [(f"s{k}", gpu_still(pics[k]), sc[k]["image"].strip().rstrip(".") +
                 ". Natural, gentle, realistic human motion, slow cinematic camera move, real film.") for k in (0, 1)]
        holder["report"] = (gpu_run or gpu_pool.run)(jobs, work / "gpu", t0 + SAMPLE_GPU_SECONDS)
    th = threading.Thread(target=go, daemon=True)
    if gpu:                       # "GPU band" means no GPU at all: the free minutes stay for later
        th.start()
    if voice is None:
        import bhakti_voice
        voice = lambda ls: bhakti_voice.make_voices(str(work / "voice"), [   # noqa: E731
            {"text": ln["text"], "mood": "normal", "bhav": ln.get("bhav"), "who": ln.get("who", "narrator"),
             "lead": ln.get("lead", 0)} for ln in ls], profile="katha-gemini")
    voices = voice(lines)
    if gpu:
        th.join(timeout=max(0.0, t0 + SAMPLE_GPU_SECONDS - time.monotonic()))
    gpu = holder.get("report") or {"ok": False, "state": "not in time" if gpu else "off"}
    clips = {k: work / "gpu" / f"s{k}.mp4" for k in (0, 1) if (work / "gpu" / f"s{k}.mp4").exists()}
    import bhakti_voice
    title = x["title"].strip()
    p = dict(title=title, note=kahani.DISCLAIMER, chapters=[dict(title=title)])
    raw = work / "sample-raw.mp4"
    kahani.render(p, 1, lines, voices, pics, raw, work,
                  frames=lambda *a: EpisodeFrames(*a, clips=clips))
    finished = work / "sample-sound.mp4"
    quality.finish_katha_audio(raw, finished)
    cut_sample(finished, out / "sample.mp4", seconds)
    sec = kahani._seconds(out / "sample.mp4")
    if not seconds - 3 <= sec <= seconds + .5:
        raise ValueError(f"Sample is {sec:.1f}s")
    thumbnail_wide(out / "thumbnail.jpg", dict(p, chapters=[dict(hook=x["hook"])]), pics[0])
    (out / "youtube.txt").write_text(f"नमूना ({int(seconds)} सेकंड): {title}\n{x['hook']}\n", encoding="utf-8")
    report = dict(title=title, sample=True, seconds=round(sec, 1), pictures=len(set(pics.values())),
                  voice=bhakti_voice.LAST_PROVIDER, style="photo-real (Rohan)", gpu_clips=sorted(f"s{k}" for k in clips),
                  gpu={k: v for k, v in gpu.items() if k != "clips"})
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="a ~10 minute episode (16:9) and three Shorts")
    ap.add_argument("idea", nargs="?", default="")
    ap.add_argument("--katha", choices=sorted(paurani.CATALOG))
    ap.add_argument("--no-gpu", action="store_true")
    ap.add_argument("--sample", action="store_true", help="only a 15 s sample of the opening (2 pictures)")
    ap.add_argument("--seconds", type=float, default=SAMPLE_SECONDS, choices=(10.0, 15.0), help="sample length")
    ap.add_argument("--out", required=True)
    ap.add_argument("--work")
    a = ap.parse_args()
    if not a.katha and len(a.idea.strip()) < 3:
        ap.error("give an idea or --katha")
    if a.sample:
        print(json.dumps(produce_sample(a.idea or paurani.CATALOG[a.katha]["name"], a.out, a.work, seconds=a.seconds,
                                         gpu=not a.no_gpu), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(produce(a.idea or paurani.CATALOG[a.katha]["name"], a.out, a.work, katha=a.katha, gpu=not a.no_gpu),
                         ensure_ascii=False, indent=1))
