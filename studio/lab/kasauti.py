"""The owner's gate (25 Dec: "make criteria; only a video that passes them becomes public"). Eleven points, all must hold; numbers, not opinions, where a number exists.
pass.json -> "short.mp4" -> "kasauti": {...}.  python studio/lab/kasauti.py FOLDER   (exit 1 = nothing is uploaded)"""
import difflib, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
YES = {"hook": "a question or surprise is seen and heard in the first two seconds, no fault of the viewer named", "own_voice": "the people in the picture speak themselves, lips move, no voice from outside",
       "motion": "people really move (or, without people, the pictures change every few seconds)", "same_faces": "same face, body and clothes in every scene, hands and eyes right",
       "continuity": "studio/lab/tools/scene_check.py says ok (or no people talk in it): nobody vanishes, sits then stands, or speaks without being seen",
       "feelings": "face and voice fit the moment of the story", "text": "every caption right, no empty boxes, no face covered", "honest": "no fear, no false promise, title says what the video holds",
       "ending": "a question or a reason to comment and come back at the end"}
def told(p):            # 29 Dec, gold film: 4 of 6 won, 2 equal, none lost (.67). He was told exactly that, before it went public, saw the film and said yes. Only then, only for that one film, never when a round was lost.
    o = p.get("owner_duel") or {}; d = (p.get("kasauti") or {}).get("duel") or {}
    return bool(o.get("told") and o.get("words") and o.get("lost") == 0 and d.get("better", 0) * 2 > d.get("of", 0) >= 4)
def missing(k, seen=False):
    # The owner may wave own_voice and motion himself, for one video he has seen: "owner_ok": {"points": [...], "words": "what he wrote"}. Nothing else can be waved.
    o = k.get("owner_ok") or {}; waved = [p for p in o.get("points", []) if p in ("own_voice", "motion") and o.get("words")]
    bad = [f"{n}: {why}" for n, why in YES.items() if k.get(n) is not True and n not in waved]
    if (k.get("demand") or {}).get("views", 0) < 100_000 or not (k.get("demand") or {}).get("id"): bad.append("demand: a video of this kind with 100,000 views or more is named")
    if k.get("hearing", 0) < 9 or k.get("wrong_words", 1): bad.append("hearing: 9 of 10 or more and no wrong word")
    d = k.get("duel") or {}
    if not seen and (d.get("of", 0) < 4 or d.get("better", 0) / max(1, d.get("of", 0)) < .75): bad.append("duel: better in at least 3 of 4 blind rounds beside much seen videos")
    if k.get("sources") != "own story" and len(k.get("sources") or []) < 2: bad.append("sources: two trusted sources (or \"own story\")")
    return bad
def model(p):           # 27 Dec, owner: "why did you let two videos pass that were no match?" The spider film lost 1 of 6 beside the model channel and he was not told before it went public.
    if p.get("script") in BEFORE_CARD - {"2026-12-28-chhipkali.txt"} or p.get("channel") == "sanatan" and "rashifal" in str(p.get("kind", "")): return []      # the Rashifal stays as it is, his word
    m = p.get("model") or {}; n, of = m.get("better", 0), m.get("of", 0)
    if of < 4: return ["model: at least 4 blind rounds beside the channel he named (QUALITY.md), written as better/of"]
    if n / of < .75 and not told(p): return [f"model: only {n} of {of} beside the channel he named; repair it. Owner, 27 Dec: no video may be weaker than theirs; only he himself, after he was told the numbers (owner_duel)"]
    return []
def scenes(p):          # 27 Dec, owner: "look at every single thing closely, which hand is raised and which is not": one line per scene, written after looking at its frames
    if p.get("script") in BEFORE_CARD - {"2026-12-28-chhipkali.txt"}: return []
    L = p.get("scenes") or []; bad = []; t = 0
    if not L: return ["scenes: the list of all scenes: from, to, seen, hands (which hand does what, or: no people), moves, ok"]
    for x in L:
        w = f"scene {x.get('from')}-{x.get('to')} s"
        if x.get("from", 99999) - t > .3 or x.get("to", 0) <= x.get("from", 0): bad.append(w + ": a hole in the list")
        t = x.get("to", 0)
        for k in ("seen", "hands", "moves"):
            if len(str(x.get(k, "")).split()) < 2: bad.append(f"{w}: {k} is not written")
        if x.get("ok") is not True: bad.append(w + ": not right yet")
    if t < p.get("seconds", 99999) - .5: bad.append("scenes: the list ends before the film (\"seconds\" = length of the film)")
    return bad
