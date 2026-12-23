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


def cmd_script(topic, quick=False):
    log("writing script:", topic + (" (30-60 s Short)" if quick else ""))
    s = writer.write(topic, quick=quick) if quick else writer.write(topic)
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


CLIP_PICTURES = 8        # real motion for the Short's most important pictures (the hook first): Hugging Face ~7, Kaggle the rest
LONG_CLIP_PICTURES = 4   # the long video (owner: "kaggle se cinematic or realistic"): its first four pictures
CLIP_MINUTES = 35        # the Short never waits longer for Kaggle; clips not back by then are left out
CLIP_MOTION = ". Realistic natural motion, slow cinematic camera move, stable shapes, real film."


def clip_order(lines, imgs):
    """Owner: "khai khai pr kegal k gpu" — real motion where it matters: the opening picture (the hook), the
    pictures of the key facts (lines with a badge), the closing picture (the result), then the rest in order."""
    have = [p for p in imgs if os.path.exists(p)]
    if not have:
        return []
    key = [p for line, p in zip(lines, imgs) if line.get("badge") and os.path.exists(p)]
    return list(dict.fromkeys([have[0], *key, have[-1], *have]))


def start_clips(d, lines, imgs, run=None, minutes=None, pictures=CLIP_PICTURES, part="short"):
    """In the background while the voice is made. 23 Dec: the Short also uses the channel's own Hugging Face account
    (about 7 free clips a day, a minute each); the long video stays on Kaggle, so it never takes the Short's share.
    Returns wait() -> {picture path: clip path} of the clips back in time."""
    import threading
    order = clip_order(lines, imgs)[:pictures]
    prompt = {}
    for line, p in zip(lines, imgs):
        prompt.setdefault(p, line["image"])
    folder = os.path.join(d, "gpu") if part == "short" else os.path.join(d, "gpu", part)   # own clips per video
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
                jobs.append((f"khoji-{part}-{k + 1}" if part != "short" else f"khoji-{k + 1}", buf.getvalue(), prompt[p] + CLIP_MOTION))
            state["report"] = (run or (lambda j, o, dl: gpu_pool.run(j, o, dl, found=gpu_pool.providers(
                size=(832, 480), only=("huggingface", "kaggle", "modal") if part == "short" else ("kaggle",)))))(jobs, folder, deadline)
        except Exception as exc:  # noqa: BLE001 — the Short never fails because of the GPU
            state["report"] = {"state": "error", "error": type(exc).__name__}
    th = threading.Thread(target=go, daemon=True)
    if order:
        th.start()

    def wait():
        if order:
            th.join(timeout=max(0.0, deadline - time.monotonic()))
        name = (lambda k: f"khoji-{part}-{k}") if part != "short" else (lambda k: f"khoji-{k}")
        made = {p: os.path.join(folder, name(k + 1) + ".mp4") for k, p in enumerate(order)}
        made = {p: c for p, c in made.items() if os.path.exists(c) and os.path.getsize(c) > 2_000}
        log(f"GPU clips: {len(made)} of {len(order)} ({state.get('report', {}).get('state', 'not in time')})")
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
    made_fmts, failed = [], {}
    for fmt in fmts:
        try:
            make_format(fmt, s, d, out)
            made_fmts.append(fmt)
        except Exception as e:   # noqa: BLE001 — owner (14 Dec): a failed long video must not cost the Short
            failed[fmt] = f"{type(e).__name__}: {e}"
            log(f"{fmt}: failed ({failed[fmt]})")
    if not made_fmts:
        raise RuntimeError("; ".join(f"{k}: {v}" for k, v in failed.items()))
    finish(s, d, out, made_fmts, which)
    if failed:
        log("not made: " + ", ".join(failed))
        raise PartlyMade(failed)
    return out


class PartlyMade(RuntimeError):
    """Some formats were made and are ready to publish, another failed."""


SHORT_MAX = 170           # owner (19 Dec): "Sach Samjho 1-3 min karo" (was 50 s), under the 179 s Shorts limit
SHORT_FASTER = (10, 20)   # the Madhur voice a little quicker, at most twice


def short_seconds(lines, vf):
    import render
    end = render.timeline(lines, [sec for _, sec in vf], render.layout("short")["MOVE_EVERY"], True)[1]
    return end + 2.3


def fit_short(lines, vf, language, again=None):
    """Over SHORT_MAX with Madhur: the same voice one step faster (+10 %, then +20 %), never more."""
    if VOICE["provider"] != "madhur" or language != "hi-IN":
        return vf
    again = again or (lambda k: media.madhur_voices(os.path.join(CACHE, "voice"), lines, log=log, faster=k))
    for k in SHORT_FASTER:
        sec = short_seconds(lines, vf)
        if sec <= SHORT_MAX:
            break
        log(f"short: {sec:.0f} s is over {SHORT_MAX} s; Madhur {k}% faster")
        vf = again(k)
    log(f"short: about {short_seconds(lines, vf):.0f} s")
    return vf


