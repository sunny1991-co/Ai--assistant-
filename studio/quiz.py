"""Exam quiz channel: 4 daily Shorts (Top 30, a curious one, the news) + one long class, with the owner's approval
in between.

    python studio/quiz.py daily [YYYY-MM-DD]          → studio/quiz/<date>/quiz.json + review.md (state: pending)
    python studio/quiz.py approve|reject YYYY-MM-DD    → the owner's decision
    python studio/quiz.py make YYYY-MM-DD              → studio/quiz/<date>/out/: short-<subject>.mp4 (quick quizzes),
                                                          long-<subject>.mp4 (Sundays
                                                          long-marathon.mp4, the 1st long-ca-month.mp4), thumbnails,
                                                          youtube.txt (only after approval)

Owner (19 Dec): "MCQ phir ek min m answer, reasoning, math, gk, computer, current affairs; shorts or long dono;
ladies (Swara) voice, thumbnail". Agreed legal rules: the 2-source rule and the safety filter for news
(current_affairs.py), our own words only, sources in every description, AI voice disclosed, and nothing is made
before the owner approves the questions.
"""
import json
import os
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcq_bank  # noqa: E402

ROOT = os.environ.get("QUIZ_DIR", os.path.join(HERE, "quiz"))
CACHE = os.environ.get("QUIZ_CACHE", os.path.join(HERE, ".cache"))
PER_SUBJECT = 5          # the long video gets all of them
WEB_EXTRA = 15           # more questions of the same topic, only on the website (the videos link to them)
PER_SHORT = 3            # each Short: the first 3 of one subject (about a minute); fewer than this: no Short
SHORT_COUNT = {"ca": 5}  # owner (19 Dec): "ek Short mein 5 khabrein" (about 2 minutes, under the 3-minute limit)
ORDER = ("ca", "gk", "computer", "science", "math", "reasoning")
MONTHS = ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर")
AI_NOTE = ("यह वीडियो AI आवाज़ और कंप्यूटर से बने चित्रों से बनाया गया है। हर सवाल जाँचा गया है; "
           "फिर भी कोई गलती दिखे तो कमेंट में बताइए, हम सुधारेंगे।")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def summary(md):
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(md + "\n")


def ist_today():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()


def hindi_date(day):
    d = date.fromisoformat(day)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def folder(day):
    return os.path.join(ROOT, day)


def load(day):
    p = os.path.join(folder(day), "quiz.json")
    if not os.path.exists(p):
        raise SystemExit(f"No quiz for {day}: run 'quiz.py daily {day}' first")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def save(quiz):
    d = folder(quiz["date"])
    os.makedirs(d, exist_ok=True)
    write(os.path.join(d, "quiz.json"), json.dumps(quiz, ensure_ascii=False, indent=1) + "\n")
    write(os.path.join(d, "review.md"), review(quiz))
    export_bank()


# Owner (19 Dec): first strong study videos on YouTube, then a test system on the KaagazKit website from the same
# question bank. bank.json holds only the days the owner approved; the website copies it (never pending questions).
BANK_DAYS = 60


def export_bank():
    """studio/quiz/bank.json: the approved days, newest first — each day's topics with their lesson, and every
    question with its answer, the explanation or trick, and the news source."""
    import hashlib
    days = []
    for name in sorted(os.listdir(ROOT), reverse=True) if os.path.isdir(ROOT) else []:
        p = os.path.join(ROOT, name, "quiz.json")
        if not (re.match(r"\d{4}-\d\d-\d\d$", name) and os.path.exists(p)):
            continue
        with open(p, encoding="utf-8") as f:
            quiz = json.load(f)
        if quiz.get("state") not in ("approved", "made"):
            continue
        questions = []
        for sub in ORDER:
            for q in quiz.get("sets", {}).get(sub, []) + quiz.get("more", {}).get(sub, []):
                item = {"id": hashlib.sha1(f"{name}|{q['q']}".encode()).hexdigest()[:10], "s": sub, "q": q["q"],
                        "o": q["options"], "a": q["answer"], "e": q.get("explain", ""), "t": q.get("topic", "")}
                src = q.get("source") or {}
                if src.get("url", "").startswith("https://"):
                    item["src"] = {"name": src.get("name", ""), "url": src["url"]}
                if q.get("headline"):
                    item["h"] = q["headline"]
                questions.append(item)
        topics = {sub: {"name": t.get("name", ""), "lesson": t.get("lesson", []), "easy": t.get("easy", [])}
                  for sub, t in quiz.get("topics", {}).items() if sub in quiz.get("sets", {})}
        days.append({"date": name, "topics": topics, "questions": questions})
        if len(days) >= BANK_DAYS:
            break
    bank = {"version": 1, "subjects": {k: mcq_bank.SUBJECTS[k][0] for k in ORDER},
            "updated": days[0]["date"] if days else "", "days": days}
    os.makedirs(ROOT, exist_ok=True)
    write(os.path.join(ROOT, "bank.json"), json.dumps(bank, ensure_ascii=False, separators=(",", ":")) + "\n")
    return bank


def used_topics(day=None):
    """{subject: [(key, Hindi name, date)]}: every topic already made (any saved day but this one), so it never
    comes again. Current Affairs has no topic."""
    out = {}
    for name in sorted(os.listdir(ROOT)) if os.path.isdir(ROOT) else []:
        p = os.path.join(ROOT, name, "quiz.json")
        if name == day or not (re.match(r"\d{4}-\d\d-\d\d$", name) and os.path.exists(p)):
            continue
        with open(p, encoding="utf-8") as f:
            quiz = json.load(f)
        if quiz.get("state") == "rejected":           # a rejected day was never made: its topics stay new
            continue
        for sub, t in quiz.get("topics", {}).items():
            if t.get("name"):
                out.setdefault(sub, []).append((t.get("key") or t["name"], t["name"], name))
    return out


def used_questions(days=90, skip=None):
    """Questions already asked (so Gemini does not repeat them); the day being written again is not counted."""
    out = []
    if os.path.isdir(ROOT):
        for name in sorted(os.listdir(ROOT))[-days:]:
            p = os.path.join(ROOT, name, "quiz.json")
            if name == skip:
                continue
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    quiz = json.load(f)
                for qs in list(quiz.get("sets", {}).values()) + list(quiz.get("more", {}).values()):
                    out += [q["q"] for q in qs]
    return out


def gemini_keys():
    """The owner's own Gemini keys in order (22 Dec: "dusri key a gai hai to iska istemal karo")."""
    names = ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3")
    return [k for k in dict.fromkeys((os.environ.get(n) or "").strip() for n in names) if k]


