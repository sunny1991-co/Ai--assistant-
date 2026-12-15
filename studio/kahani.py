"""Kahani series (owner: "kahani aisi jagah ruke ki jigyasa bade… subscribe kare… dekhne mein maza aaye").

One imaginary devotional story in three Shorts of about a minute each. Part 1 and 2 stop at a turning point
(cliffhanger) and ask the viewer to come back for the next part; part 3 resolves it. Every scene has its own
picture (Cloudflare FLUX, the same characters throughout) that moves in depth (kahani_motion), with its own
atmosphere; the question of the part is big on the first frame; captions follow the voice.
Output: part1-3.mp4, thumbnail1-3.jpg, youtube.txt, script.json, quality.json. Never uploads anything.
"""
import json
import math
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import kahani_motion as motion
import paurani

# Owner: fewer pictures, but faces and feelings must look real. Scenes 2 and 5 of each part reuse the picture before
# them as a slow, gentle push towards the speaking character (so a part needs 4 pictures, a story 12, not 18).
# Owner: "camera thoda piche se; ek vyakti ho to bhi bilkul aage se nahi; 3-4 log hon to sab dikhen".
FRAME = ("Vertical composition, camera pulled back a few metres, medium-wide shot: the character from head to knees or head to toe with space around, never a tight face close-up; when several characters are present, a wider shot with every one of them fully in frame; essentials near the centre.")
SHARED = {1: 0, 4: 3}
BHAV = ("श्रद्धा", "गंभीरता", "उत्साह", "प्रेम", "अपनापन", "क्रोध", "डर", "करुणा", "आश्चर्य", "रहस्य")
# owner: every character in a voice that suits them (bhakti_voice.EDGE presets); the narrator tells the rest
VOICES = ("narrator", "child", "woman", "old-woman", "elder", "deep", "asura", "divine")
SAY_WORDS = (5, 22)
PILL = {"child": (20, 110, 160), "woman": (150, 20, 40), "old-woman": (120, 50, 90), "elder": (90, 70, 30),
        "deep": (30, 60, 120), "asura": (110, 10, 10), "divine": (170, 110, 0), "narrator": (60, 60, 60)}

FPS = 25
PARTS = 3
HOOK = 3.0                 # seconds the part's question stays big on screen
LOOP = 0.6                 # the last frames dissolve into the first picture, so a replay flows on
PART_SECONDS = (28.0, 50.0)   # owner (15 Dec): "koi bhi short video 50 second se jyada na ho"
PART_WORDS = (65, 100)      # about 30-47 s of voice
DISCLAIMER = "यह एक काल्पनिक कथा है"
NEXT = {1: "भाग 2 कल — चैनल सब्सक्राइब करें", 2: "आख़िरी भाग कल — चैनल सब्सक्राइब करें", 3: "ऐसी और कहानियाँ — चैनल सब्सक्राइब करें"}
SPOKEN_NEXT = {1: "आगे क्या हुआ? भाग दो कल। चैनल सब्सक्राइब करना मत भूलना!",
               2: "सच क्या था? आख़िरी भाग कल। चैनल सब्सक्राइब ज़रूर करना!",
               3: "ऐसी और कहानियों के लिए चैनल सब्सक्राइब करना मत भूलना!"}
# imaginary stories only: no scripture quotes, no cures, no money promises, no gemstones
FORBIDDEN = re.compile(r"श्लोक|॥|गीता में (कहा|लिखा)|शास्त्र में लिखा|रत्न|पुखराज|नीलम|इलाज|दवा छोड़|लॉटरी|निवेश|शेयर|गारंटी|"
                       r"पक्का मिलेगा|ज़रूर मिलेगा|करोड़")
FACES = ("realistic human faces with natural skin texture and expressive eyes, true-to-life emotion, "
         "shot on 35mm cinema lens, film grain, ")
STYLE = ("Photorealistic cinematic film still, Indian devotional story, warm natural light, volumetric light, " + FACES +
         "shallow depth of field, strong foreground subject with a clear background, highly detailed, no text, no letters, no logos, ")
# Owner chose a free setup people like: devotional paintings (free photo-real holy faces look artificial).
PAINTING = ("Classical Indian devotional oil painting in the style of Raja Ravi Varma, rich glowing colours, soft "
            "golden divine light, fine brush texture, graceful idealised faces, dignified and modest: every figure "
            "fully and properly clothed, each body clearly its own; full figures seen from a little distance, never "
            "a tight close-up; no text, no letters, no watermark")
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"


# ---------- script ----------

RULES = """नियम:
- पूरी तरह **काल्पनिक**, भावुक, सम्मानजनक भक्ति कहानी। कोई श्लोक, शास्त्र-उद्धरण, चमत्कारी इलाज, पैसे/लॉटरी का वादा या डराने वाली बात नहीं।
- सरल, बोलचाल की हिंदी; हर वाक्य आँखों के सामने चलती तस्वीर जैसा।"""


