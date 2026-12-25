"""The owner's gate (25 Dec: "make criteria; only a video that passes them becomes public"). Eleven points, all must hold; numbers, not opinions, where a number exists.
pass.json -> "short.mp4" -> "kasauti": {...}.  python studio/lab/kasauti.py FOLDER   (exit 1 = nothing is uploaded)"""
import json, sys
from pathlib import Path
YES = {"hook": "a question or surprise is seen and heard in the first two seconds, no fault of the viewer named", "own_voice": "the people in the picture speak themselves, lips move, no voice from outside",
       "motion": "people really move (or, without people, the pictures change every few seconds)", "same_faces": "same face, body and clothes in every scene, hands and eyes right",
       "continuity": "studio/lab/tools/scene_check.py says ok (or no people talk in it): nobody vanishes, sits then stands, or speaks without being seen",
       "feelings": "face and voice fit the moment of the story", "text": "every caption right, no empty boxes, no face covered", "honest": "no fear, no false promise, title says what the video holds",
       "ending": "a question or a reason to comment and come back at the end"}
def missing(k):
    # The owner may wave own_voice and motion himself, for one video he has seen: "owner_ok": {"points": [...], "words": "what he wrote"}. Nothing else can be waved.
    o = k.get("owner_ok") or {}; waved = [p for p in o.get("points", []) if p in ("own_voice", "motion") and o.get("words")]
    bad = [f"{n}: {why}" for n, why in YES.items() if k.get(n) is not True and n not in waved]
    if (k.get("demand") or {}).get("views", 0) < 100_000 or not (k.get("demand") or {}).get("id"): bad.append("demand: a video of this kind with 100,000 views or more is named")
    if k.get("hearing", 0) < 9 or k.get("wrong_words", 1): bad.append("hearing: 9 of 10 or more and no wrong word")
    d = k.get("duel") or {}
    if d.get("of", 0) < 4 or d.get("better", 0) / max(1, d.get("of", 0)) < .75: bad.append("duel: better in at least 3 of 4 blind rounds beside much seen videos")
    if k.get("sources") != "own story" and len(k.get("sources") or []) < 2: bad.append("sources: two trusted sources (or \"own story\")")
    return bad
if __name__ == "__main__":
    p = json.loads((Path(sys.argv[1]) / "pass.json").read_text())["short.mp4"]; bad = missing(p.get("kasauti") or {})
    if bad: raise SystemExit("not public, the gate is not passed:\n- " + "\n- ".join(bad))
    print("gate passed")