def lines(t): return [x.strip() for x in re.split(r"[।!?\n]|\.\.\.", t) if len(x.split()) > 3 and not x.strip().startswith("#")]
def owner(p, ch):       # 26 Dec, owner: "you forget my parameters, so every video will have a mistake": each of them needs a written finding, and no sentence may stand in an older script
    rules = json.loads((HERE / "owner_rules.json").read_text()); rules = {**rules["all"], **rules.get(ch, {})}; o = p.get("owner") or {}
    bad = [f"owner's parameter without a finding, {k}: {why}" for k, why in rules.items() if len(str(o.get(k, "")).split()) < 4]
    f = HERE / "scripts" / ch / str(p.get("script", "-"))
    if not f.is_file(): return bad + ["script: the spoken text as a file in studio/lab/scripts/" + ch]
    new = lines(f.read_text())
    for g in sorted(f.parent.glob("*.txt")):
        if g.name == f.name: continue
        for a in new:
            for b in lines(g.read_text()):
                if difflib.SequenceMatcher(None, a.split(), b.split()).ratio() > .6: bad.append(f"line used before ({g.name}): {a} ~ {b}")
    for i, a in enumerate(new):
        if a in new[:i]: bad.append("line twice in the same video: " + a)
    return bad
MARKS = {"hook": 15, "story": 15, "picture": 20, "voice": 15, "edit": 10, "music": 5, "title": 10, "ending": 10}
BEFORE_CARD = {"2026-12-27-kal28.txt", "2026-12-27-makdi-jaal.txt", "2026-12-27-roti.txt", "2026-12-28-chhipkali.txt"}      # yes of the owner came before the card existed
def card(p):            # 27 Dec, owner said yes to five additions: marks of 100, 3 titles and 2 thumbnails, why this subject, at most 2 rounds of repair, a week's calendar (daily/calendar.md)
    if p.get("script") in BEFORE_CARD: return []
    c = p.get("card") or {}; m = c.get("marks") or {}; bad = []; got = 0; heard = (p.get("kasauti") or {}).get("hearing", 0)
    for k, top in MARKS.items():
        x = m.get(k) or {}; g = x.get("got", -1); got += max(g, 0)
        if not 0 <= g <= top: bad.append(f"card, {k}: marks 0 to {top}")
        elif g < top and len(str(x.get("why", "")).split()) < 3: bad.append(f"card, {k}: what is missing, in words")
    if (m.get("voice") or {}).get("got", 0) > 15 * heard / 10 + .01: bad.append("card, voice: not more than the measured hearing")
    if got < 85: bad.append(f"card: {got} of 100, 85 needed (75-84 repair the weak part, below 75 make it again)")
    if len(set(c.get("titles") or [])) < 3 or c.get("title") not in (c.get("titles") or []): bad.append("card: three own titles, one of them chosen")
    if len(set(c.get("thumbnails") or [])) < 2 or c.get("thumbnail") not in (c.get("thumbnails") or []): bad.append("card: two thumbnail ideas, one of them chosen")
    if len(str(c.get("why_subject", "")).split()) < 8: bad.append("card, why_subject: why this subject now, with the numbers seen")
    if not isinstance(c.get("rounds"), int): bad.append("card, rounds: how many rounds of repair")
    elif c["rounds"] > 2 and not c.get("rounds_owner"): bad.append("card, rounds: more than two only with the owner's words in rounds_owner")
    return bad
if __name__ == "__main__":
    name, p = next(iter(json.loads((Path(sys.argv[1]) / "pass.json").read_text()).items())); ch = p.get("channel") or Path(sys.argv[1]).resolve().name; bad = missing(p.get("kasauti") or {}, told(p)) + card(p) + model(p) + scenes(p) + (owner(p, ch) if ch in ("sanatan", "khoj", "quiz") else ["channel: sanatan, khoj or quiz"])
    f = Path(sys.argv[1]) / name      # 28 Dec: the title line was changed after the review and the pass still named the old file; found only at upload time
    if f.exists() and __import__("hashlib").sha256(f.read_bytes()).hexdigest() != p.get("sha256"): bad.append("sha256: the film was changed after the review; compare it with the reviewed one, look at the change, write it down")
    if bad: raise SystemExit("not public, the gate is not passed:\n- " + "\n- ".join(bad))
    print("gate passed", *([sum(x["got"] for x in p["card"]["marks"].values()), "of 100"] if p.get("card") else []))
