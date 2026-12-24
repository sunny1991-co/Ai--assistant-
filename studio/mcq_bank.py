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
def _f(x):
    """A number as it is said: 4.5, 12, never 12.0."""
    return str(int(x)) if float(x) == int(x) else f"{x:.1f}".rstrip("0")


# Owner (19 Dec): "simple tricks ... jo sabhi log shorts m answer nikal ske" — every answer is told with the quick
# exam trick that gets it in a few seconds (no long formula working).
PERCENT_TRICK = {5: "10% निकालकर उसका आधा", 10: "बस 10 से भाग", 20: "बस 5 से भाग", 25: "बस 4 से भाग",
                 15: "10% और उसका आधा (5%) जोड़ दीजिए", 30: "10% निकालकर 3 गुना", 40: "10% निकालकर 4 गुना",
                 50: "बस आधा", 75: "4 से भाग, फिर 3 गुना"}


# 21 Dec: a topic class asks 15 questions of one topic, and one form fifteen times ("एक वस्तु ... विक्रय मूल्य?")
# was dull. Each topic now has a few forms, each with its quick trick.
def m_percent(rng):
    p = rng.choice([5, 10, 50, 15, 20, 25, 30, 40, 75])
    n = rng.randrange(20, 200) * (100 // __import__("math").gcd(p, 100))
    a = n * p // 100
    ten = n / 10
    form = rng.choice(["of", "what", "whole"])
    if form == "what":                      # a is what per cent of n
        return _mcq(rng, "math", f"{a}, {n} का कितना प्रतिशत है?", f"{p}%", [f"{x}%" for x in (p + 5, p * 2, abs(p - 5) or 1, p + 10)],
                    f"ट्रिक: {a} ÷ {n} को 100 से गुणा कीजिए: ({a} × 100) ÷ {n} = {p}%")
    if form == "whole":                     # p % of a number is a: the number
        return _mcq(rng, "math", f"किसी संख्या का {p}% {a} है। वह संख्या क्या है?", n, _near(rng, n, max(5, n // 5)),
                    f"ट्रिक: {p}% = {a}, तो 1% = {a} ÷ {p}, और 100% = {a} × 100 ÷ {p} = {n}")
    how = {5: f"10% = {_f(ten)}, आधा = {a}", 10: f"{n} ÷ 10 = {a}", 20: f"{n} ÷ 5 = {a}", 25: f"{n} ÷ 4 = {a}", 50: f"{n} का आधा = {a}",
           15: f"10% = {_f(ten)}, 5% = {_f(ten / 2)}, कुल {a}", 30: f"10% = {_f(ten)}, × 3 = {a}",
           40: f"10% = {_f(ten)}, × 4 = {a}", 75: f"{n} ÷ 4 = {n // 4}, × 3 = {a}"}[p]
    return _mcq(rng, "math", f"{n} का {p}% कितना होगा?", a, _near(rng, a, max(3, a // 5)),
                f"ट्रिक: {p}% यानी {PERCENT_TRICK[p]}। {how}")


def m_profit(rng):
    cp = rng.randrange(2, 40) * 100
    p = rng.choice([10, 20, 25, 30, 40, 50])
    gain = cp * p // 100
    sp = cp + gain
    form = rng.choice(["sp", "rate", "loss", "cp"])
    if form == "rate":                      # cost and selling price given: the profit per cent
        return _mcq(rng, "math", f"एक वस्तु {cp} रुपये में खरीदी और {sp} रुपये में बेची गई। लाभ प्रतिशत क्या है?", f"{p}%",
                    [f"{x}%" for x in (p + 5, p * 2, p - 5, p + 10)],
                    f"ट्रिक: लाभ = {sp} − {cp} = {gain}; लाभ% = {gain} × 100 ÷ {cp} = {p}%")
    if form == "loss":                      # sold at a loss: the selling price
        q = cp - gain
        return _mcq(rng, "math", f"एक वस्तु {cp} रुपये में खरीदी गई और {p}% हानि पर बेची गई। विक्रय मूल्य कितना है?", q,
                    [sp, cp - p, q - cp * 5 // 100], f"ट्रिक: हर 100 पर {p} हानि; {cp} में {cp // 100} सौ हैं, तो हानि "
                    f"{cp // 100} × {p} = {gain}। {cp} − {gain} = {q}")
    if form == "cp":                        # selling price and profit given: the cost price
        return _mcq(rng, "math", f"एक वस्तु {p}% लाभ पर {sp} रुपये में बेची गई। उसका क्रय मूल्य कितना था?", cp,
                    [sp - p, sp - sp * p // 100, cp + 100], f"ट्रिक: क्रय मूल्य 100 मानें, तो विक्रय मूल्य {100 + p}; "
                    f"{sp} ÷ {100 + p} × 100 = {cp}")
    return _mcq(rng, "math", f"एक वस्तु {cp} रुपये में खरीदी गई और {p}% लाभ पर बेची गई। विक्रय मूल्य कितना है?",
                sp, [cp - gain, cp + p, sp + cp * 5 // 100], f"ट्रिक: हर 100 पर {p} लाभ; {cp} में {cp // 100} सौ हैं, तो लाभ {cp // 100} × {p} = {gain}। "
                f"{cp} + {gain} = {sp}")


def m_interest(rng):
    pr = rng.randrange(2, 40) * 500
    r = rng.choice([4, 5, 6, 8, 10, 12])
    t = rng.choice([2, 3, 4, 5])
    si = pr * r * t // 100
    year = pr * r // 100
    form = rng.choice(["si", "amount", "rate"])
    if form == "amount":                    # the amount (principal plus interest)
        return _mcq(rng, "math", f"{pr} रुपये {r}% वार्षिक साधारण ब्याज पर {t} वर्ष के लिए दिए गए। कुल मिश्रधन कितना होगा?",
                    pr + si, [si, pr + year, pr + si + year],
                    f"ट्रिक: एक साल का ब्याज = {pr // 100} × {r} = {year}; {t} साल का = {si}; मिश्रधन = {pr} + {si} = {pr + si}")
    if form == "rate":                      # interest given: the rate
        return _mcq(rng, "math", f"{pr} रुपये पर {t} वर्ष का साधारण ब्याज {si} रुपये है। वार्षिक ब्याज दर क्या है?", f"{r}%",
                    [f"{x}%" for x in (r + 1, r + 2, r - 1, r * 2)],
                    f"ट्रिक: एक साल का ब्याज = {si} ÷ {t} = {year}; दर = {year} × 100 ÷ {pr} = {r}%")
    return _mcq(rng, "math", f"{pr} रुपये पर {r}% वार्षिक दर से {t} वर्ष का साधारण ब्याज कितना होगा?", si,
                [year, si + year, si - year if t > 2 else si * 2],
                f"ट्रिक: एक साल का ब्याज = {pr // 100} × {r} = {year}; {t} साल का = {year} × {t} = {si}")


def m_average(rng):
    if rng.random() < .3:                   # the average of the first n natural numbers
        n = rng.choice([9, 11, 15, 19, 21, 25, 31, 41, 49, 51, 99])
        avg = (n + 1) // 2
        return _mcq(rng, "math", f"पहली {n} प्राकृतिक संख्याओं का औसत क्या है?", avg, [n // 2, avg + 1, n],
                    f"ट्रिक: पहली n प्राकृतिक संख्याओं का औसत = (n + 1) ÷ 2 = ({n} + 1) ÷ 2 = {avg}")
    k = rng.choice([4, 5])
    avg = rng.randrange(12, 90)
    nums = [avg + d for d in rng.sample(range(-10, 11), k - 1)]
    nums.append(avg * k - sum(nums))
    if min(nums) <= 0:
        return m_percent(rng)
    base = min(nums)                               # the smallest as the base: every gap is a plain addition
    rest = list(nums)
    rest.remove(base)
    gaps = [x - base for x in rest]
    extra = sum(gaps) // k
    return _mcq(rng, "math", f"{', '.join(map(str, nums))} का औसत क्या है?", avg, _near(rng, avg, 4),
                f"ट्रिक: सबसे छोटी {base} को आधार मानिए; बाकी उससे {', '.join(map(str, gaps))} ज़्यादा, योग {sum(gaps)}; "
                f"{sum(gaps)} ÷ {k} = {extra}; औसत = {base} + {extra} = {avg}")


def m_train(rng):
    v = rng.choice([36, 54, 72, 90, 108])        # km/h, a multiple of 18: whole metres per second
    ms = v * 5 // 18
    t = rng.randrange(6, 25)
    length = ms * t
    form = rng.choice(["pole", "platform", "speed"])
    if form == "platform":                  # train and platform: both lengths
        plat = ms * rng.randrange(5, 20)
        tt = (length + plat) // ms
        return _mcq(rng, "math", f"{length} मीटर लंबी ट्रेन {v} किमी/घंटा की चाल से {plat} मीटर लंबे प्लेटफॉर्म को कितने सेकंड "
                    f"में पार करेगी?", tt, [length // ms, plat // ms, tt + 3],
                    f"ट्रिक: {v} ÷ 18 × 5 = {ms} मीटर/सेकंड; दूरी = ट्रेन + प्लेटफॉर्म = {length + plat} मीटर; "
                    f"{length + plat} ÷ {ms} = {tt} सेकंड")
    if form == "speed":                     # length and time given: the speed in km/h
        return _mcq(rng, "math", f"{length} मीटर लंबी ट्रेन एक खंभे को {t} सेकंड में पार करती है। उसकी चाल किमी/घंटा में कितनी है?",
                    v, [ms, v + 18, v - 18 if v > 36 else v + 36],
                    f"ट्रिक: {length} ÷ {t} = {ms} मीटर/सेकंड; किमी/घंटा के लिए × 18 ÷ 5: {ms} × 18 ÷ 5 = {v}")
    return _mcq(rng, "math", f"{length} मीटर लंबी ट्रेन {v} किमी/घंटा की चाल से एक खंभे को कितने सेकंड में पार करेगी?",
                t, _near(rng, t, 4), f"ट्रिक: {v} ÷ 18 = {v // 18}, × 5 = {ms} मीटर/सेकंड; खंभे के लिए दूरी = ट्रेन की लंबाई; "
                f"{length} ÷ {ms} = {t} सेकंड")


def m_work(rng):
    a, b = rng.choice([(12, 24), (10, 15), (20, 30), (6, 12), (15, 30), (12, 36), (18, 9), (24, 12), (40, 60), (21, 42)])
    t = a * b // (a + b)
    lcm = a * b // __import__("math").gcd(a, b)
    if rng.random() < .4:                   # together and B given: A alone
        return _mcq(rng, "math", f"A और B मिलकर एक काम {t} दिन में करते हैं। B अकेला उसे {b} दिन में करता है। A अकेला कितने दिन में करेगा?",
                    a, [b - t, a + 2 if a + 2 != b else a + 3, (a + b) // 2 if (a + b) // 2 not in (a, b) else a * 2],
                    f"ट्रिक: कुल काम = {lcm} इकाई; मिलकर रोज़ {lcm // t}, B रोज़ {lcm // b}, तो A रोज़ {lcm // t - lcm // b}; "
                    f"{lcm} ÷ {lcm // a} = {a} दिन")
    return _mcq(rng, "math", f"A किसी काम को {a} दिन में और B {b} दिन में करता है। दोनों मिलकर वह काम कितने दिन में करेंगे?",
                t, [(a + b) // 2, abs(a - b) or t + 2, t + 2],
                f"ट्रिक: कुल काम = {a} और {b} का LCM = {lcm} इकाई; A रोज़ {lcm // a}, B रोज़ {lcm // b}, मिलकर "
                f"{lcm // a + lcm // b}; {lcm} ÷ {lcm // a + lcm // b} = {t} दिन")


def m_ratio(rng):
    x, y = rng.choice([(2, 3), (3, 5), (1, 4), (3, 4), (2, 5), (4, 5), (5, 7)])
    part = rng.randrange(20, 200)
    total = (x + y) * part
    share, other = x * part, y * part
    form = rng.choice(["a", "b", "total"])
    if form == "b":
        return _mcq(rng, "math", f"{total} रुपये को A और B में {x}:{y} के अनुपात में बाँटा गया। B को कितने रुपये मिलेंगे?",
                    other, [share, part, other + part],
                    f"ट्रिक: कुल हिस्से {x} + {y} = {x + y}; एक हिस्सा = {total} ÷ {x + y} = {part}; B के {y} हिस्से = {other}")
    if form == "total":                     # A's share given: the whole sum
        return _mcq(rng, "math", f"कुछ रुपये A और B में {x}:{y} के अनुपात में बाँटे गए। A को {share} रुपये मिले। कुल रकम कितनी थी?",
                    total, [share + y, other, total + part],
                    f"ट्रिक: A के {x} हिस्से = {share}, तो एक हिस्सा = {part}; कुल {x + y} हिस्से = {total}")
    return _mcq(rng, "math", f"{total} रुपये को A और B में {x}:{y} के अनुपात में बाँटा गया। A को कितने रुपये मिलेंगे?",
                share, [other, part, share + part],
                f"ट्रिक: कुल हिस्से {x} + {y} = {x + y}; एक हिस्सा = {total} ÷ {x + y} = {part}; "
                f"A के {x} हिस्से = {share}")


def m_lcm(rng):
    import math
    a, b = rng.sample([4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 24, 25, 30], 2)
    lcm, hcf = a * b // math.gcd(a, b), math.gcd(a, b)
    if rng.random() < .4 and hcf > 1:       # the HCF
        return _mcq(rng, "math", f"{a} और {b} का महत्तम समापवर्तक (HCF) क्या है?", hcf, [lcm, 1, hcf * 2, hcf + 1],
                    f"ट्रिक: छोटी संख्या {min(a, b)} के भाजक बड़े से छोटे क्रम में देखिए; जो {max(a, b)} को भी काटे, वही HCF: {hcf}")
    return _mcq(rng, "math", f"{a} और {b} का लघुत्तम समापवर्त्य (LCM) क्या है?", lcm,
                [a * b if a * b != lcm else lcm * 2, hcf, lcm + max(a, b)],
                f"ट्रिक: बड़ी संख्या {max(a, b)} का पहाड़ा देखिए; जो पहली संख्या {min(a, b)} से भी कटे, "
                f"वही LCM: {lcm}")


def m_simplify(rng):
    if rng.random() < .4:                   # two products: a × b − c × d
        a, b, c, d = rng.randrange(11, 26), rng.randrange(5, 13), rng.randrange(3, 10), rng.randrange(3, 10)
        if c * d >= a * b - 5:                 # the answer stays a plain positive number
            a += 10
        v = a * b - c * d
        return _mcq(rng, "math", f"{a} × {b} − {c} × {d} = ?", v, [a * b + c * d, (a * b - c) * d, v + 10],
                    f"ट्रिक: BODMAS, पहले दोनों गुणा: {a} × {b} = {a * b}, {c} × {d} = {c * d}; फिर {a * b} − {c * d} = {v}")
    a, b, c, d = rng.randrange(6, 26), rng.randrange(3, 13), rng.randrange(20, 200), rng.randrange(2, 10)
    e = d * rng.randrange(3, 20)
    v = a * b + c - e // d
    return _mcq(rng, "math", f"{a} × {b} + {c} − {e} ÷ {d} = ?", v, [a * b + c, v + d, v - b],
                f"ट्रिक: BODMAS, पहले भाग और गुणा: {e} ÷ {d} = {e // d}, {a} × {b} = {a * b}; फिर {a * b} + {c} − {e // d} = {v}")


def m_square(rng):
    if rng.random() < .35:                  # the square of a number ending in 5
        t = rng.randrange(1, 10)
        n = t * 10 + 5
        return _mcq(rng, "math", f"{n} का वर्ग क्या है?", n * n, [n * n - 100, n * n + 100, t * (t + 1) * 10 + 25],
                    f"ट्रिक: 5 पर ख़त्म होने वाली संख्या: {t} × {t + 1} = {t * (t + 1)}, आगे 25 लगाइए: {n * n}")
    n = rng.randrange(11, 40)
    sq, lo = n * n, n // 10 * 10
    if n % 10 in (0, 5):
        why = f"ट्रिक: आख़िरी अंक {sq % 10} है, तो वर्गमूल के आख़िर में भी {n % 10}; {n} × {n} = {sq}"
    else:
        ends = sorted({d for d in range(10) if d * d % 10 == sq % 10})
        mid = (lo + 5) ** 2
        why = (f"ट्रिक: आख़िरी अंक {sq % 10}, तो वर्गमूल के आख़िर में {' या '.join(map(str, ends))}; {sq} "
               f"{lo}² और {lo + 10}² के बीच है, और {lo + 5}² = {mid} से {'बड़ा' if sq > mid else 'छोटा'}, इसलिए {n}")
    return _mcq(rng, "math", f"{sq} का वर्गमूल क्या है?", n, [n - 1, n + 1, n + 2], why)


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
                _near(rng, ans, max(2, (s[-1] - s[-2]) // 2 + 1)), "ट्रिक: पहले अंतर देखिए। " + why + f", इसलिए अगली संख्या {ans}")


def r_letters(rng):
    """22 Dec: four forms (forward, backward, two letters a term, growing gaps), so a class is not 15 alike."""
    form = rng.choice(["fwd", "back", "pair", "grow"])
    num = lambda c: f"{c} {ord(c) - 64}"
    if form == "back":
        step = rng.randrange(2, 5)
        start = rng.randrange(step * 5, 26)
        s = [chr(65 + start - step * i) for i in range(5)]
        ans = s[-1]
        wrong = [chr(ord(ans) + k) for k in (-1, 1, 2) if "A" <= chr(ord(ans) + k) <= "Z"]
        return _mcq(rng, "reasoning", f"श्रृंखला में अगला अक्षर क्या होगा? {', '.join(s[:-1])}, ?", ans,
                    wrong + ["Z", "A", "M"], "ट्रिक: अक्षरों को नंबर बनाइए: " + ", ".join(map(num, s[:-1]))
                    + f"; हर बार {step} घट रहा है, तो {ord(ans) - 64} यानी {ans}")
    if form == "pair":
        step = rng.randrange(1, 4)
        start = rng.randrange(0, 26 - step * 4 - 1)
        s = [chr(65 + start + step * i) + chr(66 + start + step * i) for i in range(5)]
        ans = s[-1]
        f, l = ord(ans[0]) - 64, ord(ans[1]) - 64
        wrong = [ans[0] + chr(ord(ans[1]) + 1), chr(ord(ans[0]) - 1) + ans[0], ans[1] + chr(ord(ans[1]) + 1)]
        return _mcq(rng, "reasoning", f"श्रृंखला में अगला पद क्या होगा? {', '.join(s[:-1])}, ?", ans, wrong,
                    f"ट्रिक: सिर्फ़ पहला अक्षर देखिए: हर बार {step} आगे, तो {f} यानी {ans[0]}; दूसरा अक्षर उसके "
                    f"ठीक बाद का {ans[1]}, इसलिए {ans}")
    if form == "grow":
        start = rng.randrange(0, 10)
        pos = [start]
        for i in range(1, 5):
            pos.append(pos[-1] + i)
        s = [chr(65 + p_) for p_ in pos]
        ans = s[-1]
        wrong = [chr(ord(ans) + k) for k in (-1, 1, -2)]
        return _mcq(rng, "reasoning", f"श्रृंखला में अगला अक्षर क्या होगा? {', '.join(s[:-1])}, ?", ans, wrong,
                    "ट्रिक: अक्षरों को नंबर बनाइए: " + ", ".join(map(num, s[:-1]))
                    + f"; अंतर 1, 2, 3 बढ़ रहा है, अगला 4: {ord(ans) - 64} यानी {ans}")
    step = rng.randrange(2, 5)
    start = rng.randrange(0, 26 - step * 5)
    s = [chr(65 + start + step * i) for i in range(5)]
    ans = s[-1]
    wrong = [chr(65 + start + step * 4 + k) for k in (-1, 1, 2) if 0 <= start + step * 4 + k < 26]
    return _mcq(rng, "reasoning", f"श्रृंखला में अगला अक्षर क्या होगा? {', '.join(s[:-1])}, ?", ans,
                wrong + ["Z", "A"], "ट्रिक: अक्षरों को नंबर बनाइए: " + ", ".join(f"{c} {ord(c) - 64}" for c in s[:-1])
                + f"; हर बार {step} जुड़ रहा है, तो {ord(ans) - 64} यानी {ans}")


WORDS = ("CAT", "DOG", "SUN", "PEN", "BOOK", "TREE", "MILK", "RAIN", "FISH", "BALL", "STAR", "LAMP", "DESK", "ROSE",
         "BAG", "CUP", "BUS", "MAP", "KING", "GOLD", "SHIP", "HAND", "BIRD", "DOOR", "NOTE", "FARM", "WIND", "COLD")


def r_code(rng):
    if rng.random() < .35:                   # number code: each letter by its place in the alphabet
        a, b = rng.sample([w for w in WORDS if len(w) == 3], 2)
        code = lambda w: "".join(str(ord(c) - 64) for c in w)
        ans = code(b)
        wrong = [code(b[::-1]), "".join(str(ord(c) - 63) for c in b), "".join(str(ord(c) - 65) for c in b)]
        return _mcq(rng, "reasoning", f"यदि {a} को {code(a)} लिखा जाता है, तो {b} को क्या लिखा जाएगा?", ans, wrong,
                    f"ट्रिक: हर अक्षर की वर्णमाला में जगह लिखिए: "
                    + ", ".join(f"{c} {ord(c) - 64}" for c in b) + f", तो {ans}")
    # 22 Dec: the class was all "+1/+2/+3"; now letters also go back
    k = rng.choice([1, 2, 3, -1, -2])
    enc = lambda w: "".join(chr((ord(c) - 65 + k) % 26 + 65) for c in w)
    a, b = rng.sample(WORDS, 2)
    ans = enc(b)
    near = k + 1 if k > 0 else k - 1         # one step too far (never the plain word for k = -1)
    wrong = ["".join(chr((ord(c) - 65 + near) % 26 + 65) for c in b),
             "".join(chr((ord(c) - 65 - k) % 26 + 65) for c in b), ans[::-1]]
    step = f"{abs(k)} {'आगे' if k > 0 else 'पीछे'}"
    return _mcq(rng, "reasoning", f"यदि किसी कोड भाषा में {a} को {enc(a)} लिखा जाता है, तो {b} को क्या लिखा जाएगा?",
                ans, wrong, f"ट्रिक: सिर्फ़ पहला अक्षर देखिए: {a[0]} से {enc(a)[0]}, यानी {step}। "
                f"{b[0]} से {step} {ans[0]}, तो वही विकल्प: {ans}")


TURN_RIGHT = {"उत्तर": "पूर्व", "पूर्व": "दक्षिण", "दक्षिण": "पश्चिम", "पश्चिम": "उत्तर"}


def r_direction(rng):
    if rng.random() < .4:                    # which way does he face now?
        face = rng.choice(list(TURN_RIGHT))
        turns = rng.sample(["दाएँ", "बाएँ", "दाएँ", "बाएँ"], 2) + [rng.choice(["दाएँ", "बाएँ"])]
        d = face
        for t in turns:
            d = TURN_RIGHT[d] if t == "दाएँ" else next(k for k, v in TURN_RIGHT.items() if v == d)
        net = sum(1 if t == "दाएँ" else -1 for t in turns)
        side = f"{net} बार दाएँ" if net > 0 else f"{-net} बार बाएँ" if net < 0 else "कोई मोड़ नहीं"
        return _mcq(rng, "reasoning", f"सीमा का मुँह {face} की ओर है। वह {turns[0]} मुड़ती है, फिर {turns[1]}, फिर "
                    f"{turns[2]}। अब उसका मुँह किस दिशा में है?", d, [x for x in TURN_RIGHT if x != d],
                    f"ट्रिक: एक दाएँ और एक बाएँ कट जाते हैं; बचा {side}। {face} से वही: {d}")
    a, b, c = rng.choice([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15)])
    first, turn = rng.choice([("उत्तर", "दाएँ"), ("दक्षिण", "बाएँ"), ("पूर्व", "बाएँ"), ("पश्चिम", "दाएँ")])
    return _mcq(rng, "reasoning", f"राम {first} दिशा में {a} किमी चलता है, फिर {turn} मुड़कर {b} किमी चलता है। "
                f"अब वह शुरुआत से कितनी दूरी पर है?", f"{c} किमी", [f"{a + b} किमी", f"{b - a} किमी", f"{c + 1} किमी"],
                f"ट्रिक: 3, 4, 5 की जोड़ी याद रखिए (और 5, 12, 13; 8, 15, 17)। {a} और {b} की सीधी दूरी {c} किमी")


def r_odd(rng):
    """One number breaks the rule. Even/odd is kept 2:2 (or all odd), so "the only even number" is never a
    second right answer."""
    for _ in range(200):
        kind = rng.choice(["square", "seven", "prime"])
        if kind == "square":
            good = [n * n for n in rng.sample(range(4, 16), 3)]
            odd = rng.choice([n for n in range(20, 230) if int(n ** 0.5) ** 2 != n])
            why = f"ट्रिक: वर्ग पहचानिए। बाकी सभी पूर्ण वर्ग हैं, {odd} नहीं"
        elif kind == "seven":
            good = [7 * n for n in rng.sample(range(3, 20), 3)]
            odd = rng.choice([n for n in range(20, 140) if n % 7])
            why = f"ट्रिक: 7 का पहाड़ा। बाकी सभी 7 से पूरे बँटते हैं, {odd} नहीं"
        else:
            good = rng.sample([11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53], 3)
            odd = rng.choice([21, 27, 33, 39, 49, 51, 57, 63])
            f = next(k for k in range(3, odd) if odd % k == 0)
            why = f"ट्रिक: 3 और 7 से भाग करके देखिए। बाकी सभी अभाज्य हैं, पर {odd} = {f} × {odd // f}"
        evens = sum(x % 2 == 0 for x in good + [odd])
        if evens in (0, 2):
            break
    q = {"subject": "reasoning", "q": "इनमें से कौन-सी संख्या बाकी से अलग है?", "explain": why}
    options = [str(x) for x in good] + [str(odd)]
    rng.shuffle(options)
    q.update(options=options, answer=options.index(str(odd)))
    return q


def _ejoty(n, ans):
    """EJOTY: E 5, J 10, O 15, T 20, Y 25 — count from the nearest one."""
    near = min((5, 10, 15, 20), key=lambda m: (abs(m - n), m))
    d = n - near
    step = "" if d == 0 else (f", {d} आगे {ans}" if d > 0 else f", {-d} पीछे {ans}")
    return f"ट्रिक EJOTY: E 5, J 10, O 15, T 20। {near} पर {chr(64 + near)}{step}"


def r_position(rng):
    form = rng.choice(["left", "right", "opposite"])
    if form == "right":                      # n-th from the right = (27 − n)-th from the left
        n = rng.randrange(5, 22)
        m = 27 - n
        ans = chr(64 + m)
        return _mcq(rng, "reasoning", f"अंग्रेज़ी वर्णमाला में दाएँ से {n}वाँ अक्षर कौन-सा है?", ans,
                    [chr(63 + m), chr(65 + m), chr(64 + n) if n != m else "Z"],
                    f"ट्रिक: दाएँ से {n}वाँ = बाएँ से 27 − {n} = {m}वाँ। " + _ejoty(m, ans))
    if form == "opposite":                   # opposite letter: positions add up to 27
        n = rng.randrange(2, 13)
        c, ans = chr(64 + n), chr(91 - n)
        return _mcq(rng, "reasoning", f"वर्णमाला में {c} का विपरीत अक्षर कौन-सा है? (जैसे A का Z)", ans,
                    [chr(90 - n), chr(92 - n), chr(64 + n + 1)],
                    f"ट्रिक: विपरीत अक्षरों के स्थान का जोड़ 27 होता है: {c} {n}, तो 27 − {n} = {27 - n} यानी {ans}")
    n = rng.randrange(5, 22)
    ans = chr(64 + n)
    return _mcq(rng, "reasoning", f"अंग्रेज़ी वर्णमाला में बाएँ से {n}वाँ अक्षर कौन-सा है?", ans,
                [chr(63 + n), chr(65 + n), chr(91 - n) if chr(91 - n) != ans else "Z"],
                _ejoty(n, ans))


def r_age(rng):
    if rng.random() < .45:                   # two ages from their sum and difference
        b = rng.randrange(6, 30)
        d = rng.randrange(2, 12)
        a, total = b + d, 2 * b + d
        return _mcq(rng, "reasoning", f"A और B की आयु का योग {total} वर्ष है और A, B से {d} वर्ष बड़ा है। "
                    f"A की आयु क्या है?", a, [b, a + d, total // 2 + d + 1],
                    f"ट्रिक: बड़ा = (योग + अंतर) ÷ 2 = ({total} + {d}) ÷ 2 = {a} वर्ष")
    son = rng.randrange(5, 15)
    k = rng.choice([3, 4])
    years = rng.choice([4, 5, 6])
    father = son * k
    later = father + years
    return _mcq(rng, "reasoning", f"पिता की आयु पुत्र की आयु की {k} गुना है। पुत्र अभी {son} वर्ष का है। "
                f"{years} वर्ष बाद पिता की आयु क्या होगी?", later, [father, later + years, (son + years) * k],
                f"ट्रिक: पिता अभी {son} × {k} = {father}; {years} साल बाद बस {years} जोड़िए: {later} वर्ष")


REASONING = (r_series, r_letters, r_code, r_direction, r_odd, r_position, r_age)


# Owner (19 Dec): "gs ka jo bhi topic ho uske sambhavit MCQ usi video m" — one topic per video, its likely exam
# questions together. Each topic: (Hindi name, English prompt for its one clear 3D picture).
COMPUTED_TOPICS = {
    "m_percent": ("प्रतिशत", "3D render of a ten by ten grid of small square wooden tiles on a desk, a quarter of the tiles painted blue"),
    "m_profit": ("लाभ और हानि", "3D render of a brass weighing scale and a few fresh vegetables on a clean wooden shop counter"),
    "m_interest": ("साधारण ब्याज", "3D render of stacks of coins with a small green plant growing from them"),
    # 23 Dec: the glasses read as drinks ("does not fit a maths quiz"); now a study desk
    "m_average": ("औसत", "3D render of five stacks of plain wooden blocks of different heights on a clean study desk "
                          "beside a closed notebook and a pencil"),
    "m_train": ("चाल, समय और दूरी", "3D render of a fast Indian passenger train passing a signal pole on a track"),
    "m_work": ("समय और कार्य", "3D render of two workers building a brick wall together"),
    "m_ratio": ("अनुपात", "3D render of a balance scale with two different stacks of coins"),
    "m_lcm": ("LCM और HCF", "3D render of colourful metal gears of different sizes meshing together"),
    "m_simplify": ("सरलीकरण", "3D render of a notebook, a pencil and a calculator on a study desk"),
    "m_square": ("वर्ग और वर्गमूल", "3D render of a mosaic floor of square stone tiles seen from above"),
    "r_series": ("संख्या श्रृंखला", "3D render of a staircase of colourful wooden blocks, each step taller than the last"),
    "r_letters": ("अक्षर श्रृंखला", "3D render of colourful wooden toy blocks lined up in a row on a table"),
    "r_code": ("कोडिंग-डिकोडिंग", "3D render of an old metal padlock and a brass key on a wooden table"),
    "r_direction": ("दिशा ज्ञान", "3D render of a brass compass on a stone path in a park"),
    # 24 Dec: the balloons looked like a party, not a reasoning question (our review and Gemini)
    "r_odd": ("विषम संख्या चुनें", "four plain wooden blocks in a row on a tidy study desk, three light and one dark, soft daylight"),
    "r_position": ("वर्णमाला क्रम", "3D render of colourful wooden toy blocks on a shelf"),
    "r_age": ("आयु संबंधी प्रश्न", "3D render of a birthday cake with candles and wrapped gifts on a table"),
}
# Owner (19 Dec): "phele parvat or pathar ki puri knowledge uske baad mcq" — every topic video first teaches the
# topic, then asks. Math and Reasoning: the formulas and tricks, written here by hand (never generated).
COMPUTED_LESSONS = {
    "m_percent": ("प्रतिशत का मतलब है सौ में से कितना। 25 प्रतिशत यानी सौ में से 25, यानी एक चौथाई।",
                  "किसी संख्या का x प्रतिशत निकालने के लिए संख्या को x से गुणा करके 100 से भाग दें।",
                  "याद रखें: 50 प्रतिशत यानी आधा, 20 प्रतिशत यानी पाँचवाँ भाग, 10 प्रतिशत यानी दसवाँ भाग।",
                  "12.5 प्रतिशत यानी आठवाँ भाग, और 75 प्रतिशत यानी तीन चौथाई।",
                  "कोई संख्या 10 प्रतिशत बढ़े, तो नई संख्या पुरानी की 110 प्रतिशत होती है।"),
    "m_profit": ("लाभ = विक्रय मूल्य − क्रय मूल्य, और हानि = क्रय मूल्य − विक्रय मूल्य।",
                 "लाभ या हानि का प्रतिशत हमेशा क्रय मूल्य पर निकलता है।",
                 "लाभ प्रतिशत = लाभ × 100 ÷ क्रय मूल्य।",
                 "क्रय मूल्य 100 मानें, तो 20 प्रतिशत लाभ पर विक्रय मूल्य 120, और 20 प्रतिशत हानि पर 80 होगा।"),
    "m_interest": ("साधारण ब्याज = मूलधन × दर × समय ÷ 100।",
                   "मिश्रधन = मूलधन + ब्याज।",
                   "दर प्रति वर्ष होती है, इसलिए समय वर्षों में लें; महीने दिए हों तो 12 से भाग दें।",
                   "साधारण ब्याज में हर साल का ब्याज बराबर रहता है।"),
    "m_average": ("औसत = सभी संख्याओं का योग ÷ संख्याओं की गिनती।",
                  "उल्टा सूत्र भी याद रखें: योग = औसत × गिनती।",
                  "हर संख्या में 5 जोड़ें, तो औसत भी ठीक 5 बढ़ जाता है।",
                  "लगातार संख्याओं का औसत = पहली और आख़िरी संख्या का योग ÷ 2।"),
    "m_train": ("चाल = दूरी ÷ समय, और दूरी = चाल × समय।",
                "किमी प्रति घंटा को मीटर प्रति सेकंड बनाने के लिए 5/18 से गुणा करें।",
                "मीटर प्रति सेकंड को किमी प्रति घंटा बनाने के लिए 18/5 से गुणा करें।",
                "ट्रेन खंभा पार करे तो दूरी = ट्रेन की लंबाई; प्लेटफ़ॉर्म पार करे तो दूरी = ट्रेन + प्लेटफ़ॉर्म की लंबाई।"),
    "m_work": ("कोई काम n दिन में पूरा करे, तो एक दिन में वह काम का 1/n भाग करता है।",
               "दो लोग साथ काम करें, तो दोनों का एक दिन का काम जुड़ जाता है।",
               "A अकेले a दिन और B अकेले b दिन लें, तो साथ में a × b ÷ (a + b) दिन लगते हैं।",
               "आसान तरीका: कुल काम को दोनों के दिनों का LCM मान लें।"),
    "m_ratio": ("अनुपात बताता है कि एक मात्रा दूसरी की तुलना में कितने हिस्से है।",
                "किसी रकम को 2 और 3 के अनुपात में बाँटना हो, तो कुल 5 हिस्से बनाएँ: पहले को 2, दूसरे को 3।",
                "अनुपात के दोनों पदों को एक ही संख्या से गुणा या भाग करें, तो अनुपात नहीं बदलता।",
                "एक हिस्से का मान = कुल रकम ÷ कुल हिस्से।"),
    "m_lcm": ("LCM यानी लघुत्तम समापवर्त्य: वह सबसे छोटी संख्या जो सभी दी गई संख्याओं से पूरी कट जाए।",
              "HCF यानी महत्तम समापवर्तक: वह सबसे बड़ी संख्या जो सभी दी गई संख्याओं को पूरा काट दे।",
              "दो संख्याओं का गुणनफल = उनका LCM × HCF।",
              "घंटियाँ एक साथ कब बजेंगी, ऐसे सवालों में LCM लगता है; बराबर टुकड़ों में बाँटने में HCF।"),
    "m_simplify": ("सरलीकरण में BODMAS का क्रम: पहले कोष्ठक, फिर घात, फिर भाग और गुणा, फिर जोड़ और घटाना।",
                   "भाग और गुणा में जो पहले लिखा हो, वो पहले करें; जोड़ और घटाने में भी यही नियम।",
                   "बड़ी संख्याओं में सिर्फ़ इकाई अंक मिलाकर भी गलत विकल्प जल्दी हटाए जा सकते हैं।"),
    "m_square": ("किसी संख्या का वर्ग यानी उसे उसी से गुणा करना: 12 का वर्ग 144 है।",
                 "वर्गमूल उल्टी क्रिया है: 144 का वर्गमूल 12 है।",
                 "किसी पूर्ण वर्ग का इकाई अंक कभी 2, 3, 7 या 8 नहीं होता।",
                 "5 पर ख़त्म होने वाली संख्या का वर्ग: 35 के लिए 3 × 4 = 12, आगे 25 लगाएँ, यानी 1225।"),
    "r_series": ("संख्या श्रृंखला में सबसे पहले लगातार दो संख्याओं का अंतर देखें।",
                 "अंतर बराबर न हो, तो अंतरों का अंतर देखें, या गुणा का पैटर्न, जैसे हर बार दोगुना।",
                 "वर्ग और घन वाली श्रृंखलाएँ भी आम हैं: 1, 4, 9, 16 या 1, 8, 27, 64।",
                 "कभी दो श्रृंखलाएँ बारी-बारी चलती हैं; तब एक छोड़कर एक संख्या देखें।"),
    "r_letters": ("अक्षर श्रृंखला में हर अक्षर को उसकी जगह की संख्या में बदलें: A 1, B 2, और Z 26।",
                  "फिर संख्याओं की तरह अंतर देखें, जैसे हर बार 2 आगे या 3 पीछे।",
                  "Z के बाद गिनती फिर से A से शुरू होती है।",
                  "दो अक्षरों के पद (AB, CD) में सिर्फ़ पहला अक्षर देखें; अंतर बढ़ता हो (1, 2, 3) तो अगला अंतर एक ज़्यादा।"),
    "r_code": ("कोडिंग में देखें कि हर अक्षर वर्णमाला में कितने स्थान आगे या पीछे खिसका है।",
               "पहले दिए उदाहरण से नियम निकालें, फिर वही नियम नए शब्द पर लगाएँ।",
               "कभी शब्द उल्टा लिखा जाता है, या अक्षर उल्टी वर्णमाला से बदलते हैं: A का Z, B का Y।",
               "संख्या कोड में हर अक्षर अपनी जगह की संख्या बनता है: CAT = 3, 1, 20 यानी 3120।"),
    "r_direction": ("चार मुख्य दिशाएँ हैं: उत्तर, पूर्व, दक्षिण, पश्चिम। उत्तर की ओर मुँह हो तो दाएँ हाथ पर पूर्व होता है।",
                    "दाएँ मुड़ना यानी घड़ी की सुई की दिशा में 90 अंश घूमना, बाएँ मुड़ना यानी उल्टी दिशा में।",
                    "सबसे आसान तरीका: काग़ज़ पर हर कदम का छोटा नक्शा बनाते चलें।",
                    "मुँह की दिशा पूछी हो, तो एक दाएँ और एक बाएँ मोड़ आपस में कट जाते हैं; बचे मोड़ ही गिनें।",
                    "सीधी दूरी के लिए पाइथागोरस: कर्ण का वर्ग = लंब का वर्ग + आधार का वर्ग।"),
    "r_odd": ("विषम चुनें में देखें कि तीन संख्याओं में कौन सा गुण एक जैसा है, जो चौथी में नहीं।",
              "आम गुण हैं: सम या विषम, अभाज्य, पूर्ण वर्ग, या किसी संख्या का गुणज होना।",
              "सम संख्या 2 से पूरी कटती है, विषम नहीं कटती।",
              "अभाज्य संख्या सिर्फ़ 1 और ख़ुद से कटती है: 2, 3, 5, 7, 11, 13।"),
    "r_position": ("वर्णमाला में A का स्थान 1, M का 13 और Z का 26 है।",
                   "उल्टे क्रम में स्थान = 27 − सीधा स्थान। जैसे C सीधे क्रम में 3 और उल्टे में 24।",
                   "याद रखने का तरीका EJOTY: E 5, J 10, O 15, T 20, Y 25।",
                   "विपरीत अक्षर (A-Z, B-Y) के स्थानों का जोड़ हमेशा 27 होता है।"),
    "r_age": ("आयु के सवालों में अभी की आयु x मान लें।",
              "n साल बाद हर व्यक्ति की आयु n बढ़ती है, और n साल पहले n कम होती है।",
              "दो लोगों की आयु का अंतर कभी नहीं बदलता।",
              "अनुपात दिया हो, तो आयु 3x और 4x जैसी मान लें।",
              "योग और अंतर दिया हो, तो बड़े की आयु = (योग + अंतर) ÷ 2।"),
}
SYLLABUS = {
    "gk": (("मौलिक अधिकार", "Fundamental Rights in the Indian Constitution",
            "3D render of brass scales of justice on a wooden desk beside a thick closed leather book with a plain cover"),
           ("नीति निदेशक तत्व", "Directive Principles of State Policy", "3D render of a village school building in India with children's bicycles and a green field in front"),
           ("भारत की संसद", "Indian Parliament: Lok Sabha and Rajya Sabha",
            "3D render of a grand round parliament style building with pillars, generic, no flags"),
           ("राष्ट्रपति और उपराष्ट्रपति", "President and Vice President of India (constitutional provisions)",
            "3D render of a grand stately building with a long red carpet, generic"),
           ("सर्वोच्च न्यायालय", "Supreme Court of India (constitutional provisions)",
            "3D render of a wooden judge's gavel and brass scales of justice on a desk"),
           ("सिंधु घाटी सभ्यता", "Indus Valley Civilisation", "3D render of ancient brick city ruins with a great bath"),
           ("मौर्य साम्राज्य", "Mauryan Empire", "3D render of an ancient Indian stone pillar with a lion capital, generic"),
           ("गुप्त काल", "Gupta period", "3D render of ancient Indian gold coins and a temple"),
           ("मुगल साम्राज्य", "Mughal Empire", "3D render of a Mughal style red sandstone fort with domes"),
           ("1857 की क्रांति", "Revolt of 1857", "3D render of an old fort wall with cannons at sunset"),
           ("स्वतंत्रता आंदोलन", "Indian national movement (1885-1947)", "3D render of a spinning wheel charkha"),
           ("भारत की नदियाँ", "Rivers of India", "3D render of a wide river flowing through green Indian valleys"),
           ("पर्वत और पठार", "Mountains and plateaus of India", "3D render of snowy Himalaya peaks above green hills"),
           ("भारत की मिट्टियाँ", "Soils of India", "3D render of layers of red, black and alluvial soil with crops"),
           ("राष्ट्रीय उद्यान", "National parks and wildlife sanctuaries of India",
            "3D render of a tiger, rhino and elephant in a green forest"),
           ("सौरमंडल", "Solar system", "3D render of the solar system planets around a bright sun"),
           ("शास्त्रीय नृत्य", "Classical dances of India", "3D render of a classical dancer silhouette with ghungroo, stage lights"),
           ("लोक नृत्य और त्योहार", "Folk dances and festivals of Indian states",
            "3D render of colourful folk dancers and diyas, cartoon style"),
           ("प्रसिद्ध पुस्तकें और लेखक", "Famous books and authors", "3D render of a stack of old books with plain covers and a feather quill"),
           ("राष्ट्रीय प्रतीक", "National symbols of India", "3D render of a peacock, lotus and banyan tree together"),
           ("खेल और ट्रॉफियाँ", "Sports, trophies and terms", "3D render of a golden trophy with cricket, hockey and football balls"),
           ("बैंकिंग की मूल बातें", "Banking basics in India (RBI functions, types of banks)",
            "3D render of a grand bank building with stone columns and a heavy round vault door"),
           ("अंतरराष्ट्रीय संगठन", "International organisations (UN, WHO, IMF etc.: headquarters and founding)",
            "3D render of a globe on a round conference table in a large hall"),
           ("महाद्वीप और महासागर", "Continents and oceans", "3D render of a globe showing blue oceans and green continents")),
    "computer": (("कंप्यूटर की पीढ़ियाँ", "History and generations of computers", "3D render of an old room-size computer next to a modern laptop"),
                 ("इनपुट और आउटपुट डिवाइस", "Input and output devices", "3D render of a keyboard, mouse, monitor, printer and scanner"),
                 ("कंप्यूटर मेमोरी", "Computer memory (RAM, ROM, cache, storage units)", "3D render of RAM sticks, a hard disk and a memory chip"),
                 ("CPU और प्रोसेसर", "CPU, ALU, control unit and processor", "3D render of a glowing computer processor chip on a circuit board"),
                 ("ऑपरेटिंग सिस्टम", "Operating systems", "3D render of a laptop on a desk with a colourful abstract wallpaper on its screen"),
                 ("MS Word", "MS Word features and keyboard shortcuts", "3D render of a laptop and a keyboard on a tidy desk with a notebook and a pen"),
                 ("MS Excel", "MS Excel cells, formulas and shortcuts", "3D render of a laptop, a calculator and colourful paper bar charts on an office desk"),
                 ("इंटरनेट और ब्राउज़र", "Internet, web browser, URL, protocols", "3D render of a glowing globe connected by network lines"),
                 ("ईमेल", "E-mail terms (CC, BCC, attachments)", "3D render of paper envelopes flying out of a laptop screen"),
                 ("नेटवर्किंग", "Computer networks (LAN, MAN, WAN, topology, devices)", "3D render of computers linked to a router with cables"),
                 ("कंप्यूटर के फुल फॉर्म", "Important computer abbreviations and full forms", "3D render of a motherboard, RAM sticks, a hard disk and cables on a table"),
                 ("नंबर सिस्टम", "Number systems (binary, octal, decimal, hexadecimal)", "3D render of a glowing blue circuit board close up"),
                 ("वायरस और साइबर सुरक्षा", "Computer viruses and cyber security basics", "3D render of a laptop with a heavy padlock and chain on a desk"),
                 ("सॉफ्टवेयर के प्रकार", "Types of software", "3D render of a laptop on a desk with a colourful abstract screen")),
    "science": (("विटामिन और कमी से रोग", "Vitamins and deficiency diseases", "3D render of fruits, vegetables and vitamin capsules"),
                ("मानव रक्त", "Human blood: cells, groups, functions", "3D render of red and white blood cells flowing"),
                ("मानव हृदय", "Human heart and circulation", "3D render of a red anatomical human heart model on a biology classroom desk"),
                ("पाचन तंत्र", "Human digestive system and enzymes", "3D render of an educational model of the human digestive system"),
                ("कोशिका", "Cell: structure and organelles", "3D render of a colourful cut-open animal cell model on a biology lab desk"),
                ("प्रकाश", "Light: reflection, refraction, lenses", "3D render of a prism splitting white light into a rainbow"),
                ("ध्वनि", "Sound: speed, frequency, echo", "3D render of sound waves coming out of a speaker"),
                ("विद्युत", "Electricity: current, resistance, units", "3D render of a light bulb glowing in a simple circuit with a battery"),
                ("गति के नियम", "Newton's laws of motion", "3D render of a rocket lifting off with fire and smoke"),
                ("SI मात्रक", "SI units of physical quantities", "3D render of a ruler, stopwatch, weights and thermometer"),
                ("अम्ल, क्षार और लवण", "Acids, bases and salts; pH", "3D render of colourful chemistry flasks with liquids in a school lab"),
                ("धातु और अधातु", "Metals and non-metals", "3D render of shiny metal bars, copper wire and coal"),
                ("रोग और उनके कारक", "Human diseases and their causes (bacteria, virus)", "3D render of a microscope with germs on a slide"),
                ("पौधों में पोषण", "Photosynthesis and plant nutrition", "3D render of a green leaf with sunlight rays and water drops"),
                ("आविष्कार और आविष्कारक", "Important inventions and inventors", "3D render of a telephone, bulb and steam engine models")),
}
COMPUTED_IMAGE = {}


# Owner (19 Dec): "esa na ho ki ek topic pr he videos aaye" — a long syllabus, so a subject's topic comes back only
# after weeks (GK about 2 months, Science 6 weeks, Computer a month).
SYLLABUS["gk"] += tuple([
    ("संविधान की प्रस्तावना", "Preamble of the Indian Constitution", "3D render of an old parchment scroll tied with a red ribbon on a wooden desk"),
    ("मौलिक कर्तव्य", "Fundamental Duties in the Indian Constitution", "3D render of a small brass lamp glowing beside a closed leather book"),
    ("संविधान संशोधन", "Important amendments of the Indian Constitution", "3D render of a fountain pen resting on a thick bound book with a bookmark"),
    ("पंचायती राज", "Panchayati Raj and local self-government", "3D render of a village meeting place under a big banyan tree with stone benches"),
    ("राज्यपाल और मुख्यमंत्री", "Governor and Chief Minister (constitutional provisions)", "3D render of a grand state government building with white domes and gardens"),
    ("चुनाव आयोग", "Election Commission of India and elections", "3D render of a sealed grey ballot box on a table"),
    ("वैदिक काल", "Vedic period", "3D render of an ancient fire altar with a clay pot and palm-leaf manuscripts"),
    ("बौद्ध और जैन धर्म", "Buddhism and Jainism (origin and teachings)", "3D render of an ancient stone stupa on a green hill"),
    ("दिल्ली सल्तनत", "Delhi Sultanate", "3D render of a tall red sandstone minaret against a blue sky"),
    ("विजयनगर साम्राज्य", "Vijayanagara Empire", "3D render of ancient granite temple ruins among large boulders"),
    ("भक्ति और सूफी आंदोलन", "Bhakti and Sufi movements", "3D render of a small temple bell and an oil lamp in soft light"),
    ("गवर्नर जनरल और वायसराय", "Governors-General and Viceroys of British India", "3D render of an old colonial building with tall columns"),
    ("सामाजिक सुधार आंदोलन", "Social reform movements of 19th century India", "3D render of an old printing press with paper sheets"),
    ("गांधी युग के आंदोलन", "Gandhian movements (Non-cooperation, Civil Disobedience, Quit India)", "3D render of a wooden spinning wheel beside cotton yarn"),
    ("भारत की जलवायु और मानसून", "Climate and monsoon of India", "3D render of dark monsoon clouds over green paddy fields"),
    ("भारत के वन", "Forests of India", "3D render of a dense green tropical forest with tall trees"),
    ("भारत की झीलें", "Lakes of India", "3D render of a calm blue lake surrounded by hills"),
    ("भारत में कृषि और फसलें", "Agriculture and crops of India", "3D render of golden wheat fields and green rice fields under a clear sky"),
    ("खनिज और ऊर्जा संसाधन", "Minerals and energy resources of India", "3D render of coal and iron ore pieces beside a small mining cart"),
    ("भारत के बंदरगाह", "Major ports of India", "3D render of one large cargo ship at a calm sea port at sunrise"),
    ("भारत के पड़ोसी देश", "Neighbouring countries of India and borders", "3D render of high mountain border land with snow peaks"),
    ("विश्व की नदियाँ और मरुस्थल", "Major rivers and deserts of the world", "3D render of sand dunes in a vast desert at sunset"),
    ("पृथ्वी की आंतरिक संरचना", "Interior of the Earth and earthquakes", "3D render cross-section of the Earth showing crust, mantle and core layers"),
    ("वायुमंडल की परतें", "Layers of the atmosphere", "3D render of the Earth's atmosphere layers seen from space"),
    ("ज्वालामुखी", "Volcanoes", "3D render of an erupting volcano with glowing lava"),
    ("भारतीय अर्थव्यवस्था की मूल बातें", "Basic concepts of Indian economy (GDP, inflation, sectors)", "3D render of stacked coins and a small upward bar graph made of wood blocks"),
    ("पंचवर्षीय योजनाएँ", "Five Year Plans of India", "3D render of a planning desk with rolled blueprints and a calculator"),
    ("कर और बजट", "Taxes and the Union Budget (basic terms)", "3D render of a closed brown leather briefcase on a desk"),
    ("भारतीय रेलवे", "Indian Railways (facts and zones)", "3D render of a modern train running on tracks through green fields"),
    ("भारत के प्रमुख मंदिर और स्मारक", "Famous monuments and temples of India", "3D render of an ancient carved stone temple at sunrise"),
    ("भारत के लोक संगीत और वाद्य", "Musical instruments of India", "3D render of a sitar and a tabla set on a carpet"),
    ("भारत रत्न और पुरस्कार", "Bharat Ratna and national awards (facts)", "3D render of a golden medal on a velvet cushion"),
    ("भारत के प्रथम व्यक्ति", "Firsts in India (first Indian to achieve...)", "3D render of a golden trophy with the number one shape"),
    ("भारत के राज्य और राजधानियाँ", "States and capitals of India", "3D render of a large old government secretariat building with gardens"),
    ("विश्व के देश और राजधानियाँ", "Countries, capitals and currencies of the world", "3D render of a spinning globe on a wooden stand"),
    ("महत्वपूर्ण दिवस", "Important national and international days", "3D render of a desk calendar with a red circle marked on one date"),
])
SYLLABUS["computer"] += tuple([
    ("कंप्यूटर के प्रकार", "Types of computers (super, mainframe, mini, micro)", "3D render of a large supercomputer room with server racks"),
    ("स्टोरेज डिवाइस", "Storage devices (HDD, SSD, pen drive, CD)", "3D render of a hard disk, an SSD and a pen drive on a desk"),
    ("कीबोर्ड शॉर्टकट", "Common keyboard shortcuts (Ctrl, Alt combinations)", "3D render of a computer keyboard close-up"),
    ("MS PowerPoint", "MS PowerPoint features and shortcuts", "3D render of a projector screen in a meeting room"),
    ("डेटाबेस (DBMS)", "Database management system basics (tables, keys, SQL)", "3D render of glowing database cylinders connected by lines"),
    ("प्रोग्रामिंग भाषाएँ", "Programming languages and translators (compiler, interpreter)", "3D render of a laptop with colourful code blocks floating above"),
    ("क्लाउड कंप्यूटिंग", "Cloud computing basics", "3D render of a soft white cloud above connected computers"),
    ("कृत्रिम बुद्धिमत्ता", "Artificial intelligence basics", "3D render of a glowing chip shaped like a brain"),
    ("मोबाइल और वायरलेस तकनीक", "Mobile and wireless technology (Wi-Fi, Bluetooth, 4G, 5G)", "3D render of a smartphone with wireless signal waves"),
    ("डिजिटल इंडिया और ई-गवर्नेंस", "Digital India and e-governance services (UPI, DigiLocker basics)", "3D render of a smartphone showing a payment success tick"),
    ("फ़ाइल फॉर्मेट और एक्सटेंशन", "File formats and extensions", "3D render of colourful document file icons"),
    ("लॉजिक गेट्स", "Logic gates and Boolean basics", "3D render of electronic circuit board with glowing paths"),
    ("कंप्यूटर के जनक और आविष्कार", "Fathers of computing and important inventions", "3D render of an antique mechanical calculating machine"),
    ("साइबर कानून और अपराध", "Cyber crime types and IT Act basics", "3D render of a padlock on a laptop keyboard"),
    ("वेब तकनीक (HTML, वेबसाइट)", "Web technology basics (HTML, website, domain, server)", "3D render of a laptop showing a simple web page layout"),
    ("ऑपरेटिंग सिस्टम कमांड", "Windows and Linux basic commands and features", "3D render of a computer screen with a dark terminal window"),
])
SYLLABUS["science"] += tuple([
    ("मानव कंकाल तंत्र", "Human skeletal system", "3D render of a human skeleton model in a science lab"),
    ("तंत्रिका तंत्र और मस्तिष्क", "Human nervous system and brain", "3D render of a human brain model"),
    ("श्वसन तंत्र", "Human respiratory system", "3D render of human lungs model"),
    ("उत्सर्जन तंत्र", "Human excretory system (kidney)", "3D render of a human kidney model"),
    ("अंतःस्रावी ग्रंथियाँ और हार्मोन", "Endocrine glands and hormones", "3D render of a human body model highlighting glands"),
    ("आनुवंशिकता", "Heredity and genetics (DNA, chromosomes)", "3D render of a DNA double helix"),
    ("पादप जगत", "Plant kingdom classification", "3D render of different plants: fern, moss, flowering plant"),
    ("जंतु जगत", "Animal kingdom classification", "3D render of a group of animals: fish, frog, bird, lion"),
    ("पारिस्थितिकी तंत्र", "Ecosystem and food chain", "3D render of a pond ecosystem with plants, fish and birds"),
    ("पर्यावरण प्रदूषण", "Environmental pollution and its effects", "3D render of factory chimneys emitting smoke over a river"),
    ("ऊष्मा और तापमान", "Heat and temperature (scales, transfer)", "3D render of a thermometer beside a steaming kettle"),
    ("कार्य, ऊर्जा और शक्ति", "Work, energy and power", "3D render of a pulley lifting a heavy block"),
    ("गुरुत्वाकर्षण", "Gravitation", "3D render of an apple falling near the Earth with the Moon in the sky"),
    ("चुंबकत्व", "Magnetism", "3D render of a horseshoe magnet attracting iron filings"),
    ("दाब और तरल", "Pressure and fluids (Archimedes, Pascal)", "3D render of a ship floating on water"),
    ("परमाणु संरचना", "Structure of the atom", "3D render of an atom model with electrons orbiting a nucleus"),
    ("आवर्त सारणी", "Periodic table basics", "3D render of colourful element blocks arranged in a grid"),
    ("रासायनिक अभिक्रियाएँ", "Chemical reactions and equations", "3D render of laboratory flasks with colourful liquids bubbling"),
    ("कार्बन और उसके यौगिक", "Carbon and its compounds", "3D render of a diamond beside a piece of graphite"),
    ("दैनिक जीवन में रसायन", "Chemistry in daily life (soaps, fertilisers, plastics)", "3D render of soap bars and detergent bottles"),
    ("रेडियोधर्मिता और नाभिकीय ऊर्जा", "Radioactivity and nuclear energy", "3D render of a nuclear power plant cooling tower"),
    ("अंतरिक्ष और उपग्रह", "Space science and satellites (basic)", "3D render of a satellite orbiting the Earth"),
    ("मानव रोग प्रतिरोधक क्षमता", "Immunity and vaccines", "3D render of a vaccine vial and syringe on a tray"),
    ("पोषण और संतुलित आहार", "Nutrition and balanced diet", "3D render of a plate with vegetables, fruits, grains and milk"),
    ("तरंगें और विद्युत चुंबकीय स्पेक्ट्रम", "Waves and electromagnetic spectrum", "3D render of a rainbow spectrum coming out of a glass prism"),
])


# Owner (20 Dec): state GK ("राज्य दर्शन" is the biggest breakout in Hindi exam prep, vidIQ 20 Dec). Every state
# in three topics, woven into GK so a state topic comes every other day.
from itertools import zip_longest

# 28 states and 3 union territories
STATE_GK = (
    ("उत्तर प्रदेश", "Uttar Pradesh", ("3D render of an ancient sandstone Buddhist stupa with green lawns",
                                       "3D render of the meeting point of two wide rivers at sunrise with small boats",
                                       "3D render of a white marble domed mausoleum by a river at sunrise")),
    ("बिहार", "Bihar", ("3D render of ancient red brick university ruins with green lawns",
                        "3D render of a wide river with sand banks and green fields",
                        "3D render of a clay pot painted in colourful Madhubani folk art patterns")),
    ("मध्य प्रदेश", "Madhya Pradesh", ("3D render of ancient sandstone temples with intricate carvings",
                                        "3D render of a river flowing through a gorge of white marble rocks",
                                        "3D render of a tiger walking in a green central Indian forest")),
    ("राजस्थान", "Rajasthan", ("3D render of a massive hill fort on a rocky ridge",
                              "3D render of golden sand dunes with camels at sunset",
                              "3D render of a pink sandstone palace facade with many small windows")),
    ("छत्तीसगढ़", "Chhattisgarh", ("3D render of ancient brick temple ruins in a forest",
                                   "3D render of a wide waterfall falling over a rocky ledge in a forest",
                                   "3D render of tribal metal craft figurines on a wooden table")),
    ("झारखंड", "Jharkhand", ("3D render of an old stone temple on a forested hill",
                             "3D render of a waterfall on a rocky forest plateau",
                             "3D render of pieces of coal, iron ore and mica on a wooden table")),
    ("उत्तराखंड", "Uttarakhand", ("3D render of an old stone mountain temple below snowy peaks",
                                  "3D render of a river flowing through a deep green mountain valley",
                                  "3D render of a meadow full of wild flowers below snowy mountains")),
    ("हरियाणा", "Haryana", ("3D render of an ancient battlefield plain with a big old banyan tree",
                            "3D render of wide golden wheat fields with a tube well",
                            "3D render of a wrestling ring of soft red earth in a village")),
    ("महाराष्ट्र", "Maharashtra", ("3D render of ancient rock-cut caves with carved pillars",
                                   "3D render of green hills of the Western Ghats in the monsoon",
                                   "3D render of a hill fort on the Sahyadri mountains")),
    ("गुजरात", "Gujarat", ("3D render of an ancient stepwell with carved stone pillars",
                           "3D render of a white salt desert under a blue sky",
                           "3D render of lions resting in a dry deciduous forest")),
    ("पंजाब", "Punjab", ("3D render of a golden domed shrine beside a calm pool of water",
                         "3D render of green wheat and mustard fields with a canal",
                         "3D render of village folk dancers in colourful turbans at a harvest fair")),
    ("हिमाचल प्रदेश", "Himachal Pradesh", ("3D render of an old wooden pagoda style mountain temple among deodar trees",
                                             "3D render of a snowy mountain pass above a green valley with a river",
                                             "3D render of apple orchards on terraced hill slopes")),
    ("पश्चिम बंगाल", "West Bengal", ("3D render of old terracotta brick temples with carved walls",
                                       "3D render of a mangrove delta forest with a tiger at the water's edge",
                                       "3D render of tea gardens on misty green hills")),
    ("ओडिशा", "Odisha", ("3D render of an ancient stone temple shaped like a giant chariot with carved wheels",
                         "3D render of a large blue coastal lagoon with small fishing boats",
                         "3D render of colourful applique craft cloth hangings on a wall")),
    ("असम", "Assam", ("3D render of an old brick amphitheatre pavilion with a curved roof",
                      "3D render of a one-horned rhinoceros in tall grassland by a wide river",
                      "3D render of tea gardens with workers and shade trees")),
    ("केरल", "Kerala", ("3D render of an old wooden palace with sloping tiled roofs",
                        "3D render of calm backwaters with a houseboat and coconut palms",
                        "3D render of a classical dancer with a painted green face and a large headdress")),
    ("तमिलनाडु", "Tamil Nadu", ("3D render of a tall carved South Indian temple gateway tower",
                                "3D render of a rocky seashore where three seas meet at sunrise",
                                "3D render of a classical dancer in a silk costume in a temple hall")),
    ("कर्नाटक", "Karnataka", ("3D render of ancient stone temple ruins among giant boulders",
                              "3D render of a tall waterfall in the green Western Ghats",
                              "3D render of sandalwood carvings and silk saris on a wooden table")),
    ("आंध्र प्रदेश", "Andhra Pradesh", ("3D render of an ancient Buddhist stupa ruin on a hill",
                                         "3D render of a wide river delta with green rice fields",
                                         "3D render of a hand painted kalamkari cloth with natural colours")),
    ("तेलंगाना", "Telangana", ("3D render of an old four arched stone monument in an open square",
                               "3D render of a rocky plateau with a large lake",
                               "3D render of colourful handwoven ikat silk fabric")),
    ("गोवा", "Goa", ("3D render of an old white church with a red tiled roof",
                     "3D render of a sandy beach with coconut palms and the sea",
                     "3D render of a colourful carnival parade on a street")),
    ("सिक्किम", "Sikkim", ("3D render of a Buddhist monastery with prayer flags on a mountain",
                           "3D render of a high glacial lake below snowy mountains",
                           "3D render of colourful orchids and rhododendrons on a hillside")),
    ("अरुणाचल प्रदेश", "Arunachal Pradesh", ("3D render of a large hilltop monastery among pine forests",
                                               "3D render of a wide river flowing out of misty mountains",
                                               "3D render of tribal bamboo houses in a green valley")),
    ("नागालैंड", "Nagaland", ("3D render of a traditional carved wooden village gate on a hill",
                              "3D render of green rolling hills covered in mist",
                              "3D render of tribal dancers in feather headgear at a festival")),
    ("मणिपुर", "Manipur", ("3D render of an old fort gate with a pair of dragon statues",
                           "3D render of a lake with floating round islands of vegetation",
                           "3D render of a classical dancer in a stiff round mirrored skirt")),
    ("मिज़ोरम", "Mizoram", ("3D render of a hill town of houses on steep green slopes",
                             "3D render of blue hills layered in the distance with bamboo forests",
                             "3D render of a bamboo dance with people tapping long bamboo poles")),
    ("त्रिपुरा", "Tripura", ("3D render of a white palace with domes beside a lake",
                              "3D render of rock carvings on a forested hillside",
                              "3D render of bamboo and cane craft baskets on a table")),
    ("मेघालय", "Meghalaya", ("3D render of an old stone monolith site on a green hill",
                             "3D render of a living root bridge over a clear forest stream",
                             "3D render of misty green hills and waterfalls in heavy rain")),
    ("दिल्ली", "Delhi", ("3D render of a tall red sandstone victory tower with carved bands",
                         "3D render of a river flowing past a city with green ridges",
                         "3D render of a grand arch war memorial on a wide avenue at dusk")),
    ("जम्मू-कश्मीर", "Jammu and Kashmir", ("3D render of an old stone temple ruin in a mountain meadow",
                                             "3D render of a calm lake with wooden houseboats and snowy mountains",
                                             "3D render of a hand woven carpet and a soft shawl on a wooden table")),
    ("लद्दाख", "Ladakh", ("3D render of a white Buddhist monastery on a dry rocky hill",
                          "3D render of a high blue lake in a cold desert with bare mountains",
                          "3D render of a double humped camel in a cold sand desert")),
)
_STATE_PARTS = (("इतिहास", "history, ancient sites and freedom movement"),
                ("भूगोल और नदियाँ", "geography, rivers, climate, forests and resources"),
                ("कला, संस्कृति और पर्यटन", "art, culture, festivals, dances and tourist places"))
_STATE_TOPICS = tuple((f"{hi}: {_STATE_PARTS[k][0]}", f"{en} GK: {_STATE_PARTS[k][1]}", pics[k])
                      for k in range(3) for hi, en, pics in STATE_GK)      # every state's history first, and so on
SYLLABUS["gk"] = tuple(x for pair in zip_longest(SYLLABUS["gk"], _STATE_TOPICS) for x in pair if x)   # one general, one state, until both are used


def topic_of_day(subject, day):
    """The topic for this subject on this day: the syllabus in turn (a new topic every day for weeks).
    Returns (Hindi name, English topic or maker name, English picture prompt)."""
    from datetime import date
    n = date.fromisoformat(str(day)).toordinal() if re.match(r"\d{4}-\d\d-\d\d$", str(day)) else sum(map(ord, str(day)))
    if subject in SYLLABUS:
        return SYLLABUS[subject][n % len(SYLLABUS[subject])]
    makers = MATH if subject == "math" else REASONING
    maker = makers[n % len(makers)].__name__
    name, image = COMPUTED_TOPICS[maker]
    return name, maker, image


NEW_TOPIC = """Suggest one new topic of {subject} for Indian government job exams (SSC, Railway, Banking, state exams):
a topic that standard school books (NCERT classes 6 to 12) teach and these exams often ask, and that is NOT one of
these topics already made: {used}.
Reply only JSON: {{"hi": "the topic's Hindi name, at most 5 words", "en": "the topic in English",
"picture": "3D render of one object or scene that shows the topic; no people, no text, no maps, no flags"}}"""
NEW_TOPIC_SUBJECT = {"gk": "general knowledge (Indian polity, history, geography, economy, culture)",
                     "computer": "computer awareness", "science": "general science (physics, chemistry, biology)"}


def fresh_topic(subject, day, used, ask=None):
    """Owner (19 Dec): a topic once made never comes again (Current Affairs is new every day anyway).
    used: [(key, Hindi name, date)] of the topics already made in this subject. The syllabus in turn from today's
    place, skipping every used topic; when the whole syllabus is done, Gemini suggests a new topic that is not used.
    None: no new topic today (the subject waits). Maths and Reasoning have a fixed set of trick types: when all
    are done, the one made longest ago comes back, with new numbers."""
    names = {_norm(u[1]) for u in used} | {_norm(u[0]) for u in used}
    fresh = lambda t: _norm(t[0]) not in names and _norm(t[1]) not in names
    if subject in SYLLABUS:
        start = SYLLABUS[subject].index(topic_of_day(subject, day))
        ordered = SYLLABUS[subject][start:] + SYLLABUS[subject][:start]
        for t in ordered:
            if fresh(t):
                return t
        if ask is None:
            return None
        listed = "; ".join(sorted({f"{u[1]} ({u[0]})" for u in used}))[-6000:]
        for _ in range(2):
            raw = _ask_json(ask, NEW_TOPIC.format(subject=NEW_TOPIC_SUBJECT[subject], used=listed))
            if not isinstance(raw, dict):
                continue
            t = (str(raw.get("hi", "")).strip(), str(raw.get("en", "")).strip(), str(raw.get("picture", "")).strip())
            if t[0] and t[1] and len(t[0]) <= 40 and len(t[1]) <= 120 and fresh(t):
                return t if t[2].startswith("3D render of") else (t[0], t[1], f"3D render of {t[1]}, one clear object")
        return None
    first = topic_of_day(subject, day)
    makers = [m.__name__ for m in (MATH if subject == "math" else REASONING)]
    start = makers.index(first[1])
    for maker in makers[start:] + makers[:start]:
        name, image = COMPUTED_TOPICS[maker]
        if fresh((name, maker)):
            return name, maker, image
    last = {}
    for key, name, when in used:
        last[key] = max(last.get(key, ""), when)
    maker = min(makers, key=lambda m: (last.get(m, ""), makers.index(m)))
    name, image = COMPUTED_TOPICS[maker]
    return name, maker, image


def computed(subject, n, seed, maker=None):
    """n checked Math or Reasoning questions of one topic (maker), or of mixed kinds; the same for the same seed."""
    rng = random.Random(f"{seed}-{subject}")
    makers = list(MATH if subject == "math" else REASONING)
    if maker:
        makers = [m for m in makers if m.__name__ == maker]
    rng.shuffle(makers)
    out, seen, k = [], set(), 0
    while len(out) < n and k < n * 20:
        maker = makers[k % len(makers)]
        k += 1
        try:
            q = maker(rng)
        except ValueError:
            continue
        key = (q["q"], tuple(sorted(q["options"])))
        # 22 Dec: "तो STAR को क्या लिखा जाएगा?" three times in one class; one question per asked part and answer
        asked = ("asked", q["q"].rsplit(" तो ", 1)[-1]) if " तो " in q["q"] else ("asked", q["q"])
        right = ("answer", maker.__name__, str(q["options"][q["answer"]]))
        if key not in seen and asked not in seen and right not in seen and len(set(q["options"])) == 4:
            seen |= {key, asked, right}
            q["topic"], q["image"] = COMPUTED_TOPICS[maker.__name__]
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
Cover the facts of this topic that exams ask most often (the likely questions a student must know), each
question about a different fact of the same topic.
Rules:
- Only well-established textbook facts with one clearly correct answer that every standard book agrees on.
  No current events, no dates that change, no "latest" or "current" office holders, nothing disputed.
- Exactly 4 short options, all of the same type, only one correct. English technical terms may stay in English.
- "explain": one short Hindi sentence that says why the answer is right.
- The question must never contain or spell out its answer, in any script.
- Write only Devanagari and English letters (no Gujarati, Bengali or other scripts).
- Mix easy and medium questions. Never repeat any of these: {used}
Reply only JSON: {{"questions": [{{"q": "...", "options": ["...", "...", "...", "..."], "answer": 0, "explain": "..."}}]}}"""
CHECK = """You are a strict examiner. Answer each multiple-choice question below. If a question has no single
clearly correct option, or two options could be right, or the question itself names or gives away the answer (in
any script or spelling), answer -1 for it.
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
- The question must never name the answer, in any script (23 Dec: "स्पेसएक्स स्टारशिप ... किस कंपनी ने?" →
  SpaceX is a giveaway). Write only Devanagari and English letters.
- "answer_en": the correct answer as it is written in the evidence (English or Hindi, exactly as there).
- "explain": one Hindi sentence with the fact, ending with "(स्रोत: <publisher>)".
- "headline": a short, lively Hindi news headline in your own words (6-14 words), like a TV news strip, that
  states the answer exactly as the correct option writes it. Only facts from the story; no exaggeration.
- "category": one of: {categories}.
- "image": an English prompt for ONE clear, bright, realistic photograph that shows the subject of the story
  symbolically (objects, places, nature, buildings in general). NEVER a real or recognisable person, NEVER a map,
  flag, logo, text, letters or numbers, nothing violent.
Reply only JSON: {{"questions": [{{"story": <story number>, "q": "...", "options": ["..."], "answer": 0,
"answer_en": "...", "evidence": "...", "explain": "...", "headline": "...", "category": "...", "image": "..."}}]}}"""
CA_CATEGORIES = ("राष्ट्रीय", "अंतरराष्ट्रीय", "अर्थव्यवस्था", "योजना", "अंतरिक्ष", "विज्ञान-तकनीक", "पर्यावरण", "रक्षा",
                 "खेल", "पुरस्कार", "नियुक्ति", "रिपोर्ट-रैंकिंग")


def _ask_json(ask, prompt, key=None):
    """Gemini's JSON reply as a dict. 22 Dec: a reply that is a bare list (the Computer questions came as [...])
    is taken as the list the prompt asked for under `key`, instead of failing with AttributeError."""
    text = ask(prompt)
    text = re.sub(r"```(?:json)?", "", text or "").strip()
    try:
        got = json.loads(text)
    except ValueError:
        m = re.search(r"\{.*\}", text, re.S)
        try:
            got = json.loads(m.group(0)) if m else {}
        except ValueError:
            got = {}
    if isinstance(got, list):
        return {key: got} if key else {}
    return got if isinstance(got, dict) else {}


# 23 Dec: Gemini wrote "रंध્ર" (Gujarati letters inside a Hindi word); they showed broken on screen
# 24 Dec: a Thai letter in "मानसू\u0e19" showed as an empty box; anything not Hindi, English, numbers or maths signs
FOREIGN_SCRIPT = re.compile(r"[^\x00-\u024f\u0370-\u03ff\u0900-\u097f\u1e00-\u1eff\u2000-\u22ff\u2460-\u24ff"
                            r"\ua8e0-\ua8ff\u20b9]")


def gives_away(text, answer):
    """The question names its own answer (23 Dec: "स्पेसएक्स स्टारशिप ... किस कंपनी ने" → SpaceX)."""
    words = lambda t: " ".join(re.sub(r"[^\w\u0900-\u097f]+", " ", str(t).lower()).split())
    a = words(re.sub(r"\(.*?\)", "", answer))
    return len(a) >= 3 and f" {a} " in f" {words(text)} "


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
    if any(FOREIGN_SCRIPT.search(t) for t in options + [text, str(q.get("explain", ""))]):
        return None
    if gives_away(text, options[answer]) or gives_away(text, str(q.get("answer_en", "") or "")):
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
    got = _ask_json(ask, CHECK.format(items=items), "answers").get("answers", [])
    keep = []
    for q, a in zip(questions, got):
        try:
            if int(a) == q["answer"]:
                keep.append(q)
        except (TypeError, ValueError):
            pass
    return keep


def written(subject, n, ask, used=(), topic=None, taught=()):
    """n Gemini questions for GK, Computer or Science that pass the blind check (asks twice at most).
    topic: (Hindi name, English topic, picture prompt) — all questions on that one topic."""
    out = []
    what = f"{topic[1]} ({topic[0]})" if topic else TOPICS[subject]
    if taught:                                 # the video teaches these first: the questions test them
        what += ("\nThe video first teaches these facts; most questions should test them (other likely exam facts "
                 "of the same topic are fine too):\n" + "\n".join(f"- {f}" for f in taught))
    for _ in range(2):
        raw = _ask_json(ask, WRITE.format(n=n + 3, topic=what,
                                          used="; ".join(list(used)[-80:] + [q["q"] for q in out]) or "none"), "questions")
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
        if topic:
            q["topic"], q["image"] = topic[0], topic[2]
    return out[:n]


# ---------------- the lesson before the questions (GK, Computer, Science) ----------------
LESSON = """Teach the whole topic "{topic}" for Indian government job exams (SSC, Railway, Banking, state exams) in
{k} key facts, in simple spoken Hindi (Devanagari), like a good teacher: from the basics to the facts exams ask most
often, in an order that tells the topic like a lesson. Cover every part of the topic that the standard school books
(NCERT classes 6 to 12 and state board books) teach about it: what it is, its kinds, how it works, examples, India,
and the facts exams ask. Write everything in your own words. English technical terms and names may stay in English.
Rules:
- Each fact one or two short sentences, at most 28 words, easy to read aloud.
- "easy": the same fact made easy, as a teacher explains it to a class 8 student: a simple example from daily
  life, a comparison or a way to remember it, at most 30 words, in spoken Hindi. It must stay correct.
- Only well-established textbook facts that every standard book agrees on. No current events, no "latest"
  records or office holders, no figures that change every year, nothing disputed.
- "en": the fact and its easy explanation in English, for checking.
- "intro": the topic introduced in two short spoken sentences (at most 40 words, Hindi): what it is and why it
  matters for exams, so a student knows what the lesson covers. "intro_en": the same in English.
- "hook": one short question (at most 14 words, Hindi) that makes a student curious about this topic, and its
  true answer (at most 25 words, Hindi), taken from the facts. Surprising is good; exaggeration, false claims,
  "99% fail" or scare words are not. "hook_en": question and answer in English.
Reply only JSON: {{"intro": "...", "intro_en": "...", "facts": [{{"hi": "...", "easy": "...", "en": "..."}}],
"hook": {{"q": "...", "a": "..."}}, "hook_en": "..."}}"""
FACT_CHECK = """You are a strict examiner checking a lesson for Indian government job exams. For each statement,
answer true only if it is fully correct by standard textbooks (NCERT level), including every name, number and
place in it. Answer false if any part is wrong, doubtful, outdated or disputed.
{items}
Reply only JSON: {{"ok": [true or false, one per statement, in order]}}"""
LESSON_FACTS = 12        # the whole topic: the website shows all, a Short teaches 5 of them, the long video 8
COMPUTED_HOOK = "{topic} का सवाल 10 सेकंड में? ये ट्रिक देखिए!"


def lesson_plus(ask, topic, k=LESSON_FACTS):
    """The whole topic, checked: {"facts": [Hindi facts], "easy": [the same made easy, or ""], "hook": {"q", "a"}
    or None}. Every fact (with its easy explanation) and the hook pass a separate examiner check; fewer than four
    good facts → no lesson (the video then only asks)."""
    if topic[1] in COMPUTED_LESSONS:
        facts = list(COMPUTED_LESSONS[topic[1]])
        return {"facts": facts, "easy": [""] * len(facts), "hook": {"q": COMPUTED_HOOK.format(topic=topic[0]), "a": ""}}
    none = {"facts": [], "easy": [], "hook": None}
    raw = _ask_json(ask, LESSON.format(topic=f"{topic[1]} ({topic[0]})", k=k))
    if not isinstance(raw, dict):
        return none
    facts = []
    for f in raw.get("facts", []):
        try:
            hi, easy, en = str(f["hi"]).strip(), str(f.get("easy", "")).strip(), str(f.get("en", "")).strip()
        except (KeyError, TypeError, AttributeError):
            continue
        if hi and len(hi) <= 240 and hi not in (x[0] for x in facts):
            facts.append((hi, easy if len(easy) <= 260 else "", en or hi))
    if not facts:
        return none
    hook = raw.get("hook") if isinstance(raw.get("hook"), dict) else {}
    hook = {"q": str(hook.get("q", "")).strip(), "a": str(hook.get("a", "")).strip()}
    has_hook = bool(hook["q"] and hook["a"] and len(hook["q"]) <= 120 and len(hook["a"]) <= 220)
    items = [f"{i + 1}. {en}" for i, (hi, easy, en) in enumerate(facts)]
    if has_hook:
        items.append(f"{len(items) + 1}. {str(raw.get('hook_en') or hook['q'] + ' ' + hook['a'])}")
    intro = str(raw.get("intro", "")).strip()
    if not 10 <= len(intro) <= 300:
        intro = ""
    if intro:                                   # checked like a fact: the last item
        items.append(f"{len(items) + 1}. {str(raw.get('intro_en') or intro)}")
    ok = _ask_json(ask, FACT_CHECK.format(items="\n".join(items)), "ok").get("ok", [])
    good = [(hi, easy) for (hi, easy, en), y in zip(facts, ok) if y is True][:k]
    if len(good) < 4:
        return none
    hook_ok = has_hook and len(ok) > len(facts) and ok[len(facts)] is True
    intro_ok = bool(intro) and len(ok) == len(items) and ok[-1] is True
    return {"facts": [g[0] for g in good], "easy": [g[1] for g in good], "hook": hook if hook_ok else None,
            "intro": intro if intro_ok else ""}


def lesson(ask, topic, k=LESSON_FACTS):
    """The topic taught in up to k checked facts (Hindi); see lesson_plus."""
    return lesson_plus(ask, topic, k)["facts"]


def _norm(t):
    return re.sub(r"\W+", " ", str(t).lower()).strip()


def current(stories, n, ask):
    """Current Affairs questions whose answer is quoted from a verified story."""
    if not stories:
        return []
    listed = "\n".join(f"[{i + 1}] ({', '.join(s['publishers'][:3])}) {s['text'][:700]}" for i, s in enumerate(stories[:25]))
    raw = _ask_json(ask, CA_WRITE.format(stories=listed, n=n + 3, categories=", ".join(CA_CATEGORIES)), "questions")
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
        q["topic"] = q["category"]
        image = re.sub(r"\s+", " ", str(x.get("image", ""))).strip()[:300]
        if image and not re.search(r"\b(map|flag|logo|text|portrait|minister|president|prime minister|face)\b", image, re.I):
            q["image"] = image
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