def trim_short(lines, vf, imgs):
    """Still over SHORT_MAX: leave out the longest middle line until it fits. The opening (the curiosity) and the
    last two lines (the answer and the hopeful end) always stay. Returns (lines, voices, pictures)."""
    lines, vf, imgs = list(lines), list(vf), list(imgs)
    while short_seconds(lines, vf) > SHORT_MAX and len(lines) > 4:
        k = max(range(1, len(lines) - 2), key=lambda i: vf[i][1])
        log(f"short: {short_seconds(lines, vf):.0f} s is over {SHORT_MAX} s; leaving out line {k + 1}")
        del lines[k], vf[k], imgs[k]
    return lines, vf, imgs


def make_format(fmt, s, d, out):
    import render
    lines = s[fmt]
    log(f"{fmt}: {len(lines)} lines → pictures")
    media.make_images(d, lines, log, style=media.REAL_STYLE)
    imgs = [media.image_file(d, line["image"]) for line in lines]
    clips_wait = start_clips(d, lines, imgs, pictures=CLIP_PICTURES if fmt == "short" else LONG_CLIP_PICTURES, part=fmt)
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
        shown = imgs
        if fmt == "short":
            vf = fit_short(narration, vf, language)
            narration, vf, shown = trim_short(narration, vf, imgs)
        dst = os.path.join(out, filename)
        if clips is None:
            clips = clips_wait()
            # owner (22 Dec): real footage like the top channels — free Pixabay clips for the pictures the GPU missed
            import stock
            clips = stock.clips_for(lines, imgs, os.path.join(d, "stock", fmt), have=clips, log=log)
        total, _ = render.render(fmt, narration, vf, shown, dst, CACHE, sources, title, log, language=language,
                                 clips=clips)
        log(f"{fmt} {language}: done {total:.0f} s → {dst}")


def finish(s, d, out, fmts, which):
    import render
    # Use a picture from a format rendered in this run.
    src = s[fmts[-1]]
    scene = str(s.get("thumbnail_scene", "")).strip()
    index = int(scene) - 1 if scene.isdecimal() and len(scene) <= 4 else -1
    pick = src[index] if "long" in fmts and 0 <= index < len(src) else src[0]
    render.thumbnail(media.image_file(d, pick["image"]), s.get("thumbnail_text") or s["title"] or s["topic"], os.path.join(out, "thumbnail.jpg"), CACHE)
    srcs = "\n".join(f"• {x['name']} {x['url']}".strip() for x in s["sources"])
    short_title = s.get("short_title") or s["title"] or s["topic"]
    yt = (f"शीर्षक: {s['title']}\n\nविवरण:\n{s['description']}\n\nजानकारी के स्रोत:\n{srcs}\n\n#सचसमझो #SachSamjho\n\n"
          f"टैग: {', '.join(s['tags'])}\n\nShort का शीर्षक: {short_title[:80]} #Shorts\n")
    if len(fmts) == 2:
        yt += "\nअपलोड के बाद: Short की Related video में इसी विषय की लंबी वीडियो चुनें।\n"
    open(os.path.join(out, "youtube.txt"), "w", encoding="utf-8").write(yt)
    log("all done:", out)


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
    # 19 Dec channel research: home and travel safety facts (LPG, trains) and "क्या सच में…?" myths get the most views
    ("घर की सुरक्षा", "a safety fact about something in every Indian home or journey (LPG cylinder, electricity, trains), "
                      "from official safety guidance"),
    ("क्या सच में", "a common belief Indians share, checked against reliable sources: true or a myth"),
    ("नए नियम", "a rule the Government of India has already notified (official gazette, PIB or ministry), with its start date"),
    # 20 Dec niche scan (owner: "Haan teeno banao"): quick body-science and temple-history Shorts break out even on
    # brand-new small channels; these two are made as 30-60 s Shorts (QUICK)
    ("शरीर का विज्ञान", "how the human body does one everyday thing (hiccups, goosebumps, yawning, sneezing), as explained "
                        "by textbooks, NIH or WHO pages; a fact about how the body works, never health, diet or treatment advice"),
    ("मंदिरों का इतिहास", "a famous Indian temple's architecture, engineering or history as documented by the ASI, UNESCO or "
                          "historians: how it was built and what a visitor can see, never miracle claims or belief"),
)
QUICK = {"शरीर का विज्ञान", "मंदिरों का इतिहास"}      # 30-60 s Shorts (writer.QUICK_SPEC)
TOPIC_RULES = """Pick ONE topic for a 1–3 minute Hindi YouTube Short of the curiosity channel "सच समझो".
Category: {category}.
What Indian viewers search and watch most right now (search phrases and popular video titles, best first;
only a signal of demand, never copy them):
{demand}
Pick the topic that the most people want AND fits the channel. If none of them fits, pick a fresh one from
the category.
Rules: a real, checkable fact with reliable public sources (no rumours, no news, no health or money advice, no
religion or politics (in "मंदिरों का इतिहास" only the documented architecture, engineering and history of the
building, never belief or miracles), nothing about a living person; in the category "नए नियम" only a rule already notified by
the Government of India, with an official source and start date, never a proposal or rumour); a "क्यों", "कैसे" or
"क्या सच में" question a common Indian family is curious about, naming the thing itself in its first words (as
people type it in search); simple Hindi; at most 80 characters; ends with "?".
Not one of these (already made): {used}.
Answer only JSON: {{"topic": "...", "demand": "the search phrase or title above it answers, or \"\""}}"""
LONG_DAYS = (0, 3)   # owner: "hafte mein 2 long" — Monday and Thursday (IST) also get the long video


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


