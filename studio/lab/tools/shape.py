"""shape.py DDMMM: the build of one day's Rashifal, drawn by chance and never like the last five days (owner, 29 Dec 2026: "kabhi do le lo, kabhi chaar, kabhi ek; randomly lo, na padhke teen").
Draws how many quiet signs are told together (0-4; one alone or none is possible), where that group stands, how many good signs get a long part (3-6), and where the best sign comes. Which signs they are, the planets of the day say; a draw that does not fit them is drawn again."""
import json, random, sys
from pathlib import Path
F = Path(__file__).parents[1] / "daily/rashi_shapes.json"
OLD = json.loads(F.read_text()) if F.exists() else {}
day = sys.argv[1]; last = [v for k, v in OLD.items() if k != day][-5:]; r = random.SystemRandom()
for _ in range(500):
    s = {"together": r.choices([0, 1, 2, 3, 4], [2, 3, 3, 1, 3])[0], "group_stands": r.choice(["right after the opening", "between the long ones", "between the short ones", "near the end"]), "long": r.choice([3, 4, 5, 6]), "best_sign": r.choice(["last", "first", "in the middle"]), "short_and_long": r.choice(["mixed", "long first", "short first", "mixed"])}
    if last and (s["together"] == last[-1]["together"] or s["group_stands"] == last[-1]["group_stands"] or s["best_sign"] == last[-1]["best_sign"] == (last[-2]["best_sign"] if len(last) > 1 else "")): continue
    if any(all(s[k] == o[k] for k in ("together", "long", "best_sign")) for o in last): continue
    if sum(o["together"] == s["together"] for o in last[-3:]) and r.random() < .7: continue
    break
OLD[day] = s; F.write_text(json.dumps(OLD, ensure_ascii=False, indent=1)); print(day, json.dumps(s, ensure_ascii=False))
