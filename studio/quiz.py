"""Exam quiz channel: daily MCQ Shorts per subject + one long MCQ video, with the owner's approval in between.

    python studio/quiz.py daily [YYYY-MM-DD]          → studio/quiz/<date>/quiz.json + review.md (state: pending)
    python studio/quiz.py approve|reject YYYY-MM-DD    → the owner's decision
    python studio/quiz.py make YYYY-MM-DD              → studio/quiz/<date>/out/: short-<subject>.mp4, long.mp4,
                                                          thumbnails, youtube.txt (only after approval)

Owner (19 Dec): "MCQ phir ek min m answer, reasoning, math, gk, computer, current affairs; shorts or long dono;
ladies (Swara) voice, thumbnail". Agreed legal rules: the 2-source rule and the safety filter for news
(current_affairs.py), our own words only, sources in every description, AI voice disclosed, and nothing is made
before the owner approves the questions.
"""
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcq_bank  # noqa: E402

ROOT = os.environ.get("QUIZ_DIR", os.path.join(HERE, "quiz"))
CACHE = os.environ.get("QUIZ_CACHE", os.path.join(HERE, ".cache"))
PER_SUBJECT = 5          # the long video gets all of them
PER_SHORT = 3            # each Short: the first 3 of one subject (about a minute); fewer than this: no Short
SHORT_COUNT = {"ca": 5}  # owner (19 Dec): "ek Short mein 5 khabrein" (about 2 minutes, under the 3-minute limit)
ORDER = ("ca", "gk", "computer", "science", "math", "reasoning")
MONTHS = ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर")
AI_NOTE = ("यह वीडियो AI आवाज़ (Microsoft Swara) और कंप्यूटर से बने चित्रों से बनाया गया है। हर सवाल जाँचा गया है; "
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


def used_questions(days=90):
    """Questions already asked (so Gemini does not repeat them)."""
    out = []
    if os.path.isdir(ROOT):
        for name in sorted(os.listdir(ROOT))[-days:]:
            p = os.path.join(ROOT, name, "quiz.json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    sets = json.load(f).get("sets", {})
                for qs in sets.values():
                    out += [q["q"] for q in qs]
    return out


def gemini():
    import writer
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return None
    return lambda prompt: writer.gemini_plain(prompt, key)[0]


def build(day, ask=None, news=None):
    """All subjects for one day. A subject that fails (no key, no verified news, Gemini down) is left out with a
    note; Math and Reasoning never need the internet."""
    ask = ask if ask is not None else gemini()
    sets, notes = {}, []
    for sub in ("math", "reasoning"):
        sets[sub] = mcq_bank.computed(sub, PER_SUBJECT, day)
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
        used = used_questions()
        for sub in ("gk", "computer", "science"):
            try:
                sets[sub] = mcq_bank.written(sub, PER_SUBJECT, ask, used)
            except Exception as e:  # noqa: BLE001
                notes.append(f"{mcq_bank.SUBJECTS[sub][0]} नहीं बने: {type(e).__name__}")
    for sub, qs in list(sets.items()):
        if len(qs) < PER_SHORT:
            notes.append(f"{mcq_bank.SUBJECTS[sub][0]}: सिर्फ़ {len(qs)} सवाल जाँच में पास हुए, इसकी Short आज नहीं बनेगी।")
    news = news or {}
    return {"date": day, "state": "pending", "sets": {k: sets[k] for k in ORDER if k in sets}, "notes": notes,
            "news": {"feeds": news.get("feeds", []), "held_back": news.get("held", []),
                     "searches": news.get("searches", [])[:15]}}


def review(quiz):
    """What the owner reads before approving: every question, the right answer, the reason and the source."""
    out = [f"# क्विज़ {hindi_date(quiz['date'])}  ·  स्थिति: {quiz['state']}", ""]
    for n in quiz.get("notes", []):
        out.append(f"- ⚠ {n}")
    for sub, qs in quiz["sets"].items():
        out += ["", f"## {mcq_bank.SUBJECTS[sub][0]} ({len(qs)})"]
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
        log(f"quiz {day}: already made")
        return None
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
    """All questions, subjects taking turns, so the long video never has ten math questions in a row."""
    sets = [list(qs) for qs in quiz["sets"].values() if qs]
    out = []
    while any(sets):
        for qs in sets:
            if qs:
                out.append(qs.pop(0))
    return out


def youtube_text(quiz, made):
    day = hindi_date(quiz["date"])
    blocks = []
    tags = "Current Affairs, GK, Quiz, MCQ, SSC, Railway, Bank, UPSC, करंट अफेयर्स, सामान्य ज्ञान, रीज़निंग, गणित, कंप्यूटर"
    for name, (sub, qs) in made.items():
        subject = mcq_bank.SUBJECTS[sub][0] if sub != "mix" else "करंट अफेयर्स, GK, कंप्यूटर, विज्ञान, गणित, रीज़निंग"
        thumb = "thumbnail.jpg" if sub == "mix" else f"thumbnail-{sub}.jpg"
        if sub == "mix":
            title = f"आज के {len(qs)} ज़रूरी सवाल | {day} | Current Affairs, GK, Reasoning, Maths Quiz"
        else:
            title = f"{subject} के {len(qs)} सवाल | {day}"
        sources = []
        for q in qs:
            s = q.get("source") or {}
            if s.get("url") and s not in sources:
                sources.append(s)
        body = [f"===== {name} ({thumb}) =====", f"शीर्षक: {title}", "",
                f"{subject} के {len(qs)} MCQ, SSC, Railway, Bank और राज्य परीक्षाओं की तैयारी के लिए। "
                "जवाब देने के लिए हर सवाल पर समय मिलेगा; अपना स्कोर कमेंट में लिखें।", "",
                "इस वीडियो के सवाल:"] + [f"{i}. {q['q']}" for i, q in enumerate(qs, 1)]
        if sources:
            body += ["", "ख़बरों के स्रोत:"] + [f"• {s.get('name', '')} {s.get('url', '')}" for s in sources]
        body += ["", AI_NOTE, "", "#CurrentAffairs #GK #Quiz #SSC #करंटअफेयर्स", "", f"टैग: {tags}"]
        if sub != "mix":
            body.append(f"Short का शीर्षक: {subject} के {len(qs)} सवाल, जवाब दो! | {day}")
        body.append("पिन करने वाला कमेंट: आपके कितने जवाब सही हुए? 👇 कमेंट में स्कोर लिखिए!")
        blocks.append("\n".join(body))
    return "\n\n".join(blocks) + "\n"


def cmd_make(day, voices=None, log_=log):
    import quiz_video
    quiz = load(day)
    if quiz["state"] not in ("approved", "made"):
        raise SystemExit(f"quiz {day} is '{quiz['state']}': approve it first")
    out = os.path.join(folder(day), "out")
    os.makedirs(out, exist_ok=True)
    when = hindi_date(day)
    made, failed = {}, {}
    jobs = [(f"short-{sub}.mp4", "short", sub, qs) for sub, qs in shorts(quiz).items()]
    everything = long_order(quiz)
    if len(everything) >= 6:
        jobs.append(("long.mp4", "long", "mix", everything))
    for name, kind, sub, qs in jobs:
        try:
            quiz_video.make(kind, qs, os.path.join(out, name), CACHE, when, voices=voices, log=log_, seed=f"{day}-{name}")
            thumb = "thumbnail.jpg" if sub == "mix" else f"thumbnail-{sub}.jpg"
            quiz_video.thumbnail(os.path.join(out, thumb), sub, len(qs), when, qs[0])
            made[name] = (sub, qs)
        except Exception as e:  # noqa: BLE001 — one failed video never costs the others
            failed[name] = f"{type(e).__name__}: {e}"[:300]
            log_(f"{name}: failed ({failed[name]})")
    if not made:
        raise RuntimeError("; ".join(f"{k}: {v}" for k, v in failed.items()) or "nothing to make")
    write(os.path.join(out, "youtube.txt"), youtube_text(quiz, made))
    quiz["state"] = "made"
    save(quiz)
    log_(f"quiz {day}: made {', '.join(made)}" + (f"; failed {', '.join(failed)}" if failed else ""))
    return made, failed


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd == "daily":
        cmd_daily(arg)
    elif cmd in ("approve", "reject") and arg:
        cmd_decide(arg, "approved" if cmd == "approve" else "rejected")
    elif cmd == "make" and arg:
        _, failed = cmd_make(arg)
        if failed:
            summary("## ⚠ कुछ वीडियो नहीं बनीं\n\n" + "\n".join(f"- {k}: {v}" for k, v in failed.items()))
    else:
        print(__doc__)
        sys.exit(1)