def pick_topic(day, ask=None, want=None):
    """The topic for this day: what viewers search most (yt_topics), filtered for the channel by Gemini."""
    import json, re
    from datetime import date
    category = CATEGORIES[date.fromisoformat(day).toordinal() % len(CATEGORIES)]
    used = used_topics()
    norm = lambda t: re.sub(r"[\s?？।!,.]+", "", t)
    ask = ask or (lambda prompt: writer.gemini_plain(prompt, os.environ["GEMINI_API_KEY"])[0])
    if want is None:
        import yt_topics
        want = yt_topics.demand(category[0])
    log(f"demand ({category[0]}): {len(want)} searches/titles" + (f", top: {want[0]['q']}" if want else ""))
    listed = "\n".join(f"- {x['q']} ({x['where']}, {x['score']})" for x in want[:25]) or "- (none today)"
    for _ in range(3):
        text = ask(TOPIC_RULES.format(category=f"{category[0]} ({category[1]})", demand=listed,
                                      used="; ".join(used[-60:]) or "none"))
        try:
            reply = json.loads(re.sub(r"```(?:json)?", "", text).strip())
            topic = str(reply.get("topic", "")).strip()
            served = str(reply.get("demand", "") or "").strip()[:120]
        except (ValueError, AttributeError):
            continue
        ok = (topic.endswith("?") and len(topic) <= 100 and any("\u0900" <= c <= "\u097f" for c in topic)
              and norm(topic) not in {norm(u) for u in used})
        if ok:
            return topic, category[0], served
        used.append(topic)
    raise RuntimeError("No fresh daily topic from the writer; tomorrow's run tries again")


def which_for(day):
    from datetime import date
    return "both" if date.fromisoformat(day).weekday() in LONG_DAYS else "short"


def cmd_daily(day=None, ask=None, script=None, want=None):
    """Owner (14 Dec): "poora automatic". Tonight's topic and script; the workflow then makes the video at once
    (the Short daily, the long one too on LONG_DAYS). A script that fails the writer's checks makes no video.
    Skips a day that already has one. Returns (slug, which) or None."""
    day = day or ist_today()
    items = daily_list()
    if any(x.get("date") == day for x in items):
        log(f"daily {day}: already written")
        return None
    topic, category, served = pick_topic(day, ask, want)
    log(f"daily {day}: {category} — {topic}" + (f" (search: {served})" if served else ""))
    which = which_for(day)
    try:
        slug = (script or cmd_script)(topic, **({"quick": True} if category in QUICK else {}))
    except Exception as e:                 # the writer's fact/review checks failed: no video today
        items.append({"date": day, "slug": "", "topic": topic, "category": category, "demand": served,
                      "state": "failed", "why": str(e)[:200]})
        save_daily(items[-60:])
        summary(f"## ✖ आज की सच समझो Short ({day})\n\n**{topic}**\n\nस्क्रिप्ट जाँच में फेल: {e}")
        return None
    items.append({"date": day, "slug": slug, "topic": topic, "category": category, "demand": served,
                  "which": which, "state": "approved"})
    save_daily(items[-60:])
    summary(f"## 🗓️ आज की सच समझो वीडियो ({day})\n\n**{topic}**\n\n"
            + (f"लोग खोज रहे हैं: {served}\n\n" if served else "")
            + ("Short + लंबी वीडियो" if which == "both" else "Short") + " अपने आप बन रही है।")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        open(out, "a").write(f"daily_slug={slug}\nwhich={which}\n")
    return slug, which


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
    except PartlyMade as e:
        summary(f"## ⚠ आधा बना\n\nजो बना वह प्रकाशित होगा; नहीं बना: {e}")
        print("PARTLY MADE:", e); sys.exit(3)
    except RuntimeError as e:
        summary(f"## ❌ रुक गया\n\n{e}")
        print("ERROR:", e); sys.exit(2)
