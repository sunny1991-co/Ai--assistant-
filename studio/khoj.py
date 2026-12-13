"""Khoj ki Duniya studio.

  python studio/khoj.py script "पुराने फोन से सोना कैसे निकलता है"   → studio/topics/<slug>/script.md (for review)
  python studio/khoj.py make <slug> [short|long|both]                → studio/topics/<slug>/out/: short.mp4, long.mp4, thumbnail.jpg, youtube.txt
  python studio/khoj.py daily [YYYY-MM-DD]                            → tonight's topic + script, waiting for approval
  python studio/khoj.py mark <slug> made|rejected                      → studio/topics/daily.json
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scriptmd, writer, media  # noqa: E402

TOPICS = os.environ.get("KHOJ_TOPICS", os.path.join(HERE, "topics"))
CACHE = os.environ.get("KHOJ_CACHE", os.path.join(HERE, ".cache"))


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def summary(md):
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        open(f, "a", encoding="utf-8").write(md + "\n")


def cmd_script(topic):
    log("writing script:", topic)
    s = writer.write(topic)
    s["sources"] = writer.check_sources(s["sources"])
    slug = s["slug"]; n = 2
    while os.path.exists(os.path.join(TOPICS, slug)):
        slug = f"{s['slug']}-{n}"; n += 1
    d = os.path.join(TOPICS, slug); os.makedirs(d)
    for x in s["sources"]:
        if not x.pop("ok", True):
            x["name"] = "⚠ (लिंक नहीं खुला, जाँचें) " + x.get("name", "")
    md = scriptmd.dump(s)
    open(os.path.join(d, "script.md"), "w", encoding="utf-8").write(md)
    log(f"saved studio/topics/{slug}/script.md ({len(s['short'])} short lines, {len(s['long'])} long lines, writer: {s['writer']})")
    summary(f"## ✅ स्क्रिप्ट तैयार: `{slug}`\n\nलिखी: {s['writer']} · Short {len(s['short'])} लाइन · Long {len(s['long'])} लाइन\n\n"
            + "".join(f"- {n}\n" for n in s.get("notes", [])) + "\n"
            f"**आगे:** ऑटो मोड में Short और लंबी वीडियो अपने आप शुरू होंगी।\n\n"
            f"बदलना हो तो `studio/topics/{slug}/script.md` फ़ाइल GitHub पर ✏️ से बदलें।\n\n---\n\n" + md)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        open(out, "a").write(f"slug={slug}\n")
    return slug


CLIP_PICTURES = 3        # Kaggle real motion for the Short's first three pictures (the hook first)
CLIP_MINUTES = 35        # the Short never waits longer for Kaggle; clips not back by then are left out
CLIP_MOTION = ". Realistic natural motion, slow cinematic camera move, stable shapes, real film."


def start_clips(d, lines, imgs, run=None, minutes=None):
    """Kaggle only (Hugging Face is kept for the story videos), in the background while the voice is made.
    Returns wait() -> {picture path: clip path} of the clips back in time."""
    import threading
    order = list(dict.fromkeys(p for p in imgs if os.path.exists(p)))[:CLIP_PICTURES]
    prompt = {}
    for line, p in zip(lines, imgs):
        prompt.setdefault(p, line["image"])
    folder = os.path.join(d, "gpu")
    deadline = time.monotonic() + (CLIP_MINUTES if minutes is None else minutes) * 60
    state = {}

    def go():
        try:
            import io
            from PIL import Image, ImageOps
            import gpu_pool
            jobs = []
            for k, p in enumerate(order):
                buf = io.BytesIO()
                ImageOps.fit(Image.open(p).convert("RGB"), (832, 480), Image.LANCZOS).save(buf, "JPEG", quality=90)
                jobs.append((f"khoji-{k + 1}", buf.getvalue(), prompt[p] + CLIP_MOTION))
            state["report"] = (run or (lambda j, o, dl: gpu_pool.run(j, o, dl, found=gpu_pool.providers(
                size=(832, 480), only=("kaggle",)))))(jobs, folder, deadline)
        except Exception as exc:  # noqa: BLE001 — the Short never fails because of the GPU
            state["report"] = {"state": "error", "error": type(exc).__name__}
    th = threading.Thread(target=go, daemon=True)
    if order:
        th.start()

    def wait():
        if order:
            th.join(timeout=max(0.0, deadline - time.monotonic()))
        made = {p: os.path.join(folder, f"khoji-{k + 1}.mp4") for k, p in enumerate(order)}
        made = {p: c for p, c in made.items() if os.path.exists(c) and os.path.getsize(c) > 2_000}
        log(f"Kaggle clips: {len(made)} of {len(order)} ({state.get('report', {}).get('state', 'not in time')})")
        return made
    return wait


VOICE = {"provider": None}      # "sarvam" or "madhur": one voice for every video of this run


def voices(lines, language, sarvam=None, madhur=None):
    """Khoji's own Sarvam voice; when Sarvam has no credit (owner, 13 Dec), the free Microsoft Madhur voice for
    the Hindi video and no English video. Never two voices in one video."""
    sarvam = sarvam or media.make_voices
    madhur = madhur or media.madhur_voices
    if VOICE["provider"] != "madhur":
        try:
            vf = sarvam(os.path.join(CACHE, "voice"), lines, log=log, language=language)
            VOICE["provider"] = "sarvam"
            return vf
        except RuntimeError as e:
            if language != "hi-IN" or VOICE["provider"] == "sarvam":
                raise
            log(f"Sarvam voice not available ({e}); Microsoft Madhur voice for the whole video")
    VOICE["provider"] = "madhur"
    if language != "hi-IN":
        raise RuntimeError("English needs Sarvam")
    return madhur(os.path.join(CACHE, "voice"), lines, log=log)


def cmd_make(slug, which="both"):
    import render  # needs numpy + pillow; only loaded for videos
    d = os.path.join(TOPICS, slug)
    sp = os.path.join(d, "script.md")
    if not os.path.exists(sp):
        raise SystemExit(f"No script: studio/topics/{slug}/script.md")
    s = scriptmd.parse(open(sp, encoding="utf-8").read())
    out = os.path.join(d, "out"); os.makedirs(out, exist_ok=True)
    fmts = ["short", "long"] if which == "both" else [which]
    for fmt in fmts:
        if not s[fmt]:
            raise SystemExit(f"script.md has no {fmt.upper()} lines")
    for fmt in fmts:
        lines = s[fmt]
        log(f"{fmt}: {len(lines)} lines → pictures")
        media.make_images(d, lines, log, style=media.REAL_STYLE)
        imgs = [media.image_file(d, line["image"]) for line in lines]
        clips_wait = start_clips(d, lines, imgs) if fmt == "short" else (lambda: {})
        clips = None
        for language in ("hi-IN", "en-IN"):
            if language == "en-IN" and VOICE["provider"] == "madhur":
                log(f"{fmt} en-IN: skipped (English needs Sarvam, which has no credit now)")
                continue
            narration = lines
            sources = s["sources"] if fmt == "long" else []
            title = s["title"]
            filename = f"{fmt}.mp4"
            if language == "en-IN":
                narration = [dict(line, **{k: media.english(line[k]) for k in ("text", "tag", "badge")
                                          if line.get(k)}) for line in lines]
                sources = [dict(source, name=media.english(source.get("name", ""))) for source in sources]
                title = media.english(title)
                filename = f"{fmt}-en.mp4"
            log(f"{fmt} {language}: voice")
            try:
                vf = voices(narration, language)
            except RuntimeError as e:
                if language == "en-IN":
                    log(f"{fmt} en-IN: skipped ({e})")
                    continue
                raise
            dst = os.path.join(out, filename)
            if clips is None:
                clips = clips_wait()
            total, _ = render.render(fmt, narration, vf, imgs, dst, CACHE, sources, title, log, language=language,
                                     clips=clips)
            log(f"{fmt} {language}: done {total:.0f} s → {dst}")
    # Use a picture from a format rendered in this run.
    src = s[fmts[-1]]
    scene = str(s.get("thumbnail_scene", "")).strip()
    index = int(scene) - 1 if scene.isdecimal() and len(scene) <= 4 else -1
    pick = src[index] if "long" in fmts and 0 <= index < len(src) else src[0]
    render.thumbnail(media.image_file(d, pick["image"]), s.get("thumbnail_text") or s["title"] or s["topic"], os.path.join(out, "thumbnail.jpg"), CACHE)
    srcs = "\n".join(f"• {x['name']} {x['url']}".strip() for x in s["sources"])
    short_title = s.get("short_title") or s["title"] or s["topic"]
    yt = (f"शीर्षक: {s['title']}\n\nविवरण:\n{s['description']}\n\nजानकारी के स्रोत:\n{srcs}\n\n#खोजकीदुनिया #KhojKiDuniya\n\n"
          f"टैग: {', '.join(s['tags'])}\n\nShort का शीर्षक: {short_title[:80]} #Shorts\n")
    if which == "both":
        yt += "\nअपलोड के बाद: Short की Related video में इसी विषय की लंबी वीडियो चुनें।\n"
    open(os.path.join(out, "youtube.txt"), "w", encoding="utf-8").write(yt)
    log("all done:", out)
    return out


# ---- Owner (13 Dec): "Roz ka Khoji Short banao, script meri manzoori ke baad" -------------------------------
# Every evening (19:00 IST) a fresh topic is chosen and its script written; it waits in the app until the owner
# approves it (then only the Short is made) or rejects it. studio/topics/daily.json is the list the app reads.
DAILY = os.path.join(TOPICS, "daily.json")
CATEGORIES = (   # one a day, in turn (the same fields as the app's 🔎 Khoji search)
    ("रोज़मर्रा के रहस्य", "an everyday thing in India people see daily but never knew why it is so"),
    ("विज्ञान", "surprising everyday science"),
    ("खेती", "farming in India: how something reaches our plate"),
    ("चीज़ें कैसे बनती हैं", "how a common product is made in India"),
    ("परिवहन", "trains, roads, ships or planes: a clever thing behind them"),
    ("प्रकृति", "nature and geography of India: a real natural wonder"),
    ("इतिहास", "a true, well documented fact from Indian history"),
    ("साइबर जागरूकता", "a common online fraud in India and the simple way to stay safe"),
)
TOPIC_RULES = """Pick ONE topic for a 45-second Hindi YouTube Short of the curiosity channel "खोज की दुनिया".
Category: {category}.
Rules: a real, checkable fact with reliable public sources (no rumours, no health or money advice, no religion
or politics, nothing about a living private person); a "क्यों" or "कैसे" question a common Indian family is
curious about; simple Hindi; at most 80 characters; ends with "?".
Not one of these (already made): {used}.
Answer only JSON: {{"topic": "..."}}"""


def ist_today():
    from datetime import datetime, timedelta, timezone
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()


def daily_list():
    import json
    return json.load(open(DAILY, encoding="utf-8")) if os.path.exists(DAILY) else []


def save_daily(items):
    import json
    os.makedirs(TOPICS, exist_ok=True)
    open(DAILY, "w", encoding="utf-8").write(json.dumps(items, ensure_ascii=False, indent=1) + "\n")


def used_topics():
    """The question of every topic already made (first line of its script.md)."""
    out = []
    for d in sorted(os.listdir(TOPICS)) if os.path.isdir(TOPICS) else []:
        f = os.path.join(TOPICS, d, "script.md")
        if os.path.exists(f):
            first = open(f, encoding="utf-8").readline().lstrip("# ").strip()
            out.append(first or d)
    return out + [x.get("topic", "") for x in daily_list()]


def pick_topic(day, ask=None):
    """A fresh curiosity question for this day's category (Gemini, no web search: one small request)."""
    import json, re
    from datetime import date
    category = CATEGORIES[date.fromisoformat(day).toordinal() % len(CATEGORIES)]
    used = used_topics()
    norm = lambda t: re.sub(r"[\s?？।!,.]+", "", t)
    ask = ask or (lambda prompt: writer.gemini_plain(prompt, os.environ["GEMINI_API_KEY"])[0])
    for _ in range(3):
        text = ask(TOPIC_RULES.format(category=f"{category[0]} ({category[1]})", used="; ".join(used[-60:]) or "none"))
        try:
            topic = str(json.loads(re.sub(r"```(?:json)?", "", text).strip()).get("topic", "")).strip()
        except (ValueError, AttributeError):
            continue
        ok = (topic.endswith("?") and len(topic) <= 100 and any("\u0900" <= c <= "\u097f" for c in topic)
              and norm(topic) not in {norm(u) for u in used})
        if ok:
            return topic, category[0]
        used.append(topic)
    raise RuntimeError("No fresh daily topic from the writer; tomorrow's run tries again")


