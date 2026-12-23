"""The owner's four questions before any video goes public (22 Dec):

1. Awaaz saaf hai? Koi atakna ya kata shabd to nahi?
2. Background sahi hai? Koi galat ya bigdi tasveer to nahi?
3. Top video se compare karne par humari video barabar ya behtar hai, Gemini score 8 se upar hai, aur saari kamiyan
   theek ho gayi?
4. Kya ye chalegi?

Gemini watches each of our mp4s (File API, deleted right after) against what the winning Hindi exam-prep videos do
(studio/channel/competitors.md, how-they-make-it.md) and answers the four. A video passes only with all four yes and
a score of at least PASS_SCORE. Only the owner's own Gemini keys are used.

    python studio/video_gate.py OUT_DIR REVIEW_MD   → OUT_DIR/gate.json + a section in REVIEW_MD
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_watch  # noqa: E402
import writer  # noqa: E402

PASS_SCORE = 8
GAP = 30                 # seconds between videos (free tier: tokens per minute)

WINNERS = """What the winning Hindi exam-prep videos do (YouTube data, Dec 2026):
- Shorts: 20-35 s, numbered series "Top 20/50 GK Questions | Part-N", many questions, each on screen 2-3 s, answer
  shown at once; question and options large and readable; a clear human-sounding voice or none.
- Long videos: a teacher explains the topic step by step on a board (rule, why it works, one solved example, a trick),
  then practice questions with a timer; 15-120 min; topic + "trick"/"one shot" in the title.
- Calm, sharp backgrounds that fit the topic; no garbled AI letters or broken pictures."""

# 23 Dec (owner: "har video puri dekhoge, hamare jaise channel se tulna karoge"): the same gate for the other two channels.
# GATE_CHANNEL=sanatan|khoj picks whose winners the video is held against; empty = Exam Adda.
CHANNELS = {
    "sanatan": ("Hindi devotional (bhakti) channel", """What the winning Hindi bhakti and rashifal Shorts do (YouTube data, Dec 2026):
- 3D Bal Hanuman scenes of 11-26 s: every shot really moves, a new shot every 2-4 s, one emotional moment; a child's
  voice or song, or music only (both are correct there), the same face, crown and clothes in every shot.
- Rashifal: 23-60 s, the promise in the first second, one clear line at a time, large text, a warm natural voice.
- Respectful pictures: right hands, faces and deity attributes; nothing against the scriptures."""),
    "khoj": ("Hindi curiosity and facts channel", """What the winning Hindi fact Shorts do (YouTube data, Dec 2026):
- 30-70 s; the surprising question or picture in the first 2 s; the picture shows exactly the thing being spoken about;
  a new moving shot every 2-3 s; a lively natural voice; one clear answer that a viewer can repeat.
- Every fact is right and can be checked; bright, clear pictures; no garbled letters or fake documents."""),
}


def prompt(kind):
    about, winners = CHANNELS.get(os.environ.get("GATE_CHANNEL", ""), ("Hindi exam-prep quiz", WINNERS))
    import winners as seen_winners
    seen = seen_winners.standard(os.environ.get("GATE_CHANNEL") or "quiz")
    if seen:
        winners += "\n\nWhat was really seen when these winners were watched:\n" + seen
    return winners + PROMPT.format(kind=kind, about=about)


PROMPT = """

Watch this video from our channel (a {about}, {kind}) to the end, and answer as a strict reviewer.
Reply with JSON only:
{{"voice_ok": true/false, "voice_note": "Hindi voice clear? any stutter, cut word, robotic or AI-sounding line, wrong
pronunciation (with the second)",
 "picture_ok": true/false, "picture_note": "background fits the topic? any wrong, garbled or broken picture, fake
letters, unreadable text (with the second)",
 "answers_ok": true/false, "answers_note": "any answer or stated fact that looks wrong",
 "score": 0-10 (against the winning videos above: 8 = as good as them),
 "as_good_as_winners": true/false, "weaker_than_winners": ["each thing that is weaker, short"],
 "will_it_work": true/false, "why": "one line", "fix_first": ["what to change before it goes public"]}}"""


def passed(r):
    return bool(r.get("voice_ok") and r.get("picture_ok") and r.get("answers_ok", True)
                and r.get("as_good_as_winners") and r.get("will_it_work")
                and float(r.get("score") or 0) >= PASS_SCORE)


def judge(video, key_list, watch_file=None):
    kind = "Short (vertical)" if video.name.startswith("short") else "long video"
    if watch_file:
        return watch_file(video, kind)
    # 22 Dec trial: only the first key and its one model were asked, and its daily quota was used up. Now every
    # key in turn (a file uploaded with one key is readable only with that key), each with several models.
    last = None
    for key in key_list:
        models = list(dict.fromkeys(video_watch.models_for(key) + list(writer.QUOTA_MODELS)))
        try:
            f = video_watch.upload(video, key)
        except Exception as exc:  # noqa: BLE001 — the next key
            last = exc
            continue
        try:
            return video_watch.ask({"file_data": {"mime_type": "video/mp4", "file_uri": f["uri"]}}, [key],
                                   models=models, prompt=prompt(kind))
        except Exception as exc:  # noqa: BLE001 — quota or busy on this key: the next key
            last = exc
        finally:
            video_watch.forget(f, key)
    raise last or RuntimeError("no Gemini key")


def markdown(results):
    out = ["## पब्लिक से पहले 4 सवाल (Gemini जाँच)", ""]
    for name, r in results.items():
        if "error" in r:
            out.append(f"- ❌ {name}: जाँच नहीं हो पाई ({r['error']}), इसलिए पब्लिक नहीं होगी")
            continue
        mark = "✅" if r["passed"] else "❌"
        yn = lambda x: "हाँ" if x else "नहीं"
        out.append(f"- {mark} {name}: स्कोर {r.get('score')}/10 · आवाज़ साफ़: {yn(r.get('voice_ok'))} · "
                   f"बैकग्राउंड सही: {yn(r.get('picture_ok'))} · टॉप वीडियो जितनी: {yn(r.get('as_good_as_winners'))} · "
                   f"चलेगी: {yn(r.get('will_it_work'))}")
        for k in ("voice_note", "picture_note", "answers_note", "why"):
            if r.get(k):
                out.append(f"  - {r[k]}")
        for x in (r.get("weaker_than_winners") or []) + (r.get("fix_first") or []):
            out.append(f"  - सुधार: {x}")
    return "\n".join(out) + "\n"


def run(out_dir, review_md=None, key_list=None, watch_file=None, gap=GAP):
    out_dir = Path(out_dir)
    key_list = key_list if key_list is not None else video_watch.keys()
    results = {}
    # Shorts first (cheaper; the free quota may end before the long videos)
    for n, video in enumerate(sorted(out_dir.glob("*.mp4"), key=lambda v: (not v.name.startswith("short"), v.name))):
        if not key_list and not watch_file:
            results[video.name] = {"error": "Gemini key नहीं", "passed": False}
            continue
        if n and gap:
            time.sleep(gap)
        try:
            r = dict(judge(video, key_list, watch_file))
            r["passed"] = passed(r)
        except Exception as exc:  # noqa: BLE001 — not judged means not public
            r = {"error": f"{type(exc).__name__}: {str(exc)[:120]}", "passed": False}
        results[video.name] = r
    (out_dir / "gate.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    if review_md:
        with open(review_md, "a", encoding="utf-8") as f:
            f.write("\n" + markdown(results))
    print(markdown(results))
    return results


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