def gemini():
    """Every key in turn: the next key only when one has used up its quota (all its models)."""
    import writer
    keys = gemini_keys()
    if not keys:
        return None

    def ask(prompt):
        last = None
        for key in keys:
            try:
                return writer.gemini_plain(prompt, key, models=writer.QUOTA_MODELS, next_model_on_quota=True)[0]
            except Exception as e:  # noqa: BLE001
                if not (writer._quota_error(e) or "quota" in str(e).lower() or "429" in str(e) or "503" in str(e)):
                    raise
                last = e
        raise last
    return ask


def build(day, ask=None, news=None):
    """All subjects for one day. A subject that fails (no key, no verified news, Gemini down) is left out with a
    note; Math and Reasoning never need the internet."""
    ask = ask if ask is not None else gemini()
    sets, notes = {}, []
    used = used_topics(day)
    topics = {}
    for sub in ("gk", "computer", "science", "math", "reasoning"):   # owner: a topic once made never comes again
        try:
            t = mcq_bank.fresh_topic(sub, day, used.get(sub, []), ask)
        except Exception as e:  # noqa: BLE001
            t, why = None, type(e).__name__
        else:
            why = "सारे टॉपिक हो चुके, नया टॉपिक नहीं मिला"
        if t:
            topics[sub] = t
        else:
            notes.append(f"{mcq_bank.SUBJECTS[sub][0]}: आज कोई नया टॉपिक नहीं ({why}), इस विषय की वीडियो आज नहीं।")
    lessons, more = {}, {}                                  # owner: first the topic's full knowledge, then MCQs
    for sub in [s for s in ("math", "reasoning") if s in topics]:   # one topic per video, its likely questions
        both = mcq_bank.computed(sub, PER_SUBJECT + WEB_EXTRA, day, topics[sub][1])
        sets[sub], more[sub] = both[:PER_SUBJECT], both[PER_SUBJECT:]
        lessons[sub] = mcq_bank.lesson_plus(None, topics[sub])
    if ask is None:
        notes.append("GEMINI_API_KEY नहीं मिली: करंट अफेयर्स, GK, कंप्यूटर और विज्ञान आज नहीं बने।")
    else:
        if news is None:
            try:
                import current_affairs
                news = current_affairs.today()
            except Exception as e:  # noqa: BLE001
                news = {"stories": [], "feeds": [f"✖ {type(e).__name__}"], "held": [], "searches": []}
        try:
            sets["ca"] = mcq_bank.current(news.get("stories", []), PER_SUBJECT, ask)
        except Exception as e:  # noqa: BLE001
            notes.append(f"करंट अफेयर्स नहीं बने: {type(e).__name__}")
        used = used_questions(skip=day)
        for sub in [s for s in ("gk", "computer", "science") if s in topics]:
            try:
                lessons[sub] = mcq_bank.lesson_plus(ask, topics[sub])
            except Exception as e:  # noqa: BLE001 — no lesson: the video only asks
                lessons[sub] = {"facts": [], "easy": [], "hook": None}
                notes.append(f"{mcq_bank.SUBJECTS[sub][0]}: टॉपिक की जानकारी नहीं बनी ({type(e).__name__}), सिर्फ़ सवाल होंगे।")
            try:
                sets[sub] = mcq_bank.written(sub, PER_SUBJECT, ask, used, topics[sub], lessons[sub]["facts"])
            except Exception as e:  # noqa: BLE001
                notes.append(f"{mcq_bank.SUBJECTS[sub][0]} नहीं बने: {type(e).__name__}")
                continue
            try:                                            # the website's extra questions on the same topic
                more[sub] = mcq_bank.written(sub, WEB_EXTRA, ask, list(used) + [q["q"] for q in sets[sub]],
                                             topics[sub], lessons[sub]["facts"])
            except Exception as e:  # noqa: BLE001
                notes.append(f"{mcq_bank.SUBJECTS[sub][0]}: वेबसाइट के और सवाल नहीं बने ({type(e).__name__})।")
    for sub, qs in list(sets.items()):
        if len(qs) < PER_SHORT:
            notes.append(f"{mcq_bank.SUBJECTS[sub][0]}: सिर्फ़ {len(qs)} सवाल जाँच में पास हुए, इसकी Short आज नहीं बनेगी।")
    news = news or {}
    return {"date": day, "state": "pending", "sets": {k: sets[k] for k in ORDER if k in sets}, "notes": notes,
            "topics": {k: {"name": v[0], "key": v[1], "image": v[2], "lesson": lessons[k]["facts"], "easy": lessons[k]["easy"],
                           "hook": lessons[k]["hook"], "intro": lessons[k].get("intro", "")} for k, v in topics.items() if k in sets and k in lessons},
            "more": {k: more[k] for k in ORDER if k in sets and more.get(k)},
            "news": {"feeds": news.get("feeds", []), "held_back": news.get("held", []),
                     "searches": news.get("searches", [])[:15]}}


def question_lines(qs):
    out = []
    for i, q in enumerate(qs, 1):
        out.append(f"{i}. **{q['q']}**")
        out.append("   " + "  ·  ".join(("✅ " if k == q["answer"] else "") + f"{mcq_bank.LETTERS[k]}) {o}"
                                      for k, o in enumerate(q["options"])))
        if q.get("explain"):
            out.append(f"   💡 {q['explain']}")
        if q.get("source"):
            out.append(f"   🔗 {q['source'].get('name', '')} {q['source'].get('url', '')}")
        if q.get("evidence"):
            out.append(f"   📄 स्रोत में: \"{q['evidence']}\"")
    return out


def review(quiz):
    """What the owner reads before approving: every question, the right answer, the reason and the source."""
    out = [f"# क्विज़ {hindi_date(quiz['date'])}  ·  स्थिति: {quiz['state']}", ""]
    for n in quiz.get("notes", []):
        out.append(f"- ⚠ {n}")
    for sub, qs in quiz["sets"].items():
        topic = quiz.get("topics", {}).get(sub, {}).get("name")
        out += ["", f"## {mcq_bank.SUBJECTS[sub][0]}" + (f": {topic}" if topic else "") + f" ({len(qs)})"]
        t = quiz.get("topics", {}).get(sub, {})
        taught, easy = t.get("lesson") or [], t.get("easy") or []
        if t.get("hook"):
            out += ["", f"**Short की शुरुआत (जिज्ञासा):** {t['hook']['q']}" + (f" → {t['hook']['a']}" if t["hook"]["a"] else "")]
        if taught:
            out += ["", "**पहले ये जानकारी (वीडियो में सवालों से पहले; Short में पहली 5, लंबी वीडियो में 8, वेबसाइट पर सब):**"]
            for k, f in enumerate(taught):
                out.append(f"- {f}" + (f"\n  ↳ आसान भाषा में: {easy[k]}" if k < len(easy) and easy[k] else ""))
            out.append("")
        out += question_lines(qs)
        extra = quiz.get("more", {}).get(sub) or []
        if extra:
            out += ["", f"**सिर्फ़ वेबसाइट के लिए इसी टॉपिक के {len(extra)} और सवाल:**"] + question_lines(extra)
    news = quiz.get("news", {})
    if news.get("held_back"):
        out += ["", "## सुरक्षा नियम से रोकी गई ख़बरें (इन पर सवाल नहीं बने)"]
        out += [f"- {x['title']} ({x['why']})" for x in news["held_back"][:15]]
    if news.get("searches"):
        out += ["", "## आज लोग क्या खोज रहे हैं", ", ".join(news["searches"])]
    if news.get("feeds"):
        out += ["", "## स्रोत (feeds)", "  ".join(news["feeds"])]
    return "\n".join(out) + "\n"


