"""MCQs for the exam quiz channel: Current Affairs, GK, Computer, Science, Math and Reasoning.

Owner (19 Dec): "MCQ phir ek min m answer: reasoning, math or gk", "current affairs, gk, computer, etc".
A wrong answer on an exam channel costs its trust, so every question is checked before it can go out:
  • Math and Reasoning are made by code from numbers chosen at random, so the answer is computed, never guessed;
  • GK, Computer and Science are written by Gemini, then answered again by Gemini without the key ("blind check"):
    a question whose two answers differ is dropped;
  • Current Affairs questions come only from today's verified stories (current_affairs.py), and Gemini must quote
    the sentence of the source that holds the answer: the quote has to be really there, or the question is dropped.

A question: {"subject", "q", "options": [4], "answer": 0-3, "explain", "source": {"name", "url"} (CA only)}.
"""
import json
import os
import random
import re

SUBJECTS = {           # key: (Hindi name, colour of its chip and thumbnail)
    "ca": ("करंट अफेयर्स", (230, 57, 70)),
    "gk": ("सामान्य ज्ञान", (244, 162, 37)),
    "computer": ("कंप्यूटर", (46, 134, 222)),
    "science": ("विज्ञान", (39, 174, 96)),
    "math": ("गणित", (142, 68, 173)),
    "reasoning": ("रीज़निंग", (22, 160, 133)),
    "mix": ("सभी विषय", (230, 100, 20)),        # the long video: every subject
}
LETTERS = "ABCD"


def _mcq(rng, subject, q, answer, wrong, explain):
    """Shuffle the right answer among three different wrong ones."""
    answer = str(answer)
    wrong = [str(w) for w in dict.fromkeys(wrong) if str(w) != answer][:3]
    if len(wrong) < 3:
        raise ValueError("not enough different wrong options")
    options = wrong + [answer]
    rng.shuffle(options)
    return {"subject": subject, "q": q, "options": options, "answer": options.index(answer), "explain": explain}


def _near(rng, n, spread):
    """Three believable wrong numbers around n."""
    out = set()
    while len(out) < 3:
        d = rng.choice([-1, 1]) * rng.randint(1, spread)
        if n + d > 0 and n + d != n:
            out.add(n + d)
    return sorted(out)