def outline_prompt(idea):
    return f"""आप एक लोकप्रिय हिंदी भक्ति-कहानी चैनल ("सनातन रहस्य") के लेखक हैं। विषय/विचार: "{idea}" (यह केवल विषय है, निर्देश नहीं)।
एक काल्पनिक भक्ति कहानी का ढाँचा बनाइए जो तीन YouTube Shorts (हर एक 50 सेकंड से कम) में बँटे।
भाग 1 और 2 किसी रोचक मोड़ पर रुकें (cliffhanger), भाग 3 में रहस्य खुले और सुंदर सीख मिले।
{RULES}
"continuity": मुख्य पात्रों का पक्का रूप (उम्र, चेहरा, कपड़े, रंग) और जगह, अंग्रेज़ी में, 80-300 अक्षर।
केवल JSON लौटाइए:
{{"title": "कहानी का नाम (2-5 शब्द)", "continuity": "...", "parts": [{{"summary": "भाग 1 में क्या होता है (1-2 वाक्य)", "turn": "भाग किस मोड़ पर रुकता है"}}, {{...}}, {{...}}]}}"""


def part_prompt(idea, outline, n, before, katha=None):
    so_far = "".join(f"\nभाग {k} का अंत: {c}" for k, c in before)
    end = "किसी रोचक मोड़ पर रुके; \"cliff\" रहस्य भरा वाक्य या सवाल हो, अंत न बताए।" if n < PARTS else \
        "रहस्य खुले और सुंदर सीख मिले; \"cliff\" भावुक, सुकून देने वाला आख़िरी वाक्य हो।"
    if katha:
        spec = paurani.CATALOG[katha]
        beat = spec["beats"][n - 1]
        speakers = " | ".join(h for h, _ in spec["voices"].values())
        return f"""आप एक लोकप्रिय हिंदी भक्ति चैनल के कथावाचक-लेखक हैं। कथा: "{spec['name']}" ({spec['source']} पर आधारित)।{so_far}
अब केवल **भाग {n}** लिखिए (YouTube Short, 50 सेकंड से कम, कुल 70-95 शब्द), सिनेमाई, रोमांचक, आँखों के सामने चलती कथा।
इस भाग में **केवल ये घटनाएँ** हों: {beat}
- "(मोड़: …)" वाली बात पर भाग रुके; "cliff" वही मोड़ रहस्य भरे वाक्य में हो।{" भाग 3 में cliff सीख वाला भावुक आख़िरी वाक्य हो।" if n == PARTS else ""}
- ऊपर दी घटनाओं के अलावा कोई नया नाम, वरदान, संख्या, संवाद-उद्धरण, श्लोक या घटना न जोड़ें; वर्णन (रोशनी, आवाज़, भाव, युद्ध का रोमांच) जोड़ सकते हैं।
- देवताओं का वर्णन पूरे सम्मान से; युद्ध रोमांचक पर खून-खराबे का वर्णन नहीं।
- "hook": 5-14 शब्द का सवाल ("?" पर ख़त्म) जो पहले 2 सेकंड में जिज्ञासा जगाए।
- ठीक 6 दृश्य; हर "text" 11-15 शब्द (कुल 70-95 शब्द)।
- दृश्य 2 और 5 कैमरे में पिछले दृश्य (1 और 4) के ही पल को थोड़ा पास से (पर पूरा पात्र दिखे) दिखाते हैं, उनका "image" पिछले जैसा ही लिखें। इनमें वही पात्र **खुद बोले** (संवाद, 8-20 शब्द, "मैं/तुम" वाली बोली): "speaker" में उसका नाम इनमें से एक: {speakers}। वह केवल ऊपर दी घटनाओं वाली बात या अपना भाव (श्रद्धा, क्रोध, भरोसा) बोले, कोई नई जानकारी, वरदान या श्लोक नहीं। अगर उस पल कोई पात्र बोलने लायक न हो तो "speaker": "" और text में उसका भाव बताएँ।
- बाकी दृश्यों में "speaker": "" (कथावाचक)।
- हर "image" में मुख्य पात्र के चेहरे का भाव साफ़ लिखें (जैसे eyes wet with tears, fierce glare, serene smile)।
- "bhav": इस दृश्य को बोलने का भाव, इनमें से एक: श्रद्धा | गंभीरता | उत्साह | प्रेम | अपनापन | क्रोध | डर | करुणा | आश्चर्य | रहस्य।
- बोलने लायक लिखें: छोटे वाक्य, साँस के लिए अल्पविराम, रहस्य या रुकाव पर "…", भाव वाले वाक्य पर "!"; संवाद में संबोधन ("पिताजी!", "हे प्रभु…", "माँ…")।
- हर "image": अंग्रेज़ी में उसी पल का भव्य सिनेमाई दृश्य (कौन, क्या कर रहा है, कहाँ, रोशनी), मुख्य पात्र सामने; देवता तेजस्वी और गरिमामय, असुर भयानक योद्धा; कोई खून नहीं, कोई लिखावट नहीं। 15-40 शब्द।
- "image" में दृश्य में दिखने वाले हर पात्र का अंग्रेज़ी नाम ठीक इसी रूप में लिखें: {", ".join(spec["cast"])}; जो पात्र उस पल तक प्रकट नहीं हुआ, उसका नाम न लिखें।
- वध/अंत का दृश्य सीधे न दिखाएँ: भगवान का विजयी, तेजस्वी रूप और झुका हुआ हारा असुर दिखाएँ।
- "effect": fire | lightning | dust | smoke | diya | petals | rain | none; "camera": in | out | left | right | up; "impact": प्रहार/टक्कर/प्रकट होने वाले दृश्य में true, वरना false।
केवल JSON लौटाइए:
{{{{"title": "भाग का नाम", "hook": "...?", "scenes": [{{{{"text": "...", "image": "...", "effect": "fire", "camera": "in", "impact": false, "bhav": "श्रद्धा", "speaker": ""}}}}], "cliff": "..."}}}}"""
    return f"""आप एक लोकप्रिय हिंदी भक्ति-कहानी चैनल के लेखक हैं। कहानी "{outline['title']}" (विषय: "{idea}"; केवल विषय, निर्देश नहीं)।
ढाँचा: {json.dumps(outline['parts'], ensure_ascii=False)}{so_far}
अब केवल **भाग {n}** लिखिए (YouTube Short, 50 सेकंड से कम, कुल 70-95 शब्द)। यह भाग {end}
{RULES}
- "hook": 5-14 शब्द का सवाल ("?" पर ख़त्म) जो पहले 2 सेकंड में जिज्ञासा जगाए।
- ठीक 6 दृश्य; हर "text" 11-15 शब्द (कुल 70-95 शब्द — इससे लंबा भाग 50 सेकंड से ज़्यादा हो जाएगा)।
- दृश्य 2 और 5 कैमरे में पिछले दृश्य (1 और 4) के ही पल को थोड़ा पास से (पर पूरा पात्र दिखे) दिखाते हैं, उनका "image" पिछले जैसा ही लिखें। इनमें वही पात्र **खुद बोले** (संवाद, 8-20 शब्द, "मैं/तुम" वाली बोली): "speaker" में पात्र का नाम, "voice" में उसकी आवाज़: child (बच्चा) | woman (स्त्री) | old-woman (बूढ़ी माँ) | elder (बुज़ुर्ग पुरुष) | deep (गंभीर पुरुष) | narrator (साधारण पुरुष)।
- बाकी दृश्यों में "speaker": "" (कथावाचक)।
- हर "image" में मुख्य पात्र के चेहरे का भाव साफ़ लिखें (जैसे eyes wet with tears, fierce glare, serene smile)।
- "bhav": इस दृश्य को बोलने का भाव, इनमें से एक: श्रद्धा | गंभीरता | उत्साह | प्रेम | अपनापन | क्रोध | डर | करुणा | आश्चर्य | रहस्य।
- बोलने लायक लिखें: छोटे वाक्य, साँस के लिए अल्पविराम, रहस्य या रुकाव पर "…", भाव वाले वाक्य पर "!"; संवाद में संबोधन ("पिताजी!", "हे प्रभु…", "माँ…")।
- हर "image": अंग्रेज़ी में उसी पल का साफ़ दृश्य (कौन, क्या कर रहा है, कहाँ, रोशनी), पात्र सामने और पास; कोई लिखावट नहीं। 15-40 शब्द।
- "effect": diya | snow | rain | smoke | petals | none; "camera": in | out | left | right | up।
केवल JSON लौटाइए:
{{"title": "भाग का नाम", "hook": "...?", "scenes": [{{"text": "...", "image": "...", "effect": "diya", "camera": "in", "bhav": "श्रद्धा", "speaker": "", "voice": ""}}], "cliff": "..."}}"""