def cmd_daily(day=None, ask=None, news=None):
    day = day or ist_today()
    if os.path.exists(os.path.join(folder(day), "quiz.json")):
        old = load(day)
        # a day still waiting for approval that lost subjects (e.g. the Gemini key failed) is written again when the
        # run is started again, so fixing the key is enough; an approved or complete day is never touched
        missing = [k for k in ORDER if k not in old.get("sets", {})]
        if not missing:
            log(f"quiz {day}: already made")
            return None
        if old.get("state") in ("approved", "made"):
            # 21 Dec: the morning run lost four subjects to the Gemini limit and the day was already approved. Only the
            # missing subjects are made now; what was approved (and may be on YouTube) stays exactly as it was.
            new = build(day, ask, news)
            got = [k for k in missing if new["sets"].get(k)]
            if not got:
                log(f"quiz {day}: still without {', '.join(missing)}")
                return None
            for key in ("sets", "more", "topics"):
                old.setdefault(key, {}).update({k: v for k, v in new.get(key, {}).items() if k in got})
            if "ca" in got and new.get("news"):
                old["news"] = new["news"]
            old["notes"] = new.get("notes", []) + [f"{', '.join(mcq_bank.SUBJECTS[k][0] for k in got)}: सुबह Gemini की "
                                                   "सीमा के कारण नहीं बने थे, दोबारा बने।"]
            old["state"] = "approved"              # Quiz 2 makes the new subjects' videos
            save(old)
            log(f"quiz {day}: added {', '.join(got)} to the approved day")
            return old
        if old.get("state") != "pending":
            log(f"quiz {day}: {old.get('state')}")
            return None
        log(f"quiz {day}: pending without {', '.join(missing)}: writing it again")
    quiz = build(day, ask, news)
    save(quiz)
    count = sum(len(v) for v in quiz["sets"].values())
    log(f"quiz {day}: {count} questions in {len(quiz['sets'])} subjects, waiting for approval")
    summary(f"## 📝 आज के सवाल तैयार ({hindi_date(day)})\n\n**पढ़िए, फिर मंज़ूरी दीजिए:** Actions → "
            f"\"Quiz 2: approve and make\" → Run workflow → date `{day}` → approve.\n\n"
            f"कोई सवाल बदलना/हटाना हो तो पहले `studio/quiz/{day}/quiz.json` GitHub पर ✏️ से बदलें।\n\n---\n\n" + review(quiz))
    return quiz


def cmd_decide(day, state):
    quiz = load(day)
    quiz["state"] = state
    save(quiz)
    log(f"quiz {day}: {state}")


def shorts(quiz):
    return {sub: qs[:SHORT_COUNT.get(sub, PER_SHORT)] for sub, qs in quiz["sets"].items() if len(qs) >= PER_SHORT}


def long_order(quiz):
    """All questions, topic by topic (owner: a topic's likely questions together), the news first."""
    return [q for sub in ORDER for q in quiz["sets"].get(sub, [])]


def of_questions(name, n):
    """"साधारण ब्याज के 3 ज़रूरी सवाल", but "साधारण ब्याज का ज़रूरी सवाल" for one (22 Dec: "के 1 ज़रूरी सवाल")."""
    return f"{name} का ज़रूरी सवाल" if n == 1 else f"{name} के {n} ज़रूरी सवाल"


def topic_name(quiz, sub):
    return quiz.get("topics", {}).get(sub, {}).get("name", "")


# Owner (19 Dec): "jo bhi topic ho uske background photo aani chahiye original" — a real-looking photograph of the
# topic itself (the mountains for "पर्वत और पठार"), not a cartoon. Made by AI, so never a real person or a fake event.
PHOTO = ("Realistic high-resolution photograph, true-to-life, natural daylight, sharp focus, the subject large and "
         "clear in the centre, bright natural colours, simple uncluttered background, no cartoon, no illustration, "
         "no recognisable person, no text, no letters, no words, no logos, no flags, no maps, plain unbranded objects with "
         "blank labels, few objects, ")


def photo(prompt):
    """The topic's picture prompt as a real photograph ("3D render of snowy Himalaya peaks" → the peaks themselves)."""
    p = re.sub(r"^\s*(a\s+)?3D[- ]render(ed)? of\s+", "", prompt, flags=re.I)
    p = re.sub(r",?\s*\b(cartoon|animated)( style)?\b", "", p, flags=re.I).strip(" ,")
    return f"a real photograph of {p}"


def pictures(quiz, log_=log, make=None):
    """One clear 3D picture per topic and per news (Cloudflare, the studio's free picture quota). A picture that
    cannot be made (no key, daily limit) only means that video uses the plain background. Returns
    {prompt: jpg path}."""
    import media
    prompts = list(dict.fromkeys(q["image"] for qs in quiz["sets"].values() for q in qs if q.get("image")))
    art = os.path.join(ROOT, "art")              # kept between runs (Actions cache): a topic's picture is made once
    try:
        (make or media.make_images)(art, [{"image": photo(p)} for p in prompts], log_, style=PHOTO)
    except Exception as e:  # noqa: BLE001
        log_(f"pictures: stopped ({e}); videos without a picture use the plain background")
    found = {p: media.image_file(art, photo(p)) for p in prompts}
    return {p: f for p, f in found.items() if os.path.exists(f) and os.path.getsize(f) > 1000}


CLIPS_A_DAY = 5             # one moving opening per Short; the account's 300 free GPU seconds cover about 7
CLIP_MOTION = ". Real film, gentle natural movement in the scene, very slow camera push in, stable shapes, no text."