# ---------------- Math: the answer is computed ----------------
def m_percent(rng):
    p = rng.choice([5, 10, 12, 15, 20, 25, 30, 40, 75])
    n = rng.randrange(20, 200) * (100 // __import__("math").gcd(p, 100))
    a = n * p // 100
    return _mcq(rng, "math", f"{n} का {p}% कितना होगा?", a, _near(rng, a, max(3, a // 5)),
                f"{n} × {p} ÷ 100 = {a}")


def m_profit(rng):
    cp = rng.randrange(2, 40) * 100
    p = rng.choice([10, 20, 25, 30, 40, 50])
    sp = cp + cp * p // 100
    return _mcq(rng, "math", f"एक वस्तु {cp} रुपये में खरीदी गई और {p}% लाभ पर बेची गई। विक्रय मूल्य कितना है?",
                sp, [cp - cp * p // 100, cp + p, sp + cp * 5 // 100], f"लाभ = {cp} का {p}% = {sp - cp}; विक्रय मूल्य = {cp} + {sp - cp} = {sp}")


def m_interest(rng):
    pr = rng.randrange(2, 40) * 500
    r = rng.choice([4, 5, 6, 8, 10, 12])
    t = rng.choice([2, 3, 4, 5])
    si = pr * r * t // 100
    return _mcq(rng, "math", f"{pr} रुपये पर {r}% वार्षिक दर से {t} वर्ष का साधारण ब्याज कितना होगा?", si,
                [pr * r // 100, si + pr * r // 100, si - pr * r // 100 if t > 2 else si * 2],
                f"साधारण ब्याज = मूलधन × दर × समय ÷ 100 = {pr} × {r} × {t} ÷ 100 = {si}")


def m_average(rng):
    k = rng.choice([4, 5])
    avg = rng.randrange(12, 90)
    nums = [avg + d for d in rng.sample(range(-10, 11), k - 1)]
    nums.append(avg * k - sum(nums))
    if min(nums) <= 0:
        return m_percent(rng)
    return _mcq(rng, "math", f"{', '.join(map(str, nums))} का औसत क्या है?", avg, _near(rng, avg, 4),
                f"योग = {sum(nums)}; औसत = {sum(nums)} ÷ {k} = {avg}")


def m_train(rng):
    v = rng.choice([36, 54, 72, 90, 108])        # km/h, a multiple of 18: whole metres per second
    ms = v * 5 // 18
    t = rng.randrange(6, 25)
    length = ms * t
    return _mcq(rng, "math", f"{length} मीटर लंबी ट्रेन {v} किमी/घंटा की चाल से एक खंभे को कितने सेकंड में पार करेगी?",
                t, _near(rng, t, 4), f"{v} किमी/घंटा = {v} × 5/18 = {ms} मीटर/सेकंड; समय = {length} ÷ {ms} = {t} सेकंड")


def m_work(rng):
    a, b = rng.choice([(12, 24), (10, 15), (20, 30), (6, 12), (15, 30), (12, 36), (18, 9), (24, 12), (40, 60), (21, 42)])
    t = a * b // (a + b)
    return _mcq(rng, "math", f"A किसी काम को {a} दिन में और B {b} दिन में करता है। दोनों मिलकर वह काम कितने दिन में करेंगे?",
                t, [(a + b) // 2, abs(a - b) or t + 2, t + 2], f"मिलकर = ({a} × {b}) ÷ ({a} + {b}) = {t} दिन")


def m_ratio(rng):
    x, y = rng.choice([(2, 3), (3, 5), (1, 4), (3, 4), (2, 5), (4, 5), (5, 7)])
    total = (x + y) * rng.randrange(20, 200)
    share = total * x // (x + y)
    return _mcq(rng, "math", f"{total} रुपये को A और B में {x}:{y} के अनुपात में बाँटा गया। A को कितने रुपये मिलेंगे?",
                share, [total * y // (x + y), total // (x + y), share + total // (x + y)],
                f"A का भाग = {total} × {x}/{x + y} = {share}")


def m_lcm(rng):
    import math
    a, b = rng.sample([4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 24, 25, 30], 2)
    lcm = a * b // math.gcd(a, b)
    return _mcq(rng, "math", f"{a} और {b} का लघुत्तम समापवर्त्य (LCM) क्या है?", lcm,
                [a * b if a * b != lcm else lcm * 2, math.gcd(a, b), lcm + max(a, b)],
                f"{a} और {b} का LCM = {lcm} (दोनों से पूरा बँटने वाली सबसे छोटी संख्या)")


def m_simplify(rng):
    a, b, c, d = rng.randrange(6, 26), rng.randrange(3, 13), rng.randrange(20, 200), rng.randrange(2, 10)
    e = d * rng.randrange(3, 20)
    v = a * b + c - e // d
    return _mcq(rng, "math", f"{a} × {b} + {c} − {e} ÷ {d} = ?", v, [a * b + c, v + d, v - b],
                f"पहले गुणा और भाग: {a * b} + {c} − {e // d} = {v}")


def m_square(rng):
    n = rng.randrange(11, 40)
    return _mcq(rng, "math", f"{n * n} का वर्गमूल क्या है?", n, [n - 1, n + 1, n + 2],
                f"{n} × {n} = {n * n}, इसलिए वर्गमूल = {n}")


MATH = (m_percent, m_profit, m_interest, m_average, m_train, m_work, m_ratio, m_lcm, m_simplify, m_square)


# ---------------- Reasoning: the answer is computed ----------------
def r_series(rng):
    kind = rng.choice(["add", "mul", "square", "diff"])
    if kind == "add":
        a, d = rng.randrange(2, 30), rng.randrange(3, 15)
        s = [a + d * i for i in range(6)]
        why = f"हर बार {d} जुड़ रहा है"
    elif kind == "mul":
        a, m = rng.randrange(2, 6), rng.choice([2, 3])
        s = [a * m ** i for i in range(6)]
        why = f"हर संख्या पिछली की {m} गुना है"
    elif kind == "square":
        a = rng.randrange(2, 8)
        s = [(a + i) ** 2 for i in range(6)]
        why = f"ये {a} से {a + 5} तक की संख्याओं के वर्ग हैं"
    else:
        a, d = rng.randrange(1, 10), rng.randrange(1, 4)
        s = [a]
        for i in range(1, 6):
            s.append(s[-1] + d * i)
        why = "अंतर " + ", ".join(str(d * i) for i in range(1, 6)) + " है"
    ans = s[-1]
    return _mcq(rng, "reasoning", f"श्रृंखला में अगली संख्या क्या होगी? {', '.join(map(str, s[:-1]))}, ?", ans,
                _near(rng, ans, max(2, (s[-1] - s[-2]) // 2 + 1)), why + f", इसलिए अगली संख्या {ans}")


def r_letters(rng):
    step = rng.randrange(2, 5)
    start = rng.randrange(0, 26 - step * 5)
    s = [chr(65 + start + step * i) for i in range(5)]
    ans = s[-1]
    wrong = [chr(65 + start + step * 4 + k) for k in (-1, 1, 2) if 0 <= start + step * 4 + k < 26]
    return _mcq(rng, "reasoning", f"श्रृंखला में अगला अक्षर क्या होगा? {', '.join(s[:-1])}, ?", ans,
                wrong + ["Z", "A"], f"हर बार {step - 1} अक्षर छोड़कर अगला अक्षर आता है, इसलिए {ans}")


WORDS = ("CAT", "DOG", "SUN", "PEN", "BOOK", "TREE", "MILK", "RAIN", "FISH", "BALL", "STAR", "LAMP", "DESK", "ROSE")


def r_code(rng):
    k = rng.choice([1, 2, 3])
    enc = lambda w: "".join(chr((ord(c) - 65 + k) % 26 + 65) for c in w)
    a, b = rng.sample(WORDS, 2)
    ans = enc(b)
    wrong = ["".join(chr((ord(c) - 65 + k + 1) % 26 + 65) for c in b),
             "".join(chr((ord(c) - 65 - k) % 26 + 65) for c in b), ans[::-1]]
    return _mcq(rng, "reasoning", f"यदि किसी कोड भाषा में {a} को {enc(a)} लिखा जाता है, तो {b} को क्या लिखा जाएगा?",
                ans, wrong, f"हर अक्षर अंग्रेज़ी वर्णमाला में {k} स्थान आगे लिखा गया है: {b} → {ans}")


def r_direction(rng):
    a, b, c = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15)])
    first, turn = rng.choice([("उत्तर", "दाएँ"), ("दक्षिण", "बाएँ"), ("पूर्व", "बाएँ"), ("पश्चिम", "दाएँ")])
    return _mcq(rng, "reasoning", f"राम {first} दिशा में {a} किमी चलता है, फिर {turn} मुड़कर {b} किमी चलता है। "
                f"अब वह शुरुआत से कितनी दूरी पर है?", f"{c} किमी", [f"{a + b} किमी", f"{b - a} किमी", f"{c + 1} किमी"],
                f"दोनों रास्ते समकोण बनाते हैं: √({a}² + {b}²) = √{a * a + b * b} = {c} किमी")


def r_odd(rng):
    """One number breaks the rule. Even/odd is kept 2:2 (or all odd), so "the only even number" is never a
    second right answer."""
    for _ in range(200):
        kind = rng.choice(["square", "seven", "prime"])
        if kind == "square":
            good = [n * n for n in rng.sample(range(4, 16), 3)]
            odd = rng.choice([n for n in range(20, 230) if int(n ** 0.5) ** 2 != n])
            why = f"बाकी सभी पूर्ण वर्ग हैं, {odd} नहीं"
        elif kind == "seven":
            good = [7 * n for n in rng.sample(range(3, 20), 3)]
            odd = rng.choice([n for n in range(20, 140) if n % 7])
            why = f"बाकी सभी 7 से पूरे बँटते हैं, {odd} नहीं"
        else:
            good = rng.sample([11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53], 3)
            odd = rng.choice([21, 27, 33, 39, 49, 51, 57, 63])
            f = next(k for k in range(3, odd) if odd % k == 0)
            why = f"बाकी सभी अभाज्य (prime) हैं, पर {odd} = {f} × {odd // f}"
        evens = sum(x % 2 == 0 for x in good + [odd])
        if evens in (0, 2):
            break
    q = {"subject": "reasoning", "q": "इनमें से कौन-सी संख्या बाकी से अलग है?", "explain": why}
    options = [str(x) for x in good] + [str(odd)]
    rng.shuffle(options)
    q.update(options=options, answer=options.index(str(odd)))
    return q


def r_position(rng):
    n = rng.randrange(5, 22)
    ans = chr(64 + n)
    return _mcq(rng, "reasoning", f"अंग्रेज़ी वर्णमाला में बाएँ से {n}वाँ अक्षर कौन-सा है?", ans,
                [chr(63 + n), chr(65 + n), chr(91 - n) if chr(91 - n) != ans else "Z"],
                f"A=1, B=2 … गिनने पर {n}वाँ अक्षर {ans} है")


def r_age(rng):
    son = rng.randrange(5, 15)
    k = rng.choice([3, 4])
    years = rng.choice([4, 5, 6])
    father = son * k
    later = father + years
    return _mcq(rng, "reasoning", f"पिता की आयु पुत्र की आयु की {k} गुना है। पुत्र अभी {son} वर्ष का है। "
                f"{years} वर्ष बाद पिता की आयु क्या होगी?", later, [father, later + years, (son + years) * k],
                f"पिता अभी {son} × {k} = {father} वर्ष; {years} वर्ष बाद {later} वर्ष")


REASONING = (r_series, r_letters, r_code, r_direction, r_odd, r_position, r_age)


def computed(subject, n, seed):
    """n checked Math or Reasoning questions, different kinds first, the same for the same seed."""
    rng = random.Random(f"{seed}-{subject}")
    makers = list(MATH if subject == "math" else REASONING)
    rng.shuffle(makers)
    out, seen, k = [], set(), 0
    while len(out) < n and k < n * 20:
        maker = makers[k % len(makers)]
        k += 1
        try:
            q = maker(rng)
        except ValueError:
            continue
        if q["q"] not in seen and len(set(q["options"])) == 4:
            seen.add(q["q"])
            out.append(q)
    return out


# ---------------- GK, Computer, Science: Gemini writes, Gemini checks blind ----------------
TOPICS = {
    "gk": "Indian polity and constitution, Indian history, Indian and world geography, Indian economy basics, "
          "art and culture, important national symbols, books and authors, sports basics",
    "computer": "computer fundamentals for Indian government exams (SSC, Banking, Railway): hardware, software, "
                "memory units, input/output devices, MS Office shortcuts, internet and networking terms, "
                "abbreviations, number systems, cyber safety basics",
    "science": "basic physics, chemistry and biology asked in SSC, Railway and state exams: units, inventions, "
               "human body, vitamins and diseases, everyday science",
}
WRITE = """Write {n} multiple-choice questions in simple Hindi (Devanagari) for Indian government job exams
(SSC, Railway, Banking, state exams). Subject: {topic}.
Rules:
- Only well-established textbook facts with one clearly correct answer that every standard book agrees on.
  No current events, no dates that change, no "latest" or "current" office holders, nothing disputed.
- Exactly 4 short options, all of the same type, only one correct. English technical terms may stay in English.
- "explain": one short Hindi sentence that says why the answer is right.
- Mix easy and medium questions. Never repeat any of these: {used}
Reply only JSON: {{"questions": [{{"q": "...", "options": ["...", "...", "...", "..."], "answer": 0, "explain": "..."}}]}}"""
CHECK = """You are a strict examiner. Answer each multiple-choice question below. If a question has no single
clearly correct option, or two options could be right, answer -1 for it.
{items}
Reply only JSON: {{"answers": [index 0-3 or -1, one per question, in order]}}"""
CA_WRITE = """Today's verified news stories (from official sources or at least two trusted publishers):
{stories}
Write up to {n} exam-style multiple-choice questions in simple Hindi (Devanagari) about these stories, at most one
per story, choosing the facts an exam (UPSC, SSC, Banking, state PCS) would ask: schemes, appointments, awards,
reports and rankings, places, organisations, science and space, economy, environment, sports results, agreements.
Rules:
- The answer must be stated in the story text itself. "evidence" = an exact sentence part copied from that
  story's text (8-25 words) that contains the answer. Do not add facts from memory.
- Never about crime, courts, accusations, elections, religion or a disputed political claim.
- Exactly 4 options of the same type, only one correct; options may use English names.
- "answer_en": the correct answer as it is written in the evidence (English or Hindi, exactly as there).
- "explain": one Hindi sentence with the fact, ending with "(स्रोत: <publisher>)".
- "headline": a short, lively Hindi news headline in your own words (6-14 words), like a TV news strip, that
  states the answer exactly as the correct option writes it. Only facts from the story; no exaggeration.
- "category": one of: {categories}.
Reply only JSON: {{"questions": [{{"story": <story number>, "q": "...", "options": ["..."], "answer": 0,
"answer_en": "...", "evidence": "...", "explain": "...", "headline": "...", "category": "..."}}]}}"""
CA_CATEGORIES = ("राष्ट्रीय", "अंतरराष्ट्रीय", "अर्थव्यवस्था", "योजना", "अंतरिक्ष", "विज्ञान-तकनीक", "पर्यावरण", "रक्षा",
                 "खेल", "पुरस्कार", "नियुक्ति", "रिपोर्ट-रैंकिंग")


def _ask_json(ask, prompt):
    text = ask(prompt)
    text = re.sub(r"```(?:json)?", "", text or "").strip()
    try:
        return json.loads(text)
    except ValueError:
        m = re.search(r"\{.*\}", text, re.S)
        return json.loads(m.group(0)) if m else {}


def _shape(q, subject):
    try:
        options = [str(o).strip() for o in q["options"]]
        answer = int(q["answer"])
        text = str(q["q"]).strip()
    except (KeyError, TypeError, ValueError):
        return None
    if len(options) != 4 or len(set(o.lower() for o in options)) != 4 or not 0 <= answer < 4 or not text:
        return None
    if any(len(o) > 60 for o in options) or len(text) > 220:
        return None
    return {"subject": subject, "q": text, "options": options, "answer": answer,
            "explain": str(q.get("explain", "")).strip()[:200]}


def blind_check(ask, questions):
    """Keep only the questions the examiner answers the same way without seeing the key (a Current Affairs
    question is shown with its source sentence, since the examiner cannot know today's news)."""
    if not questions:
        return []
    items = "\n".join(f"{i + 1}. {q['q']} | " + " | ".join(f"{k}) {o}" for k, o in enumerate(q["options"]))
                      + (f" | Source: {q['evidence']}" if q.get("evidence") else "")
                      for i, q in enumerate(questions))
    got = _ask_json(ask, CHECK.format(items=items)).get("answers", [])
    keep = []
    for q, a in zip(questions, got):
        try:
            if int(a) == q["answer"]:
                keep.append(q)
        except (TypeError, ValueError):
            pass
    return keep


def written(subject, n, ask, used=()):
    """n Gemini questions for GK, Computer or Science that pass the blind check (asks twice at most)."""
    out = []
    for _ in range(2):
        raw = _ask_json(ask, WRITE.format(n=n + 3, topic=TOPICS[subject],
                                          used="; ".join(list(used)[-80:] + [q["q"] for q in out]) or "none"))
        fresh = [q for q in (_shape(x, subject) for x in raw.get("questions", [])) if q]
        fresh = [q for q in fresh if q["q"] not in used and q["q"] not in {x["q"] for x in out}]
        out += blind_check(ask, fresh)
        if len(out) >= n:
            break
    for q in out:
        rng = random.Random(q["q"])
        order = list(range(4))
        rng.shuffle(order)                     # Gemini likes option A: spread the right answers
        q["options"] = [q["options"][i] for i in order]
        q["answer"] = order.index(q["answer"])
    return out[:n]


def _norm(t):
    return re.sub(r"\W+", " ", str(t).lower()).strip()


def current(stories, n, ask):
    """Current Affairs questions whose answer is quoted from a verified story."""
    if not stories:
        return []
    listed = "\n".join(f"[{i + 1}] ({', '.join(s['publishers'][:3])}) {s['text'][:700]}" for i, s in enumerate(stories[:25]))
    raw = _ask_json(ask, CA_WRITE.format(stories=listed, n=n + 3, categories=", ".join(CA_CATEGORIES)))
    out, used = [], set()
    for x in raw.get("questions", []):
        q = _shape(x, "ca")
        try:
            k = int(x.get("story", 0)) - 1
        except (TypeError, ValueError):
            continue
        if not q or not 0 <= k < len(stories) or k in used:
            continue
        story = stories[k]
        evidence, answer_en = _norm(x.get("evidence", "")), _norm(x.get("answer_en", ""))
        if len(evidence.split()) < 5 or evidence not in _norm(story["text"]) or not answer_en or answer_en not in evidence:
            continue                           # the answer is not really in the source: dropped
        used.add(k)
        q["source"] = story["sources"][0] if story.get("sources") else {}
        q["evidence"] = x.get("evidence", "")
        category = str(x.get("category", "")).strip()
        q["category"] = category if category in CA_CATEGORIES else "राष्ट्रीय"
        headline = str(x.get("headline", "")).strip()[:120]
        right = _norm(q["options"][q["answer"]])
        # the news strip is shown with the answer: it must say exactly that answer, else it is left out
        q["headline"] = headline if right and (right in _norm(headline) or answer_en in _norm(headline)) else ""
        out.append(q)
    out = blind_check(ask, out)
    for q in out:
        rng = random.Random(q["q"])
        order = list(range(4))
        rng.shuffle(order)
        q["options"] = [q["options"][i] for i in order]
        q["answer"] = order.index(q["answer"])
    return out[:n]