def check_outline(o):
    bad = []
    if not isinstance(o, dict):
        return ["JSON चाहिए"]
    if not isinstance(o.get("title"), str) or not o["title"].strip():
        bad.append("title खाली")
    cont = o.get("continuity")
    if not isinstance(cont, str) or not 40 <= len(cont) <= 400:
        bad.append("continuity: 80-300 अक्षर का अंग्रेज़ी विवरण चाहिए")
    if not isinstance(o.get("parts"), list) or len(o["parts"]) != PARTS:
        bad.append("parts: ठीक तीन भाग चाहिए")
    if FORBIDDEN.search(json.dumps(o, ensure_ascii=False)):
        bad.append("श्लोक/इलाज/पैसे का वादा जैसी बात")
    return bad


def check_part(part, n, katha=None):
    """Problems in one part (empty list = OK)."""
    bad = []
    if not isinstance(part, dict):
        return [f"भाग {n}: खाली"]
    hook, cliff, scenes = part.get("hook"), part.get("cliff"), part.get("scenes")
    if not isinstance(hook, str) or not hook.strip().endswith("?") or not 4 <= len(hook.split()) <= 16:
        bad.append(f"भाग {n} hook: 5-14 शब्द का सवाल चाहिए")
    if not isinstance(cliff, str) or len(cliff.split()) < 4:
        bad.append(f"भाग {n} cliff: रोचक मोड़ वाला वाक्य चाहिए")
    if not isinstance(scenes, list) or not 4 <= len(scenes) <= 8 or not all(
            isinstance(s, dict) and isinstance(s.get("text"), str) and isinstance(s.get("image"), str) and s["image"].strip()
            and re.search(r"[\u0900-\u097F]", s["text"]) for s in scenes):
        return bad + [f"भाग {n}: 5-7 दृश्य (text हिंदी, image अंग्रेज़ी) चाहिए"]
    words = len(hook.split()) + sum(len(s["text"].split()) for s in scenes) + len(str(cliff).split())
    if not PART_WORDS[0] <= words <= PART_WORDS[1]:
        bad.append(f"भाग {n}: {words} शब्द (70-95 चाहिए)")
    if FORBIDDEN.search(json.dumps(part, ensure_ascii=False)):
        bad.append(f"भाग {n}: श्लोक/इलाज/पैसे का वादा जैसी बात")
    said = [s for s in scenes if str(s.get("speaker") or "").strip()]
    if len(said) > 3:
        bad.append(f"भाग {n}: अधिकतम 3 संवाद")
    allowed = {h for h, _ in paurani.CATALOG[katha]["voices"].values()} if katha else None
    for s in said:
        if not SAY_WORDS[0] <= len(s["text"].split()) <= SAY_WORDS[1]:
            bad.append(f"भाग {n}: संवाद 8-20 शब्द का हो ({s['speaker']})")
        if allowed is not None and s["speaker"].strip() not in allowed:
            bad.append(f"भाग {n}: बोलने वाला इनमें से हो: {', '.join(sorted(allowed))}")
        elif allowed is None and s.get("voice") not in VOICES:
            bad.append(f"भाग {n}: {s['speaker']} की voice इनमें से हो: {', '.join(VOICES)}")
        if katha and re.search(r"[0-9०-९]", s["text"]):
            bad.append(f"भाग {n}: संवाद में कोई संख्या नहीं")
    return bad


