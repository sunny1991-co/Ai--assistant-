"""Our store of free real footage (owner, 28 Dec: keep everything found, it may serve another film).
The clips themselves are NOT kept in the public repo or a release: Pixabay's licence forbids passing them on alone; we keep page, tags, size and licence, and fetch again by number.
footage.py add LOG...     lines "HEARD clip|wiki|pic|exact" of lab-two.yml -> footage.json
footage.py find WORD...   what we have already
footage.py used NAME ID   film NAME has used it (a clip is not to be seen in two films of one channel)
footage.py star ID WORDS  looked at with own eyes and good; WORDS = what is really in it
To fetch: put {"name": "pixabay number"} into IDS of two.py."""
import json, re, sys
from pathlib import Path
P = Path(__file__).with_name("footage.json"); D = json.loads(P.read_text()) if P.exists() else {}
def save(): P.write_text("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in sorted(D.items())) + "\n}\n")
if __name__ == "__main__":
    c, *a = sys.argv[1:] or ["find"]
    if c == "add":
        n = len(D)
        for f in a:
            for l in open(f, errors="ignore"):
                l = l.strip()
                if m := re.match(r"HEARD clip c-(.+)-\d+\.mp4 (\S+) (\d+)s (\S+?(\d+)/?) \| (.*)", l): D.setdefault("p" + m[5], {"page": m[4], "size": m[2], "sec": int(m[3]), "found_for": m[1], "tags": m[6], "licence": "Pixabay"})
                elif m := re.match(r"HEARD (?:wiki|pic) \S+ (\d+x\d+)(?: \S+)? \| (.+?) \| (File:.+?) \| (.*)", l):
                    if "SA" not in m[2]: D.setdefault("w" + m[3][5:], {"page": "https://commons.wikimedia.org/wiki/" + m[3].replace(" ", "_"), "size": m[1], "tags": m[3][5:], "licence": m[2], "author": re.sub("<[^>]+>", "", m[4])[:120]})
        save(); print(len(D) - n, "new,", len(D), "in all")
    elif c == "used": D[a[1]].setdefault("used", []).append(a[0]); D[a[1]]["used"] = sorted(set(D[a[1]]["used"])); save()
    elif c == "star": D[a[0]]["good"] = " ".join(a[1:]); save()
    else:
        w = [x.lower() for x in a]; r = [(sum(x in json.dumps(v, ensure_ascii=False).lower() for x in w), "good" in v, k, v) for k, v in D.items()]
        for n, g, k, v in sorted(r, key=lambda x: (-x[0], not x[1]))[:25]:
            if n or not w: print(k, "GOOD: " + v["good"] if g else "", v["size"], str(v.get("sec", "")) + "s", v["tags"][:90], "| used:", ",".join(v.get("used", [])), "|", v["licence"], v["page"])
