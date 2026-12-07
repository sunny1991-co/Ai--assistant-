"""Owner: "Dikhao dono ki" — the same day's Rashifal script written by Gemini and by Microsoft's GitHub Models,
side by side as plain text, each checked by the same rules the daily video uses. No video is made."""
import json
import os
import sys
import time

import rashifal
import writer

def gemini(prompt):
    for wait in (60, 120, None):
        try:
            raw, _, model = writer.gemini(prompt, os.environ["GEMINI_API_KEY"])
            return raw, model
        except (RuntimeError, OSError, ValueError) as exc:
            if wait is None:
                raise
            print(f"Gemini busy ({str(exc)[:80]}); retry in {wait}s", flush=True)
            time.sleep(wait)

def microsoft(prompt):
    raw, model = writer.github_models(prompt, os.environ["GITHUB_MODELS_TOKEN"])
    return raw, f"Microsoft GitHub Models ({model})"

def report(name, make, prompt):
    try:
        raw, label = make(prompt)
        data = rashifal._json_rashi(raw)
    except Exception as exc:
        return f"===== {name} =====\nनहीं चला: {str(exc)[:200]}\n", None
    try:
        rashifal._check(data)
        verdict = "सभी जाँच पास"
    except ValueError as exc:
        verdict = f"जाँच में अटका: {exc}"
    out = [f"===== {label} =====", f"जाँच: {verdict}", f"हुक: {data.get('hook')}", ""]
    for sign in rashifal.SIGNS:
        v = (data.get("rashi") or {}).get(sign) or {}
        out.append(f"{rashifal.SYMBOLS[sign]} {sign} ({len(str(v.get('vani', '')).split())} शब्द): {v.get('vani')}")
        out.append(f"    स्क्रीन: {v.get('line')} | विषय: {v.get('topic')} | रंग: {v.get('rang')} | अंक: {v.get('ank')} | उपाय: {v.get('upay')}")
    out += ["", f"🎂 जन्मदिन: {data.get('birthday')}", f"अंत: {data.get('close')}", ""]
    return "\n".join(out), data

if __name__ == "__main__":
    day, dst = sys.argv[1], sys.argv[2]
    p, _, theme, prompt = rashifal.writer_prompt(day)
    head = f"{p['label']}, {p['vaar']} — {p['tithi']}, {p['nakshatra']} नक्षत्र | जन्मदिन विषय: {theme}\n\n"
    parts = [report("Gemini", gemini, prompt), report("Microsoft", microsoft, prompt)]
    with open(dst, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(text for text, _ in parts))
    with open(dst.replace(".txt", ".json"), "w", encoding="utf-8") as f:
        json.dump([data for _, data in parts], f, ensure_ascii=False, indent=1)
    print(open(dst, encoding="utf-8").read())