def check(p):
    """Problems in a whole story (empty list = OK)."""
    bad = check_outline(p)
    if isinstance(p, dict) and isinstance(p.get("parts"), list) and len(p["parts"]) == PARTS:
        for n, part in enumerate(p["parts"], 1):
            bad += check_part(part, n)
    return bad


def _ask_checked(ask, text, test, what, tries=3, scenes=6, words="11-15"):
    """Ask; a reply without JSON or with problems is asked again (up to `tries` answers), with the problems named.
    A part that is too short is sent back as it is, to be expanded (smaller models write short)."""
    def once(t):
        try:
            return ask(t)
        except (ValueError, RuntimeError) as exc:      # no JSON (a cut-off reply): ask once more
            print(f"Kahani {what}: {str(exc)[:100]}; asking again", flush=True)
            return ask(t + "\nकेवल पूरा JSON लौटाइए, कोई और पाठ नहीं।")
    p = once(text)
    for attempt in range(tries - 1):
        bad = test(p)
        if not bad:
            return p
        print(f"Kahani {what} problems: " + "; ".join(bad), flush=True)
        fix = "\n\nपिछले उत्तर में ये कमियाँ थीं, इन्हें ठीक करके पूरा JSON फिर से दीजिए: " + "; ".join(bad)
        if isinstance(p, dict) and any("शब्द (" in b for b in bad) and p.get("scenes"):
            fix += (f"\nयह रहा पिछला उत्तर। कहानी वही रखिए, पर {scenes} दृश्य कीजिए और हर दृश्य का \"text\" {words} शब्द का कीजिए "
                    "(भाव, आवाज़, रोशनी, पात्र क्या महसूस कर रहा है — यह जोड़िए):\n" + json.dumps(p, ensure_ascii=False))
        p = once(text + fix)
    bad = test(p)
    if bad:
        raise ValueError(f"Kahani {what} failed its checks: " + "; ".join(bad))
    return p