def moving_openings(jobs, log_=log, run=None):
    """23 Dec (owner: Exam Adda's own Hugging Face account): the photo behind each Short's first question moves.
    Adds q["clip"] to those questions. Clips are kept beside the photos (Actions cache), so one is made only once.
    Never raises: without a clip the photo keeps its slow zoom."""
    firsts = [qs[0] for _, kind, _, qs in jobs if kind == "short" and qs and qs[0].get("picture")]
    clip_of = lambda q: os.path.splitext(q["picture"])[0] + ".mp4"
    ready = lambda p: os.path.exists(p) and os.path.getsize(p) > 5000
    try:
        todo = {clip_of(q): q for q in firsts if not ready(clip_of(q))}
        if todo:
            import io
            import shutil
            import tempfile
            import time
            from PIL import Image, ImageOps
            import gpu_pool
            work, jobs_ = tempfile.mkdtemp(prefix="quizclip_"), []
            for k, q in enumerate(list(todo.values())[:CLIPS_A_DAY]):
                buf = io.BytesIO()
                ImageOps.fit(Image.open(q["picture"]).convert("RGB"), (480, 832), Image.LANCZOS).save(buf, "JPEG", quality=93)
                jobs_.append((f"q{k}", buf.getvalue(), photo(q["image"]) + CLIP_MOTION))
            (run or (lambda j, o, d: gpu_pool.run(j, o, d, found=gpu_pool.providers(size=(480, 832), only=("huggingface",)))))(
                jobs_, work, time.monotonic() + 15 * 60)
            for k, path in enumerate(list(todo)[:CLIPS_A_DAY]):
                if ready(os.path.join(work, f"q{k}.mp4")):
                    shutil.move(os.path.join(work, f"q{k}.mp4"), path)
    except Exception as e:  # noqa: BLE001
        log_(f"moving openings: stopped ({type(e).__name__})")
    for q in firsts:
        if ready(clip_of(q)):
            q["clip"] = clip_of(q)
    log_(f"moving openings: {sum(1 for q in firsts if q.get('clip'))} of {len(firsts)} Shorts")


# Our website, the same name as the channel (Exam Adda): every description links the mock test of these questions.
SITE_NAME = "Exam Adda"
# Our YouTube channel (owner, 20 Dec): the descriptions link it on their second line.
CHANNEL_URL = (os.environ.get("YOUTUBE_CHANNEL_URL") or "https://www.youtube.com/@examaddahindi").strip().rstrip("/")
MOCK_TEST_URL = "https://smartfile-tools.pages.dev/hi/tools/mock-test/"


# The words people search in English too (vidIQ, 20 Dec: the winning titles mix them with Hindi)
SEARCH = {"ca": "Current Affairs 2026", "gk": "GK Questions", "science": "Science GK Questions",
          "computer": "Computer GK Questions", "math": "Maths Tricks", "reasoning": "Reasoning Tricks",
          "mix": "GK Questions in Hindi"}
SEARCH_EN = {"ca": "Current Affairs", "gk": "GK", "science": "Science", "computer": "Computer", "math": "Maths",
             "reasoning": "Reasoning"}
TITLE_MAX = 100                     # YouTube's limit; a Short gets " #Shorts" added on upload


