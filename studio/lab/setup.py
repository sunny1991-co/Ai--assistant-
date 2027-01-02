"""Is each channel's setup whole and separate?  python3 studio/lab/setup.py   (reads files only, no key, no network)"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
P = {k: v for k, v in json.loads((ROOT / "studio/lab/channels.json").read_text()).items() if k != "_"}
RULES = json.loads((ROOT / "studio/lab/owner_rules.json").read_text())
PUB = (ROOT / ".github/workflows/lab-publish.yml").read_text()
bad = 0
for key, c in P.items():
    wrong, note = [], []
    for f in [c["voice"]["file"], *c["sound"], *c["cast"].values()]:
        if not (ROOT / f).is_file(): wrong.append("missing " + f)
    for job, w in c["workflows"].items():
        f = ROOT / ".github/workflows" / w
        if not f.is_file(): wrong.append("missing " + w); continue
        used = re.findall(r"secrets\.([A-Z0-9_]+)", f.read_text())
        for s in used:
            for o in P.values():
                if o["own_keys"] != c["own_keys"] and s.endswith("_" + o["own_keys"]): wrong.append(f"{w} uses another channel's {s}")
        if not any(s.endswith("_" + c["own_keys"]) for s in used): note.append(f"{job}: common account")
    if not RULES.get(key): wrong.append("no rules in owner_rules.json")
    if f"'{key}'" not in PUB: wrong.append("lab-publish.yml does not know it")
    note += ["waits for the owner's yes: " + x for x in c["waiting_for_yes"]]
    print(f"{'WRONG' if wrong else 'ok   '} {c['name']} · {c['public_at']} · cast {len(c['cast'])}")
    for x in wrong: print("   ! " + x)
    for x in note: print("   - " + x)
    bad += len(wrong)
sys.exit(1 if bad else 0)
