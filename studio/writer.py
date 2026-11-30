"""AI script writer. Gemini (with Google Search, so facts come with real sources) when GEMINI_API_KEY is set,
otherwise Sarvam (SARVAM_API_KEY). Returns the script dict used by scriptmd.dump()."""
import json, os, re, urllib.request, urllib.error

INTRO_LONG = "हाय! मैं हूँ खोजी! आज मैं दौड़ता हुआ आया हूँ, क्योंकि आपके लिए लेकर आया हूँ एक नई खोज!"

RULES = """You write scripts for a Hindi YouTube channel "खोज की दुनिया". The narrator is a friendly 3D cartoon explorer boy called खोजी (Khoji).
Topic: {topic}

Write TWO scripts on this topic:
- "short": a punchy YouTube Short of 50-55 seconds: 9 to 12 lines, about 120-140 Hindi words in total.
- "long": the full story of 6-7 minutes: 60 to 70 lines, about 1050-1250 Hindi words in total. Slow, clear, lots of interesting information, step by step.

Hard rules:
1. Simple spoken Hindi in Devanagari, like talking to a friend. Each line is 1-2 short sentences (max ~22 words).
2. The FIRST line of BOTH scripts starts exactly like this (then name today's discovery in a few exciting words):
   "हाय! मैं हूँ खोजी! आज मैं दौड़ता हुआ आया हूँ, क्योंकि आपके लिए लेकर आया हूँ एक नई खोज: ..."
3. Long video last line ends with: "... कमेंट में बताइए। मिलते हैं अगली खोज में, खोज की दुनिया पर!"  Short last line ends with: "ऐसी और खोजों के लिए फॉलो कीजिए!"
4. Write numbers in Hindi words in "text" (e.g. "चौंतीस किलो"), so the voice reads them well. "badge" may use digits.
5. Only safe "how things work" / science / nature facts. NO company or brand names or company history, NO specific government, party or politics, NO specific living person. No medical or money advice.
6. Every number or surprising fact must be true and supported by at least TWO independent reliable sources (official bodies, universities, encyclopedias, science magazines). If you are not sure, leave the fact out.
7. "mood" is Khoji's face for that line: normal, happy, laugh, sad, angry, wow, shy. Use "normal" for most lines. Use another mood ONLY when the line really carries that feeling: laugh only for a real joke, sad for a sad fact, angry only for a strong warning ("ये मत करना!"), wow for an amazing fact, shy for a thank-you. Never write laughing sounds like "हा हा" or "हे हे" in the text.
8. "image": an English prompt for ONE picture that shows exactly what this line says (objects, place, action). Cinematic, no text, no letters, no logos, no brand, no famous person. Never show Khoji, a cartoon boy or the narrator: Khoji is added separately; line 1 shows the most exciting picture of the topic itself. Use "same" (keep the previous picture) at most for one line in a row, so the pictures keep changing.
9. "badge": optional short big text with the key number (e.g. "10 लाख फोन = 34 किलो सोना"), only on 3-6 key lines. "tag": only "कदम 1", "कदम 2"... on the lines of a step-by-step process, otherwise empty.
10. "style": make Khoji entertaining like a Bollywood hero at the right moments:
   - "filmy": a punchy, dramatic, 100% filmy Hindi dialogue in the spirit of famous Bollywood hero/villain dialogues (swag, rhythm, a twist at the end), written about the topic. You may playfully twist the pattern of a famous dialogue, but never copy a film line word for word and never name an actor or film. E.g. "पुष्पा नहीं, ई-वेस्ट समझे क्या? झुकेगा नहीं... रीसायकल होगा!" is NOT allowed (copied); "जिस फोन को तुमने कचरा समझा... उसी में सोने की खान छुपी है, मेरे दोस्त!" is good.
   - "shayari": an original two-line Hindi/Urdu sher with rhyme (kafiya) and rhythm, about the topic, written as "first line / second line", e.g. "दराज़ में पड़ा था जो फोन पुराना / उसी में छुपा था सोने का ख़ज़ाना!".
   Short: exactly 1 filmy OR 1 shayari line. Long: 2 filmy + 2 shayari lines, spread out (hook, amazing fact, warning, ending). All other lines: "".
11. Make it entertaining: a hook question at the start, one or two light jokes, a "मज़ेदार किस्सा" if one exists, a safety warning if the topic has danger, and a short recap before the end.

Reply with ONLY a JSON object (no markdown) in this form:
{{"slug": "english-kebab-case-short-name", "topic": "Hindi topic title", "title": "YouTube title in Hindi (max 70 chars)",
 "description": "2-3 line Hindi YouTube description", "tags": ["8-12 tags, Hindi and English"],
 "sources": [{{"name": "source name", "url": "https://..."}}],
 "short": [{{"mood": "normal", "style": "", "text": "...", "image": "...", "badge": "", "tag": ""}}],
 "long": [{{"mood": "normal", "style": "", "text": "...", "image": "...", "badge": "", "tag": ""}}]}}"""


