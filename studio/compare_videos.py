"""Side by side: Gemini watches one of our public videos and the closest winning video of another channel, and
compares them point by point (owner, 23 Dec: "dusri video ko check kar k humari videos k sath comparison").

Both are public YouTube videos, which the Gemini API watches by URL (nothing is downloaded). Long videos are
clipped to their first CLIP seconds. Only the owner's own Gemini keys.

    python studio/compare_videos.py OUT.md OURS_ID:THEIRS_ID[:label] ...
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_watch  # noqa: E402
import writer  # noqa: E402

CLIP = 300
PROMPT = """Video 1 is from another Hindi exam-prep channel that is winning on YouTube. Video 2 is ours (Exam Adda,
a faceless channel with an AI voice). Watch both (first {clip} seconds of each at most), with sound, and compare
them point by point as a strict YouTube coach. Reply with JSON only:
{{"theirs_summary": "what their video does, 2 lines",
 "ours_summary": "what ours does, 2 lines",
 "points": [{{"what": "hook (first 3 s) / teaching style / pace (questions per minute) / voice / screen and text /
 background / explanation of answers / engagement (comments, CTA) / title promise",
 "theirs": "...", "ours": "...", "better": "theirs/ours/same"}}],
 "score_theirs": 0-10, "score_ours": 0-10,
 "copy_this": ["concrete things we should do like them, in our own way, most important first (max 5)"],
 "keep_this": ["what we already do better"]}}"""


def part(video_id, clip):
    p = video_watch.youtube_part(video_id)
    p["video_metadata"] = {"start_offset": "0s", "end_offset": f"{clip}s"}
    return p


def compare(ours, theirs, keys, post=None, clip=CLIP):
    post = post or writer._post
    body = {"contents": [{"role": "user", "parts": [part(theirs, clip), part(ours, clip),
                                                    {"text": PROMPT.format(clip=clip)}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 6000, "responseMimeType": "application/json"}}
    last = None
    for key in keys:
        for model in dict.fromkeys(video_watch.models_for(key) + list(writer.QUOTA_MODELS)):
            try:
                d = post(f"{writer.GEM}/{model}:generateContent?key={key}", body, {}, timeout=600)
            except Exception as e:  # noqa: BLE001 — quota, busy or missing model: the next one
                last = e
                print(f"{model}: {getattr(e, 'code', type(e).__name__)}", flush=True)
                continue
            c = (d.get("candidates") or [{}])[0]
            found = video_watch.parse("".join(p.get("text", "") for p in c.get("content", {}).get("parts", [])))
            if isinstance(found, dict):
                return found
    raise RuntimeError(f"Gemini: {getattr(last, 'code', last)}")


def markdown(label, ours, theirs, r):
    out = [f"## {label}", "", f"- हमारी: https://youtu.be/{ours} · उनकी: https://youtu.be/{theirs}"]
    if "error" in r:
        return "\n".join(out + [f"- तुलना नहीं हो पाई: {r['error']}", ""])
    out += [f"- स्कोर: उनकी {r.get('score_theirs')}/10 · हमारी {r.get('score_ours')}/10",
            f"- उनकी वीडियो: {r.get('theirs_summary', '')}", f"- हमारी वीडियो: {r.get('ours_summary', '')}", "",
            "| बात | उनकी | हमारी | बेहतर |", "|---|---|---|---|"]
    for p in r.get("points", []):
        cell = lambda x: str(x or "").replace("|", "/").replace("\n", " ")
        out.append(f"| {cell(p.get('what'))} | {cell(p.get('theirs'))} | {cell(p.get('ours'))} | {cell(p.get('better'))} |")
    out += ["", "**उनसे सीखें:**"] + [f"- {x}" for x in r.get("copy_this", [])]
    out += ["", "**हम पहले से बेहतर:**"] + [f"- {x}" for x in r.get("keep_this", [])] + [""]
    return "\n".join(out)


def main(out_md, pairs, keys=None, post=None, gap=40):
    keys = keys if keys is not None else video_watch.keys()
    text = ["# हमारी वीडियो बनाम जीतने वाली वीडियो (Gemini ने दोनों देखीं)", ""]
    for n, pair in enumerate(pairs):
        ours, theirs, *label = pair.split(":", 2)
        if n and gap:
            time.sleep(gap)
        try:
            r = compare(ours, theirs, keys, post)
        except Exception as e:  # noqa: BLE001
            r = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
        text.append(markdown(label[0] if label else ours, ours, theirs, r))
    Path(out_md).write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