def cmd_daily(day=None, ask=None, script=None):
    """Tonight's topic and script, waiting for the owner's approval. Skips a day that already has one."""
    day = day or ist_today()
    items = daily_list()
    if any(x.get("date") == day for x in items):
        log(f"daily {day}: already written")
        return None
    topic, category = pick_topic(day, ask)
    log(f"daily {day}: {category} — {topic}")
    slug = (script or cmd_script)(topic)
    items.append({"date": day, "slug": slug, "topic": topic, "category": category, "state": "waiting"})
    save_daily(items[-60:])
    summary(f"## 🗓️ आज की Khoji Short ({day})\n\n**{topic}**\n\nऐप → 🎬 Khoj Studio में स्क्रिप्ट पढ़ें और ✅ मंज़ूर दबाएँ।")
    return slug


def cmd_mark(slug, state):
    items = daily_list()
    for x in items:
        if x.get("slug") == slug:
            x["state"] = state
    save_daily(items)


if __name__ == "__main__":
    if sys.argv[1:2] == ["daily"]:
        cmd_daily(sys.argv[2] if len(sys.argv) > 2 else None)
        sys.exit(0)
    if sys.argv[1:2] == ["mark"]:
        cmd_mark(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if len(sys.argv) < 3 or sys.argv[1] not in ("script", "make"):
        print(__doc__); sys.exit(1)
    try:
        if sys.argv[1] == "script":
            cmd_script(" ".join(sys.argv[2:]))
        else:
            cmd_make(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "both")
    except RuntimeError as e:
        summary(f"## ❌ रुक गया\n\n{e}")
        print("ERROR:", e); sys.exit(2)