def _post(url, body, headers, timeout=300):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    try:
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{url.split('/')[2]} error {e.code}: {e.read()[:400].decode('utf-8', 'replace')}")


def _json_from(text):
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        raise RuntimeError("AI did not return a script (no JSON). Try again.")
    raw = text[a:b + 1]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return json.loads(re.sub(r",\s*([}\]])", r"\1", raw))  # trailing commas


def gemini(prompt, key):
    d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}",
              {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "tools": [{"google_search": {}}],
               "generationConfig": {"temperature": 0.8, "maxOutputTokens": 32000}}, {})
    c = (d.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
    found = []
    for ch in (c.get("groundingMetadata") or {}).get("groundingChunks", []):
        w = ch.get("web") or {}
        if w.get("uri"):
            found.append({"name": w.get("title", "web"), "url": w["uri"]})
    return text, found


def sarvam(prompt, key):
    d = _post("https://api.sarvam.ai/v1/chat/completions",
              {"model": os.environ.get("SARVAM_CHAT_MODEL", "sarvam-105b"), "messages": [{"role": "user", "content": prompt}],
               "max_tokens": 30000, "temperature": 0.7}, {"api-subscription-key": key})
    m = d["choices"][0]["message"]
    return m.get("content") or "", []


def _norm_lines(lines):
    out, prev = [], None
    for l in lines or []:
        t = str(l.get("text", "")).strip()
        if not t:
            continue
        img = str(l.get("image", "")).strip()
        if not img or img.lower() == "same":
            img = prev or "a mysterious glowing discovery scene"
        mood = l.get("mood", "normal")
        out.append({"mood": mood if mood in ("normal", "happy", "laugh", "sad", "angry", "wow", "shy") else "normal",
                    "text": t, "image": img, "badge": str(l.get("badge", "") or "").strip()[:40], "move": "",
                    "style": l.get("style") if l.get("style") in ("filmy", "shayari") else "",
                    "tag": tag if re.fullmatch(r"कदम\s*[0-9०-९]+", tag := str(l.get("tag", "") or "").strip()) else ""})
        prev = img
    return out


def write(topic):
    prompt = RULES.format(topic=topic)
    gk, sk = os.environ.get("GEMINI_API_KEY"), os.environ.get("SARVAM_API_KEY")
    if gk:
        text, found = gemini(prompt, gk)
        who = "Gemini + Google Search"
    elif sk:
        text, found = sarvam(prompt, sk)
        who = "Sarvam"
    else:
        raise RuntimeError("No AI key: add GEMINI_API_KEY (best) or SARVAM_API_KEY in GitHub → Settings → Secrets → Actions.")
    s = _json_from(text)
    s["short"], s["long"] = _norm_lines(s.get("short")), _norm_lines(s.get("long"))
    if len(s["short"]) < 5 or len(s["long"]) < 35:
        raise RuntimeError(f"AI script too short ({len(s['short'])} / {len(s['long'])} lines). Run it again.")
    srcs = [x for x in s.get("sources", []) if isinstance(x, dict)]
    seen = {x.get("url") for x in srcs}
    srcs += [x for x in found if x["url"] not in seen]
    s["sources"] = srcs
    s["topic"] = s.get("topic") or topic
    s["slug"] = re.sub(r"[^a-z0-9-]+", "-", str(s.get("slug", "")).lower()).strip("-")[:40] or "khoj"
    s["writer"] = who
    return s


def check_sources(sources):
    """Open each source link once and mark the ones that do not open (for the owner to glance at)."""
    for x in sources:
        u = x.get("url", "")
        if not u.startswith("http"):
            x["ok"] = False
            continue
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (KhojStudio)"}), timeout=20)
            x["ok"] = r.status < 400
        except Exception:
            x["ok"] = False
    return sources