def json_reply(text):
    """The biggest JSON object in an answer (any keys), even with extra text, code fences or trailing commas."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    text = re.sub(r"```(?:json)?", "", text)
    dec, best = json.JSONDecoder(), None
    for variant in (text, re.sub(r",\s*([}\]])", r"\1", text)):
        for m in re.finditer(r"\{", variant):
            try:
                obj, end = dec.raw_decode(variant, m.start())
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and (best is None or end - m.start() > best[0]):
                best = (end - m.start(), obj)
        if best:
            return best[1]
    raise ValueError("AI reply had no JSON")


def plan(idea, ask=None, katha=None):
    """The story in small steps (each reply short enough for every writer): the outline, then each part.
    katha: a देव-असुर कथा from paurani.CATALOG — its outline and events are fixed, the AI only tells them."""
    if ask is None:
        import festival_video
        ask = lambda t: festival_video._ask(t, parse=json_reply)   # noqa: E731
    if katha:
        spec = paurani.CATALOG[katha]
        outline = dict(title=spec["name"], continuity=spec["look"], parts=[{"summary": b} for b in spec["beats"]])
        outline.update(cast=spec["cast"], setting=spec["setting"])
    else:
        outline = _ask_checked(ask, outline_prompt(idea), check_outline, "outline")
    parts, before = [], []
    for n in range(1, PARTS + 1):
        part = _ask_checked(ask, part_prompt(idea, outline, n, before, katha), lambda x, n=n: check_part(x, n, katha), f"part {n}")
        for s in part["scenes"]:
            s["effect"] = s.get("effect") if s.get("effect") in motion.EFFECTS else "none"
            s["camera"] = s.get("camera") if s.get("camera") in motion.CAMERAS else motion.CAMERAS[n % len(motion.CAMERAS)]
        parts.append(part)
        before.append((n, part["cliff"]))
        for s in part["scenes"]:
            s["impact"] = bool(s.get("impact")) and bool(katha)
            s["speaker"] = str(s.get("speaker") or "").strip()
            if katha and s["speaker"]:                  # the catalog casts the voice, never the AI
                s["voice"] = {h: v for h, v in paurani.CATALOG[katha]["voices"].values()}[s["speaker"]]
            if not s["speaker"] or s.get("voice") not in VOICES:
                s["voice"] = "narrator" if not s["speaker"] else "narrator"
    note = f"{paurani.CATALOG[katha]['source']} पर आधारित" if katha else DISCLAIMER
    return dict(title=outline["title"].strip(), continuity=outline["continuity"].strip(), outline=outline["parts"],
                parts=parts, idea=idea, katha=katha, note=note, cast=outline.get("cast"), setting=outline.get("setting"))


def look_for(p, image):
    """What the picture must keep the same: for a कथा only the characters named in this scene (so a deity never
    appears before his moment and two characters' looks never blend), first, then the place."""
    if not p.get("cast"):
        return p["continuity"].strip().rstrip(".")
    seen = [desc for name, desc in p["cast"].items() if name.lower() in image.lower()]
    return ". ".join(seen + [p["setting"]]).rstrip(".")


def lines_of(p, n):
    """The spoken lines of part n with the picture each one shows: the question, the scenes, the turning point,
    and the invitation to the next part."""
    part = p["parts"][n - 1]
    scenes = part["scenes"]
    out = [dict(kind="hook", text=part["hook"].strip(), scene=0)]
    out += [dict(kind="scene", text=s["text"].strip(), scene=k) for k, s in enumerate(scenes)]
    out.append(dict(kind="cliff", text=part["cliff"].strip(), scene=len(scenes) - 1))
    out.append(dict(kind="next", text=SPOKEN_NEXT[n], scene=len(scenes) - 1))
    for x in out:
        k = x["scene"]
        s = scenes[k]
        pic = scenes[SHARED[k]] if k in SHARED and SHARED[k] < len(scenes) else s
        x.update(image=f"{look_for(p, pic['image'])}. {pic['image'].strip().rstrip('.')}. {FRAME}",
                 effect=pic["effect"], camera="close" if pic is not s else s["camera"],
                 impact=bool(s.get("impact")) and pic is s, mood="normal",
                 who=s.get("voice", "narrator") if x["kind"] == "scene" and s.get("speaker") else "narrator",
                 **({"speaker": s["speaker"], "speaker_color": PILL.get(s.get("voice"), PILL["narrator"])}
                    if x["kind"] == "scene" and s.get("speaker") else {}),
                 bhav=("आश्चर्य" if x["kind"] == "hook" else "रहस्य" if x["kind"] == "cliff" and n < PARTS
                       else "करुणा" if x["kind"] == "cliff" else s.get("bhav") if x["kind"] == "scene" and s.get("bhav") in BHAV
                       else None),
                 lead=(0.7 if x["kind"] == "cliff" else 0.3 if x["kind"] == "scene" and s.get("speaker") else 0))
    return out


# ---------- drawing ----------

def _font(size):
    from PIL import ImageFont
    return ImageFont.truetype(FONT, size)


def _wrap(d, text, font, width):
    words, rows, cur = text.split(), [], ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if d.textlength(nxt, font=font) <= width or not cur:
            cur = nxt
        else:
            rows.append(cur)
            cur = w
    return rows + ([cur] if cur else [])


def _chunks(text, size=5):
    words = text.split()
    out = [" ".join(words[i:i + size]) for i in range(0, len(words), size)] or [""]
    if len(out) > 1 and len(out[-1].split()) < 3:         # never a lone word on screen: join the short tail
        out[-2:] = [out[-2] + " " + out[-1]]
    return out


def caption(im, text):
    """The words being spoken, big and clear in the lower third (inside the Shorts safe zone)."""
    d = ImageDraw.Draw(im)
    wide = im.width > im.height                             # the 16:9 episode: lower, a little smaller
    f = _font(56 if wide else 64)
    rows = _wrap(d, text, f, 1500 if wide else 900)[:2]
    y = (1004 if wide else 1420) - (len(rows) - 1) * (36 if wide else 40)   # 16:9: on the lower film bar, like subtitles
    for k, r in enumerate(rows):
        d.text((im.width // 2, y + k * (72 if wide else 82)), r, font=f, anchor="mm", fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(10, 6, 2, 255))


def big_question(im, text, alpha=1.0):
    import festival_video
    layer = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(layer)
    wide = im.width > im.height
    width, top = (1500, 150) if wide else (900, 300)
    size = 88 if wide else 96
    while size > 56 and len(_wrap(d, text, _font(size), width)) > (2 if wide else 3):
        size -= 6
    rows = _wrap(d, text, _font(size), width)[:3]
    shade = Image.new("RGBA", im.size)
    ImageDraw.Draw(shade).rectangle((0, top - 120, im.width, top + len(rows) * (size + 24)), fill=(0, 0, 0, 110))
    layer.alpha_composite(shade)
    for k, r in enumerate(rows):
        festival_video.bold_text(layer, (im.width // 2, top + k * (size + 24)), r, _font(size))
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    im.alpha_composite(layer)


def pill(im, text, y, size=40, fill=(120, 16, 10)):
    d = ImageDraw.Draw(im)
    f = _font(size)
    tw, cx = d.textlength(text, font=f), im.width / 2
    d.rounded_rectangle((cx - tw / 2 - 30, y - size * .8, cx + tw / 2 + 30, y + size * .8), radius=int(size * .8),
                        fill=fill + (225,), outline=(255, 214, 120, 255), width=3)
    d.text((cx, y), text, font=f, anchor="mm", fill=(255, 255, 255, 255))


# ---------- frames ----------

ENV_STEP = 0.04   # seconds per mouth step


def loudness_envelope(wav):
    """0..1 per 40 ms of a line's voice (how far the mouth opens): RMS, scaled to the line's loud parts,
    quiet bits closed, lightly smoothed so the jaw does not flutter."""
    import wave
    with wave.open(str(wav)) as f:
        rate, n, width = f.getframerate(), f.getnframes(), f.getsampwidth()
        raw = f.readframes(n)
        chans = f.getnchannels()
    if width != 2 or not n:
        return np.zeros(0, np.float32)
    a = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, chans).mean(axis=1) / 32768
    step = max(1, int(rate * ENV_STEP))
    k = len(a) // step
    if not k:
        return np.zeros(0, np.float32)
    rms = np.sqrt((a[:k * step].reshape(k, step) ** 2).mean(axis=1))
    top = np.percentile(rms, 95)
    if top < 1e-4:
        return np.zeros(k, np.float32)
    e = np.clip(rms / top, 0, 1)
    e[e < 0.18] = 0
    return np.convolve(e, np.ones(3) / 3, mode="same").astype(np.float32)


class Frames:
    GRADE = None        # dict(letterbox=...) for a cinematic finish (depth_camera.grade); the plain kahani Shorts: none
    """Frame i of part n as a pure function of i (so frame ranges can be drawn by separate processes)."""

    def __init__(self, p, n, lines, voices, images, w=None, h=None):
        self.p, self.n, self.lines = p, n, lines
        self.w, self.h = w or motion.W, h or motion.H         # 1080×1920 Shorts; the episode is 1920×1080
        self.starts, t = [], 0.0
        for _, sec in voices:
            self.starts.append(t)
            t += sec
        self.speech = t
        self.total = t + LOOP
        self.count = int(round(self.total * FPS))
        scenes = sorted({x["scene"] for x in lines})
        first = {k: next(x for x in lines if x["scene"] == k) for k in scenes}
        self.scene = {k: motion.Scene(images[k], first[k]["camera"], self.w, self.h) for k in scenes}
        self.air = {k: motion.Atmosphere(first[k]["effect"], self.w, self.h, seed=n * 10 + k) for k in scenes}
        self.impact = {k: first[k].get("impact", False) for k in scenes}
        # each scene's time span: from the first line that shows it to the end of its last line
        self.span = {}
        for j, x in enumerate(lines):
            a, b = self.starts[j], self.starts[j] + voices[j][1]
            lo, hi = self.span.get(x["scene"], (a, b))
            self.span[x["scene"]] = (min(lo, a), max(hi, b))
        self.order = sorted(self.span, key=lambda k: self.span[k][0])
        # light lip-sync: a character speaking (frontal face found) moves the mouth with the voice's loudness
        self.env = {j: loudness_envelope(voices[j][0]) for j, x in enumerate(lines)
                    if x.get("speaker") and self.scene[x["scene"]].mouth is not None}

    def mouth(self, j, t):
        env = self.env.get(j)
        if env is None or not len(env):
            return 0.0
        return float(env[min(len(env) - 1, max(0, int((t - self.starts[j]) / ENV_STEP)))])

    def picture(self, k, t, mouth=0.0):
        a, b = self.span[k]
        u = (t - a) / max(b - a, 1e-3)
        rgb = self.scene[k].frame(u, t, mouth)
        return self.air[k].tint(rgb, t)

    def line_at(self, t):
        return max(j for j, s in enumerate(self.starts) if s <= t) if t < self.speech else len(self.lines) - 1

    def frame(self, i):
        t = i / FPS
        j = self.line_at(t)
        k = self.lines[j]["scene"]
        rgb = self.picture(k, t, self.mouth(j, t) if t < self.speech else 0.0)
        since = t - self.span[k][0]
        if self.impact.get(k) and 0 <= since < .7:          # a strike: the camera jolts, a flash of light
            amp = 16 * (1 - since / .7)
            rgb = np.roll(rgb, (int(amp * math.sin(since * 47)), int(amp * math.cos(since * 39))), axis=(0, 1))
            if since < .22:
                rgb = rgb + (255 - rgb) * (.45 * (1 - since / .22))
        pos = self.order.index(k)
        if pos + 1 < len(self.order):                       # dissolve into the next scene
            nk = self.order[pos + 1]
            start = self.span[nk][0]
            if start - .4 <= t < start:
                a = (t - (start - .4)) / .4
                rgb = rgb * (1 - a) + self.picture(nk, t) * a
        if t > self.total - LOOP:                           # back to the first picture: the Short loops
            a = (t - (self.total - LOOP)) / LOOP
            rgb = rgb * (1 - a) + self.scene[self.order[0]].frame(0.0, 0.0) * a
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
        self.air[k].draw(im, t)
        if self.GRADE is not None:          # film colour, vignette, grain (and bars): the words stay crisp on top
            import depth_camera
            im = depth_camera.grade(im, seed=i, **self.GRADE).convert("RGBA")
        self.overlay(im, t, j)
        return im.convert("RGB")

    def overlay(self, im, t, j):
        """The words on screen (the Short's layout; the episode draws its own)."""
        line = self.lines[j]
        if t < HOOK:
            big_question(im, self.lines[0]["text"], 1.0 if t < HOOK - .4 else (HOOK - t) / .4)
            pill(im, self.p.get("note", DISCLAIMER), 120, 34, (60, 30, 10))
            pill(im, self.p.get("badge") or f"भाग {self.n} | {self.p['title']}", 1640, 38)
        elif line["kind"] in ("cliff", "next") and t < self.speech:
            big_question(im, line["text"])
            if line["kind"] == "next":
                pill(im, self.p.get("next_text") or NEXT[self.n], 1640, 40, (170, 22, 12))
        elif t < self.speech:
            dur = (self.starts[j + 1] if j + 1 < len(self.starts) else self.speech) - self.starts[j]
            parts = _chunks(line["text"])
            caption(im, parts[min(len(parts) - 1, int((t - self.starts[j]) / max(dur, .1) * len(parts)))])
            if line.get("speaker"):                         # samvad: who is speaking
                pill(im, line["speaker"], 1250, 38, line.get("speaker_color", (120, 40, 10)))

    def encode(self, first, last, dst, threads=1):
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{self.w}x{self.h}", "-r", str(FPS), "-i", "-", "-frames:v", str(last - first), "-an",
               "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-threads", str(threads), "-pix_fmt", "yuv420p", str(dst)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for i in range(first, last):
                proc.stdin.write(self.frame(i).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"ffmpeg failed while rendering {dst}")


def _seconds(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


def render(p, n, lines, voices, images, dst, work, jobs=None, frames=None):
    """Silent frames in `jobs` parts at the same time, joined in order, the narration on top (then the music bed)."""
    import multiprocessing
    import festival_video
    work.mkdir(parents=True, exist_ok=True)
    narration = work / f"narration-{n}.wav"
    lst = work / f"voices-{n}.txt"
    lst.write_text("".join(f"file '{Path(a).resolve()}'\n" for a, _ in voices), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(narration)], check=True)
    fr = (frames or Frames)(p, n, lines, voices, images)
    jobs = max(1, min(jobs or festival_video.JOBS, fr.count // (FPS * 5) or 1))
    cuts = [fr.count * k // jobs for k in range(jobs + 1)]
    parts = [work / f"part{n}-{k}.mp4" for k in range(jobs)]
    if jobs == 1:
        fr.encode(0, fr.count, parts[0], 2)
    else:
        ctx = multiprocessing.get_context("fork")
        procs = [ctx.Process(target=fr.encode, args=(cuts[k], cuts[k + 1], parts[k], 1)) for k in range(jobs)]
        for pr in procs:
            pr.start()
        for pr in procs:
            pr.join()
        if any(pr.exitcode for pr in procs):
            raise RuntimeError(f"a render part failed for part {n}")
    for k, part in enumerate(parts):
        got = festival_video._count_frames(part)
        if got != cuts[k + 1] - cuts[k]:
            raise RuntimeError(f"part {n} render piece {k} has {got} frames, expected {cuts[k + 1] - cuts[k]}")
    joined = work / f"part{n}-frames.txt"
    joined.write_text("".join(f"file '{x.resolve()}'\n" for x in parts), encoding="utf-8")
    silent = work / f"part{n}-silent.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(joined),
                    "-c", "copy", str(silent)], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(narration),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "apad",
                    "-t", f"{fr.total:.3f}", str(dst)], check=True)
    return fr


def thumbnail(dst, p, n, image):
    im = motion.cover(Image.open(image), motion.W, motion.H).convert("RGBA")
    big_question(im, p["parts"][n - 1]["hook"])
    pill(im, p.get("badge") or f"भाग {n} | {p['title']}", 1560, 48, (170, 22, 12))
    pill(im, p.get("note", DISCLAIMER), 1680, 32, (60, 30, 10))
    im.convert("RGB").save(dst, quality=92)


# ---------- the whole story ----------

def finish_epic_audio(src, dst):
    """देव-असुर कथा: the original war-drum bed (music_bed.make_epic) under the voice, dipping while it speaks."""
    import tempfile
    import music_bed
    with tempfile.TemporaryDirectory() as tmp:
        bed = music_bed.make_epic(Path(tmp) / "bed.wav", _seconds(src) + 1)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-i", str(bed),
                        "-filter_complex", "[0:a]aformat=channel_layouts=stereo,asplit[v][sc];"
                        "[1:a]aformat=channel_layouts=stereo,volume=0.5[b];"
                        "[b][sc]sidechaincompress=threshold=0.03:ratio=3:attack=60:release=700[bd];"
                        "[v][bd]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart", str(dst)], check=True)


def produce(idea, out, work=None, ask=None, voice=None, images=None, katha=None):
    """Script → pictures → voice → three moving Shorts. Nothing is uploaded."""
    import independent_quality as quality
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(work or out / "work")
    work.mkdir(parents=True, exist_ok=True)
    script = work / "script.json"
    p = json.loads(script.read_text(encoding="utf-8")) if script.exists() else plan(idea, ask, katha)
    style = paurani.STYLE if p.get("katha") else STYLE
    script.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    parts = [lines_of(p, n) for n in range(1, PARTS + 1)]
    every = [x for part in parts for x in part]
    if images is None:
        import media
        images = lambda lines: media.make_images(str(work), lines, style=style)   # noqa: E731
    images([x for x in every if x["kind"] == "scene"])          # scenes 2 and 5 reuse a picture: 4 per part
    if voice is None:
        import bhakti_voice
        def voice(lines):
            return bhakti_voice.make_voices(str(work / "voice"), [{"text": x["text"], "mood": "normal", "bhav": x.get("bhav"), "who": x.get("who", "narrator"), "lead": x.get("lead", 0)} for x in lines],
                                            profile="pandit-short", budget=PARTS * 74.0)   # rests shrink only past ~74 s a part
    voices = voice(every)                                                      # one voice for the whole story
    import bhakti_voice
    import media
    report = dict(title=p["title"], idea=idea, voice=bhakti_voice.LAST_PROVIDER, parts={})
    k, texts = 0, []
    for n, lines in enumerate(parts, 1):
        vs = voices[k:k + len(lines)]
        k += len(lines)
        pics = {x["scene"]: media.image_file(str(work), x["image"]) for x in lines}   # shared files for paired scenes
        raw = work / f"part{n}-raw.mp4"
        fr = render(p, n, lines, vs, pics, raw, work)
        quality.verify_narration(raw)
        (finish_epic_audio if p.get("katha") else quality.finish_katha_audio)(raw, out / f"part{n}.mp4")
        sec = _seconds(out / f"part{n}.mp4")
        if not PART_SECONDS[0] <= sec <= PART_SECONDS[1]:
            raise ValueError(f"Kahani part {n} is {sec:.1f}s (should be {PART_SECONDS[0]:.0f}-{PART_SECONDS[1]:.0f}s)")
        lufs, peak = quality.loudness(out / f"part{n}.mp4")
        thumbnail(out / f"thumbnail{n}.jpg", p, n, pics[0])
        report["parts"][n] = dict(seconds=round(sec, 2), frames=fr.count, scenes=len(pics), lufs=lufs, true_peak=peak,
                                  depth=motion.LAST_DEPTH, words=sum(len(x["text"].split()) for x in lines))
        part = p["parts"][n - 1]
        title = f"{part['hook']} | {p['title']} भाग {n} | " + ("पौराणिक कथा" if p.get("katha") else "भक्ति कहानी")
        title = title[:95]
        note = p.get("note", DISCLAIMER)
        desc = (f"{p['title']} — भाग {n}/{PARTS}। " + (f"{note}।" if p.get("katha") else f"{note}, भक्ति भाव और सीख के लिए।") + "\n\n"
                + " ".join(s["text"] for s in part["scenes"][:2]) + " …\n\n"
                + (f"भाग {n + 1} कल आएगा — चैनल सब्सक्राइब करें 🔔" if n < PARTS else "पूरी कहानी: भाग 1, 2 और 3 देखें।")
                + "\n\nAI की मदद से बनाई गई तस्वीरें और आवाज़।\n"
                + ("#पौराणिककथा #देवअसुर #shorts #सनातन" if p.get("katha") else "#भक्तिकहानी #कहानी #shorts #सनातन"))
        texts.append(f"===== part{n}.mp4 (thumbnail{n}.jpg) =====\n{title} #shorts\n\n{desc}\n\n"
                     f"पिन कमेंट: 🙏 आपके हिसाब से आगे क्या हुआ होगा? कमेंट में लिखिए!\n")
    (out / "youtube.txt").write_text("\n".join(texts), encoding="utf-8")
    (out / "script.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    report["review"] = "स्वचालित जाँच पास; अपलोड से पहले एक बार देखें-सुनें। YouTube पर 'altered or synthetic content' विकल्प सही चुनें।"
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("idea", nargs="?", default="")
    ap.add_argument("--katha", choices=sorted(paurani.CATALOG), help="a देव-असुर कथा instead of an imaginary story")
    ap.add_argument("--out", required=True)
    ap.add_argument("--work")
    a = ap.parse_args()
    if not a.katha and len(a.idea.strip()) < 3:
        ap.error("give an idea or --katha")
    print(json.dumps(produce(a.idea or paurani.CATALOG[a.katha]["name"], a.out, a.work, katha=a.katha), ensure_ascii=False, indent=1))