def fit_title(*parts, limit=TITLE_MAX):
    """The parts joined with " | ", the last ones dropped until the title fits."""
    parts = [p for p in parts if p]
    while len(parts) > 1 and len(" | ".join(parts)) > limit:
        parts.pop()
    title = " | ".join(parts)
    if len(title) > limit:                    # one long part: cut at a word, never in the middle of one
        cut = title[:limit + 1]
        stop = max(cut.rfind(":"), cut.rfind(","), cut.rfind("|"))
        title = (cut[:stop] if stop > limit // 2 else cut.rsplit(" ", 1)[0]).rstrip(" :,|–-")
    return title


def youtube_text(quiz, made):
    day = hindi_date(quiz["date"])
    blocks = []
    tags = "Current Affairs, GK, Quiz, MCQ, SSC, Railway, Bank, UPSC, करंट अफेयर्स, सामान्य ज्ञान, रीज़निंग, गणित, कंप्यूटर"
    for name, (sub, qs) in made.items():
        subject = mcq_bank.SUBJECTS[sub][0] if sub != "mix" else "करंट अफेयर्स, GK, कंप्यूटर, विज्ञान, गणित, रीज़निंग"
        thumb = thumb_name(name)
        topic = topic_name(quiz, sub)
        lesson = len(quiz.get("topics", {}).get(sub, {}).get("lesson") or [])
        headline = (qs[0].get("headline") or "").strip() if sub == "ca" and len(qs) == 1 else ""
        exam = qs[0].get("exam")
        if qs[0].get("rapid"):                             # Top 30: what the most-watched Shorts are called
            title = fit_title(f"Top {len(qs)} {SEARCH_EN[sub]} Questions 🔥 Part-{series_part(quiz.get('date'))}",
                              f"{subject} के {len(qs)} ज़रूरी सवाल",
                              "current affairs in hindi" if sub == "ca" else "gk in hindi", "SSC, Railway",
                              limit=TITLE_MAX - 9)
        elif qs[0].get("day_plan"):                        # the day's full class: its GK topic first
            lead = topic_name(quiz, "gk") or next((topic_name(quiz, k) for k in ORDER if topic_name(quiz, k)), "")
            if ":" in lead:                                # a state topic: "राज्य GK" sells (vidIQ: राज्य दर्शन)
                lead = f"{lead} (राज्य GK)"
            title = fit_title(f"{exam} से पहले Last Minute Revision 🔥" if exam else "",
                              f"{lead} 🔥 + आज के {qs[0]['day_plan'] - 1} और टॉपिक, {len(qs)} सवाल" if lead
                              else f"आज की पूरी तैयारी 🔥 {len(qs)} सवाल",
                              "GK Questions in Hindi", "SSC, Railway, Police", day)
        elif qs[0].get("month"):
            title = fit_title(f"{qs[0]['month']} Current Affairs 🔥 TOP {len(qs)} सवाल",
                              f"{exam} से पहले Last Minute Revision" if exam else "पूरे महीने का करंट अफेयर्स",
                              "SSC, Railway, Police")
        elif headline:                                     # one news story: its headline is the title
            title = fit_title(headline, "परीक्षा के लिए ज़रूरी ख़बर", day, limit=TITLE_MAX - 9)
        elif name.startswith("long-") and sub != "ca" and topic:
            # what wins in Hindi exam-prep long videos (vidIQ, 20 Dec): the topic first, 🔥, "ट्रिक"/"सेकंड" for
            # Maths and Reasoning, the exams named; no date, since a topic class stays useful for months
            if sub in ("math", "reasoning"):
                title = f"{topic} 🔥 सेकंडों में हल करने की ट्रिक + {len(qs)} ज़रूरी सवाल | SSC, Railway, Police"
            elif lesson:
                title = f"{topic} 🔥 पूरा टॉपिक आसान भाषा में + {len(qs)} ज़रूरी सवाल | SSC, Railway, Police"
            else:
                title = f"{of_questions(topic, len(qs))} 🔥 | {subject} | SSC, Railway, Police"
            if exam:                                       # an exam within days: say it first
                title = fit_title(f"{exam} से पहले Last Minute Revision 🔥", title.split(" | ")[0].replace(" 🔥", ""),
                                  "SSC, Railway, Police")
        elif qs[0].get("marathon"):
            title = f"इस हफ़्ते के {qs[0]['marathon']} टॉपिक एक वीडियो में 🔥 मैराथन रिवीजन | SSC, Railway, Police"
        elif sub == "mix":
            names = [t for t in (topic_name(quiz, k) for k in ORDER) if t]
            title = f"आज के {len(qs)} ज़रूरी सवाल | {', '.join(names[:3])} | {day}"
        elif sub == "ca":
            head = "आज की बड़ी ख़बर पर सवाल" if len(qs) == 1 else f"आज की {len(qs)} बड़ी ख़बरें, सवालों में"
            title = fit_title(head, f"Current Affairs Today", day)
        else:
            title = (f"{of_questions(topic, len(qs))} 🔥 | {subject} | SSC, Railway" if topic
                     else f"{of_questions(subject, len(qs))} | {day}")
        sources = []
        for q in qs:
            s = q.get("source") or {}
            if s.get("url") and s not in sources:
                sources.append(s)
        body = [f"===== {name} ({thumb}) =====", f"शीर्षक: {title}", "",
                f"📝 मुफ़्त मॉक टेस्ट: {MOCK_TEST_URL}"]
        if CHANNEL_URL:
            body.append(f"🔔 रोज़ नई वीडियो: {CHANNEL_URL}?sub_confirmation=1")
        body += ["",
                f"{subject} के {len(qs)} MCQ, SSC, Railway, Bank और राज्य परीक्षाओं की तैयारी के लिए। "
                "जवाब देने के लिए हर सवाल पर समय मिलेगा; अपना स्कोर कमेंट में लिखें।", "",
                "इस वीडियो के सवाल:"] + [f"{i}. {q['q']}" for i, q in enumerate(qs, 1)]
        if sources:
            body += ["", "ख़बरों के स्रोत:"] + [f"• {s.get('name', '')} {s.get('url', '')}" for s in sources]
        extra = sum(len(quiz.get("more", {}).get(k, [])) for k in ([sub] if sub != "mix" else ORDER))
        if qs[0].get("rapid") or qs[0].get("month"):
            extra = 0
        facts = sum(len(quiz.get("topics", {}).get(k, {}).get("lesson") or []) for k in ([sub] if sub != "mix" else ORDER))
        which = "इन टॉपिक" if sub == "mix" else "इस टॉपिक"
        if qs[0].get("marathon") or qs[0].get("rapid") or qs[0].get("month"):   # the website has all of them
            extra, facts = 0, 0
        site = (f"{which} की पूरी जानकारी ({facts} ज़रूरी बातें)" if facts else "")
        site += (", और " if site and extra else "") + (f"{which} के {extra} और सवाल" if extra else "")
        body += ["", (f"{site}, मुफ़्त मॉक टेस्ट में" if site else "इन्हीं सवालों का मुफ़्त मॉक टेस्ट")
                 + f" (टाइमर, नेगेटिव मार्किंग और गलतियां दोहराने के साथ), {SITE_NAME} वेबसाइट पर: {MOCK_TEST_URL}",
                 "", AI_NOTE, "", "#ExamAdda #CurrentAffairs #GK #Quiz #SSC #करंटअफेयर्स", "", f"टैग: {tags}"]
        if name.startswith("short"):
            hook = (quiz.get("topics", {}).get(sub, {}).get("hook") or {}).get("q") if sub != "ca" else None
            short_max = TITLE_MAX - 9
            if qs[0].get("rapid"):
                body.append(f"Short का शीर्षक: {title}")
            elif headline:
                body.append("Short का शीर्षक: " + fit_title(f"{headline}: इस पर सवाल, जवाब दो!", day, limit=short_max))
            elif hook and len(hook) <= 70:
                body.append("Short का शीर्षक: " + fit_title(hook, topic or subject, SEARCH.get(sub, ""), limit=short_max))
            else:
                body.append("Short का शीर्षक: " + fit_title(f"{(topic or subject)}: {len(qs)} सवाल, जवाब दो! 🔥",
                                                            SEARCH.get(sub, ""), day if sub == "ca" else "",
                                                            limit=short_max))
        body.append(f"पिन करने वाला कमेंट: 📝 पूरा मॉक टेस्ट: {MOCK_TEST_URL} 👉 आपके कितने जवाब सही हुए? कमेंट में स्कोर लिखिए!")
        blocks.append("\n".join(body))
    return "\n\n".join(blocks) + "\n"


# Owner (20 Dec), after a look at the channels that win (vidIQ): fewer, bigger videos. Per day 4 Shorts — a quick quiz
# (since 21 Dec about 8 questions in under a minute, see TOP30_MAX), one curious Short (subjects in turn), the 5-news
# Short and the day's top news — and ONE long class of 20–30 minutes with every topic (5-minute videos do not win).
CURIOUS = ("gk", "science", "computer", "math", "reasoning")      # the curious Short, one subject a day in turn
TOP30 = ("science", "gk", "computer", "ca")                      # the Top 30, one subject a day in turn
# 21 Dec, our numbers against theirs: the GK Shorts that win run 20-35 s and come as a numbered series
# ("... | Part-N"); our 3-minute Top 30 was swiped away. Now about 8 quick questions in under a minute.
CA_RAPID_MIN = 4                 # the news Short: today's stories only, at least 4
TOP30_MAX, TOP30_MIN = 12, 6     # 22 Dec, owner: "shorts mein jyada se jyada sawal, time 2-3 second"; the video
                                 # keeps as many as fit in a minute
SERIES_START = "2026-12-21"                                       # Part 1 of the quick-quiz series


def series_part(day):
    """The quick-quiz Short's part number: one a day from SERIES_START."""
    from datetime import date
    return max(1, (date.fromisoformat(day) - date.fromisoformat(SERIES_START)).days + 1) if day else 1


def turn(day, subjects, have):
    """The subject of the day, in turn (the next one with questions when that day's has none)."""
    from datetime import date
    k = date.fromisoformat(day).toordinal() if day else 0
    for i in range(len(subjects)):
        sub = subjects[(k + i) % len(subjects)]
        if sub in have:
            return sub
    return None


def saved_days(before=None, states=("approved", "made")):
    """The saved quizzes in these states, newest first (days before `before` only)."""
    out = []
    for name in sorted(os.listdir(ROOT), reverse=True) if os.path.isdir(ROOT) else []:
        p = os.path.join(ROOT, name, "quiz.json")
        if not re.match(r"\d{4}-\d\d-\d\d$", name) or not os.path.exists(p) or (before and name >= before):
            continue
        with open(p, encoding="utf-8") as f:
            q = json.load(f)
        if q.get("state") in states:
            out.append(q)
    return out


def top30(quiz):
    """The day's quick questions (TOP30_MAX, the "Top 30" Short) of the day's subject in turn."""
    have = [k for k in TOP30 if quiz["sets"].get(k)]
    sub = turn(quiz.get("date"), TOP30, have)
    return rapid_of(quiz, sub) if sub else []


FILLER = {"निम्नलिखित", "में", "से", "किस", "किसने", "कौन", "सा", "सी", "से", "के", "की", "का", "को", "है", "था", "थी", "थे",
          "किया", "गया", "जाता", "लिए", "इनमें", "एक", "और", "यह", "सामान्यतः", "सबसे", "उपयुक्त", "मुख्य", "रूप", "प्रयोग",
          "उपयोग", "होता", "क्या", "किसे", "कहा", "जिससे", "करना", "संभव", "हुआ", "बनाया", "उससे", "भरी", "इनमे"}


def _words(text):
    return {w for w in re.findall(r"[\w.]+", str(text).lower()) if w not in FILLER}


def repeats(q, kept):
    """24 Dec: "MS Word का एक्सटेंशन?" twice (.docx; .doc या .docx) and "इलेक्ट्रॉन की खोज किसने…" twice in one video.
    True when q asks what one of kept already asks: an answer in common and most of the question's words the same."""
    right = {a.strip() for a in re.split(r"\s+या\s+|,|/", re.sub(r"\s*\(.*?\)", "", str(q["options"][q["answer"]])).lower())}
    words = _words(q["q"])
    for k in kept:
        theirs = {a.strip() for a in re.split(r"\s+या\s+|,|/", re.sub(r"\s*\(.*?\)", "", str(k["options"][k["answer"]])).lower())}
        same = _words(k["q"])
        if right & theirs and words and same and len(words & same) / min(len(words), len(same)) >= .5:
            return True
    return False


def rapid_of(quiz, sub):
    """Quick questions of one subject for a Short: today's (the video's and the website's), then the newest earlier
    days', short answers first (each answer said in a second or two). [] with fewer than TOP30_MIN."""
    pool = quiz["sets"].get(sub, []) + quiz.get("more", {}).get(sub, [])
    # 22 Dec trial: older days' news showed under today's date on the card; the news Short keeps today's only
    if sub != "ca":
        for q in saved_days(before=quiz.get("date")):
            pool += q.get("sets", {}).get(sub, []) + q.get("more", {}).get(sub, [])
    seen, out = set(), []
    for q in sorted(pool, key=lambda q: len(q["options"][q["answer"]]) > 25):      # stable: newest first otherwise
        if len(q.get("options", [])) != 4:
            continue
        # 24 Dec: an older day's question (made before the script check) brought a Thai letter into the Short
        if any(mcq_bank.FOREIGN_SCRIPT.search(str(t)) for t in [q["q"], q.get("explain", ""), *q["options"]]) \
                or mcq_bank.gives_away(q["q"], str(q["options"][q["answer"]])):
            continue
        # 22 Dec trial: "CAT को क्या लिखा जाएगा?" twice, both FDW; one question per answer and per asked word
        asked = q["q"].rsplit(" तो ", 1)[-1].strip() if " तो " in q["q"] else q["q"]
        # 23 Dec: "मैग्नीशियम" and "मैग्नीशियम (Magnesium)" were the same question twice
        right = re.sub(r"\s*\(.*?\)", "", str(q["options"][q["answer"]])).strip().lower()
        marks = {("q", q["q"]), ("a", right), ("asked", asked)}
        if marks & seen or repeats(q, out):
            continue
        seen |= marks
        out.append(dict(q, subject=sub))
    out = out[:TOP30_MAX]
    if len(out) < (CA_RAPID_MIN if sub == "ca" else TOP30_MIN):
        return []
    for q in out:
        q.pop("lesson", None), q.pop("hook", None), q.pop("easy", None), q.pop("intro", None)
    out[0]["rapid"] = True
    return out


def exam_soon(day):
    """The exam whose dates start within 7 days (or are running), from studio/quiz/exams.json, which the owner keeps
    from the official notices — never guessed: e.g. [{"name": "RRB NTPC", "from": "2027-01-10", "to": "2027-01-20"}]."""
    from datetime import date, timedelta
    p = os.path.join(ROOT, "exams.json")
    if not day or not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as f:
        exams = json.load(f)
    d = date.fromisoformat(day)
    for e in exams if isinstance(exams, list) else []:
        try:
            start, end = date.fromisoformat(e["from"]), date.fromisoformat(e.get("to") or e["from"])
        except (KeyError, ValueError, TypeError):
            continue
        if start - timedelta(days=7) <= d <= end and e.get("name"):
            return str(e["name"]).strip()
    return ""


def day_plan(quiz):
    """The day's one long class: the news first, then every topic (its whole lesson, then its questions)."""
    out = [dict(q) for sub in ORDER for q in quiz["sets"].get(sub, [])]
    if len(out) < PER_SHORT:
        return []
    out[0]["day_plan"] = len({q["subject"] for q in out})
    exam = exam_soon(quiz.get("date"))
    if exam:
        out[0]["exam"] = exam
    return out


CLASS_MIN = 8             # 24 Dec: a class of 5 questions was 5.5 minutes; the winners' classes run 6 to 15
CLASS_MAX = 15            # the topic class: its video questions, then the website's, up to 15
UPLOADS_A_DAY = 5         # Exam Adda's own Google project: 10,000 quota units, about 1,700 an upload
CLASSES_A_DAY = 2         # owner (20 Dec): "suru m din m 2 ya 3 topics pr videos bnao"; two leave room for the
                          # Top 30 Short, the format that brings small channels the most views (API check, 20 Dec)


def topic_classes(quiz, k=None):
    """Owner (20 Dec): "ek ek alag topic bnao, ek sath nahi ... phele pure topic k baare m puri jankari do, uske baad
    swal jwab". Each long video is ONE topic: the whole lesson first, then its questions. Up to CLASSES_A_DAY of them,
    the subjects in turn (the first is the curious Short's, which gives its main lines). [(subject, questions)]."""
    # 24 Dec: a "long" reasoning class of 1 question was 85 seconds; a class needs CLASS_MIN questions
    have = [sub for sub in CURIOUS if quiz.get("topics", {}).get(sub, {}).get("lesson")
            and len(quiz["sets"].get(sub, []) + quiz.get("more", {}).get(sub, [])) >= CLASS_MIN]
    first = turn(quiz.get("date"), CURIOUS, have)
    if not first:
        return []
    i = CURIOUS.index(first)
    order = [s for s in CURIOUS[i:] + CURIOUS[:i] if s in have]
    return [topic_class(quiz, sub) for sub in order[:CLASSES_A_DAY if k is None else k]]


def topic_class(quiz, sub=None):
    """One topic's class: (subject, its questions, up to CLASS_MAX); the day's first one without a subject."""
    if sub is None:
        got = topic_classes(quiz, 1)
        return got[0] if got else (None, [])
    qs = [dict(q) for q in quiz["sets"][sub]]
    seen = {q["q"] for q in qs}
    for q in quiz.get("more", {}).get(sub, []):
        if q["q"] not in seen and not repeats(q, qs):
            qs.append(dict(q))
    left, qs = qs[CLASS_MAX:], qs[:CLASS_MAX]
    # 24 Dec, our classes beside the winners (Jic Study, Kundan Classes, AB Theory): they end on one question left
    # unsolved, "comment में बताओ". The class ends on a question it did not solve: the first one left over
    homework = next((q for q in left + quiz["sets"].get(sub, []) if q["q"] not in {x["q"] for x in qs}
                     and not repeats(q, qs)), None)
    if homework is None and len(qs) > CLASS_MIN:     # none left over: the class keeps one question for it
        homework = qs.pop()
    if qs and homework:
        qs[-1]["homework"] = dict(homework)
    exam = exam_soon(quiz.get("date"))
    if exam:
        qs[0]["exam"] = exam
    return sub, qs


MONTH_MAX, MONTH_MIN = 100, 20


def month_ca(day):
    """On the 1st: last month's news in one long revision video (what wins: "पिछले महीने का करंट अफेयर्स, TOP 100"),
    the approved days' news questions, oldest first, at most 100. [] on other days or with fewer than 20."""
    from datetime import date, timedelta
    d = date.fromisoformat(day)
    if d.day != 1:
        return []
    last = d - timedelta(days=1)
    prefix = last.isoformat()[:8]
    out = []
    for q in reversed(saved_days(before=day)):
        if q.get("date", "").startswith(prefix):
            out += [dict(x) for x in q.get("sets", {}).get("ca", []) + q.get("more", {}).get("ca", [])]
    out = out[:MONTH_MAX]
    if len(out) < MONTH_MIN:
        return []
    out[0]["month"] = f"{MONTHS[last.month - 1]} {last.year}"
    exam = exam_soon(day)
    if exam:
        out[0]["exam"] = exam
    return out


def video_jobs(quiz):
    """The day's videos (owner, 20 Dec): the Top 30 Short, one curious Short, the 5-news Short, the top news Short,
    up to three one-topic long classes (the first is the curious Short's topic; no Top 30 then); on Sundays the week's marathon, on the 1st last month's news."""
    jobs = []
    classes = topic_classes(quiz)
    # 22 Dec, owner: "shorts video mein bhi jyada se jyada sawal rakho ... time kam 2 3 second ka hi aur sawal jyada".
    # Every Short is a quick quiz like our Top 8 (52 s, 8 questions, our best video): the class's subject first,
    # then the news, then the day's turn; as many Shorts as the 5 uploads a day leave room for.
    room = max(2, UPLOADS_A_DAY - len(classes))
    order = [classes[0][0]] if classes else []
    order += ["ca"] + [s_ for s_ in TOP30 + CURIOUS if s_ != "ca"]
    for sub in dict.fromkeys(order):
        if len([j for j in jobs if j[1] == "short"]) >= room:
            break
        qs = rapid_of(quiz, sub) if quiz["sets"].get(sub) else []
        if qs:
            jobs.append((f"short-{sub}.mp4", "short", sub, qs))
    for class_sub, lesson_qs in classes:
        jobs.append((f"long-{class_sub}.mp4", "long", class_sub, lesson_qs))
    week = marathon(quiz["date"]) if quiz.get("date") else []
    if week:
        jobs.append(("long-marathon.mp4", "long", "mix", week))
    month = month_ca(quiz["date"]) if quiz.get("date") else []
    if month:
        jobs.append(("long-ca-month.mp4", "long", "ca", month))
    return jobs


MARATHON_FACTS, MARATHON_QUESTIONS = 5, 2


def marathon(day):
    """Owner (20 Dec): every Sunday one long revision video of the week's topics (what wins in Hindi exam prep:
    "मैराथन", "one shot"). Subject by subject, each topic of the last 7 approved days: its first 5 facts, then 2 of
    its questions. Empty on other days, or with fewer than 3 topics."""
    from datetime import date, timedelta
    d = date.fromisoformat(day)
    if d.weekday() != 6:
        return []
    days = []
    for k in range(6, -1, -1):
        p = os.path.join(ROOT, (d - timedelta(days=k)).isoformat(), "quiz.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                q = json.load(f)
            if q.get("state") in ("approved", "made"):
                days.append(q)
    out = []
    for sub in ORDER:
        if sub == "ca":                            # the news has its own daily long video
            continue
        for q in days:
            qs = [dict(x) for x in q.get("sets", {}).get(sub, [])[:MARATHON_QUESTIONS]]
            t = q.get("topics", {}).get(sub, {})
            if qs and t.get("lesson"):
                qs[0]["lesson"] = t["lesson"][:MARATHON_FACTS]
                qs[0]["easy"] = (t.get("easy") or [])[:MARATHON_FACTS]
            out += qs
    k = len({(q["subject"], q.get("topic")) for q in out})
    if k < 3:
        return []
    out[0]["marathon"] = k
    return out


def special_label(qs):
    q = qs[0]
    return ("हफ़्ते का मैराथन रिवीजन" if q.get("marathon") else "आज की पूरी तैयारी" if q.get("day_plan")
            else f"{q['month']} करंट अफेयर्स" if q.get("month") else "")


def thumb_name(video):
    """short-math.mp4 → thumbnail-math.jpg, short-ca-2.mp4 → thumbnail-ca-2.jpg, long-gk.mp4 → thumbnail-long-gk.jpg."""
    return "thumbnail-" + video[:-4].replace("short-", "", 1) + ".jpg"


def cmd_make(day, voices=None, log_=log, make_images=None):
    import quiz_video
    quiz = load(day)
    if quiz["state"] not in ("approved", "made"):
        raise SystemExit(f"quiz {day} is '{quiz['state']}': approve it first")
    out = os.path.join(folder(day), "out")
    os.makedirs(out, exist_ok=True)
    when = hindi_date(day)
    made, failed, checks = {}, {}, {}
    import copy
    shown = copy.deepcopy(quiz)                   # pictures are attached only for drawing, never saved
    found = pictures(shown, log_, make_images)
    for sub, qs in shown["sets"].items():
        for q in qs:
            if found.get(q.get("image")):
                q["picture"] = found[q["image"]]
        t = shown.get("topics", {}).get(sub, {})
        taught = t.get("lesson") or []
        if qs and taught and sub != "ca":
            qs[0]["lesson"] = taught                # taught before the topic's first question
            qs[0]["easy"] = t.get("easy") or []     # the long video explains each fact the easy way
            qs[0]["intro"] = t.get("intro") or ""   # and first says what the topic is
        if qs and t.get("hook") and sub != "ca":
            qs[0]["hook"] = t["hook"]               # a Short opens with a curious question
    today = video_jobs(shown)
    moving_openings(today, log_)
    for name, kind, sub, qs in today:
        try:
            label = special_label(qs)
            if qs[0].get("marathon") or qs[0].get("month"):   # older days' pictures (kept in the art cache)
                found_old = pictures({"sets": {"old": qs}}, log_, make_images)
                for q in qs:
                    q["picture"] = found_old.get(q.get("image"))
            if sub != "ca":                     # every question of a topic shows the topic's photo (21 Dec: the
                pics = {q.get("topic"): q["picture"] for q in qs if q.get("picture")}   # extra ones had none)
                for q in qs:
                    if not q.get("picture") and pics.get(q.get("topic")):
                        q["picture"] = pics[q["topic"]]
            quiz_video.LAST.clear()
            quiz_video.make(kind, qs, os.path.join(out, name), CACHE, when, voices=voices, log=log_, seed=f"{day}-{name}")
            checks[name] = quiz_video.LAST.get("qa") or []
            qs = quiz_video.LAST.get("questions") or qs     # a Short cut to 3 minutes lists only what it shows
            picture = next((q["picture"] for q in qs if q.get("picture")), None)
            if label and picture:
                quiz_video.topic_thumbnail(os.path.join(out, thumb_name(name)), "ca" if qs[0].get("month") else "gk",
                                           len(qs), when, label, picture)
            else:                                   # Top 30: the big "30 सवाल" thumbnail with a sample question
                quiz_video.thumbnail(os.path.join(out, thumb_name(name)), sub, len(qs), when, qs[0],
                                     None if qs[0].get("rapid") else qs[0].get("topic"), qs[0].get("picture"))
            made[name] = (sub, qs)
        except Exception as e:  # noqa: BLE001 — one failed video never costs the others
            failed[name] = f"{type(e).__name__}: {e}"[:300]
            log_(f"{name}: failed ({failed[name]})")
    if not made:
        report_checks(day, made, failed, checks)
        raise RuntimeError("; ".join(f"{k}: {v}" for k, v in failed.items()) or "nothing to make")
    write(os.path.join(out, "youtube.txt"), youtube_text(quiz, made))
    quiz["state"] = "made"
    save(quiz)
    report_checks(day, made, failed, checks)        # after save(): save() writes review.md afresh
    log_(f"quiz {day}: made {', '.join(made)}" + (f"; failed {', '.join(failed)}" if failed else ""))
    return made, failed


def report_checks(day, made, failed, checks):
    """Each video's check (voice, photo, signs on screen) at the end of the day's review.md, which the daily report
    reads; the sound and picture checks of final_check.py follow before the release."""
    rows = [f"- ✔ {n}" if not checks.get(n) else f"- ⚠ {n}: " + "; ".join(checks[n]) for n in made]
    rows += [f"- ✖ {n}: नहीं बनी, अपलोड नहीं होगी ({why})" for n, why in failed.items()]
    if not rows:
        return
    path = os.path.join(folder(day), "review.md")
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n\n## वीडियो की जाँच (आवाज़, फ़ोटो, स्क्रीन के निशान)\n\n" + "\n".join(rows) + "\n")


def cmd_preview(day, out, make_images=None, log_=log, extra=None):
    """Owner: "Cloudflare se image bna do" — the day's topic photos made now (no Gemini, no approval needed), with
    sample frames: the topic's title card, its photo card and, for Maths and Reasoning, the first lesson card."""
    import quiz_video
    day = day or ist_today()
    os.makedirs(out, exist_ok=True)
    topics = {sub: mcq_bank.topic_of_day(sub, day) for sub in ("gk", "computer", "science", "math", "reasoning")}
    jobs = list(topics.items())
    for want in [w.strip() for w in re.split(r"[,،]", extra or "") if w.strip()]:     # topics asked for by name
        hits = [(sub, t) for sub, ts in mcq_bank.SYLLABUS.items() for t in ts if want in t[0]]
        hits += [(("math" if k.startswith("m_") else "reasoning"), (v[0], k, v[1]))
                 for k, v in mcq_bank.COMPUTED_TOPICS.items() if want in v[0]]
        jobs += hits[:1] or []
        if not hits:
            log_(f"no topic named {want}")
    found = pictures({"sets": {f"{sub}{i}": [{"image": t[2]}] for i, (sub, t) in enumerate(jobs)}}, log_, make_images)
    made = []
    for i, (sub, (name, key, image)) in enumerate(jobs):
        tag = sub if i < len(topics) else f"{sub}-{i}"
        pic = found.get(image)
        if not pic:
            log_(f"{sub}: no photo for {name}")
            continue
        import shutil
        shutil.copy(pic, os.path.join(out, f"photo-{tag}.jpg"))
        q = {"subject": sub, "topic": name, "picture": pic, "q": "", "options": ["", "", "", ""], "answer": 0}
        quiz_video.title_card("short", sub, PER_SUBJECT, hindi_date(day), topic=name, picture=pic).save(
            os.path.join(out, f"title-{tag}.jpg"), quality=90)
        quiz_video.picture_card("long", q, 1, PER_SUBJECT).save(os.path.join(out, f"photo-card-{tag}.jpg"), quality=90)
        facts = mcq_bank.lesson(None, (name, key, image)) if key in mcq_bank.COMPUTED_LESSONS else []
        if facts:
            quiz_video.lesson_frame("short", q, facts[0], 1, len(facts)).save(
                os.path.join(out, f"lesson-{tag}.jpg"), quality=90)
        made.append(f"{mcq_bank.SUBJECTS[sub][0]}: {name}")
    write(os.path.join(out, "topics.txt"), f"{day}\n" + "\n".join(made) + "\n")
    log_(f"preview {day}: {len(made)} topic photos")
    return made


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd == "daily":
        cmd_daily(arg)
    elif cmd in ("approve", "reject") and arg:
        cmd_decide(arg, "approved" if cmd == "approve" else "rejected")
    elif cmd == "preview":
        if not cmd_preview(arg, sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "preview"),
                           extra=os.environ.get("QUIZ_TOPICS")):
            sys.exit("no photo could be made (Cloudflare key or daily limit)")
    elif cmd == "make" and arg:
        _, failed = cmd_make(arg)
        if failed:
            summary("## ⚠ कुछ वीडियो नहीं बनीं\n\n" + "\n".join(f"- {k}: {v}" for k, v in failed.items()))
    else:
        print(__doc__)
        sys.exit(1)
