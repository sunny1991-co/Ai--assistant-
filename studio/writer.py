"""AI script writer. Gemini (with Google Search, so facts come with real sources) when GEMINI_API_KEY is set,
otherwise Sarvam (SARVAM_API_KEY). Returns the script dict used by scriptmd.dump()."""
import base64, json, os, re, urllib.request, urllib.error

EDITORIAL_GUIDE = """Choose the angle from the actual topic, including mixed topics. Follow one recognisable object, person at work (an illustrative role), or question through the story.
For farming, show the crop, place and stage of work. Specify season or local conditions when they matter. For a business or supply chain, follow the product from input to customer and explain who does what. Give a price or cost only with a source, place, date and unit; distinguish sales from profit. A story can work without any figures.
For food, craft and machines, show the visible change and what causes it. For history and heritage, anchor the story in a documented object, place or period; clearly identify an uncertain interpretation. For science and other discoveries, start with an observation, then show how the explanation is supported.
Speak to one curious friend in everyday Hindi. Give them something specific to notice, then answer in the next beat. Vary the openings and let a surprising detail earn the joke or verse. For example, replace 'अब हम वर्गीकरण की प्रक्रिया समझेंगे' with 'देखो, ये छोटे आलू अलग क्यों रखे जा रहे हैं?' only when that action is actually shown. Invent no interviews or quotes. Never read camera instructions aloud. Keep technical words when needed and explain them on first use. For a visual puzzle, give the viewer a fair turn: frame the whole clue in the opening image, direct attention to a specific feature without naming the answer, then show the same feature closely as Khoji reveals it. Keep opening badges and tags from giving away the answer. Leave like and subscribe invitations to the rendered closing card."""

RULES = EDITORIAL_GUIDE + "\n\n" + """You write scripts for a Hindi YouTube channel "सच समझो". The narrator is a friendly explorer voice called खोजी (Khoji) in these rules; he is never shown on screen (owner, 15 Dec) and never says his own name or talks about himself.
Topic: {topic}

Choose how to tell this particular discovery: a prediction and reveal, a comparison, or a journey following an object. Choose the one the evidence fits. Let Khoji talk to one viewer: invite a specific observation, leave a beat to look, then answer in everyday Hindi. Vary sentence openings. Design each picture to reveal the exact clue being discussed; keep the important detail centrally framed. For the long, build three distinct questions that follow naturally from each answer.
Write TWO scripts on this topic:
- "short": 90-150 seconds (owner, 19 Dec: 1-3 minutes, never over 170 s): 12-18 lines, about 200-320 spoken Hindi words in total. Hook in the first line, the full answer, one safety or myth point, a short recap.
- "long": the full story of 6-7 minutes: 60 to 70 lines, about 1050-1250 Hindi words in total. Slow, clear, lots of interesting information, step by step.

Hard rules:
1. Simple spoken Hindi in Devanagari, like talking to a friend. Each line is 1-2 short sentences (max ~22 words).
2. Open the Short on one visible clue and a specific question in one breath that makes the viewer curious. Each next line gives one real clue or step that builds the curiosity; the full result comes in the last two lines. Open the long on a different observation from the same discovery. Within the first three lines show what the viewer will understand. Skip greetings and channel introductions. Give both openings a concrete close-up image and plain delivery.
3. The Short ends on the result, said clearly and strongly, followed by one warm, hopeful line: what this fact means for the viewer or for India (true to the sources, no false promise, no advice). The long follows evidence step by step: what we see, why it happens, and how we know, and ends the same way: the clear result, then a hopeful closing line.
4. Write numbers in Hindi words in "text" (e.g. "चौंतीस किलो"), so the voice reads them well. "badge" may use digits.
5. Cover factual discoveries across farming, business, markets, food, machines, history, crafts, nature and everyday life. NO company or brand names or company history, NO specific government, party or politics, NO specific living person. No medical or money advice.
6. Every number or surprising fact must be true and supported by at least TWO independent reliable sources (official bodies, universities, encyclopedias, science magazines). If you are not sure, leave the fact out.
7. "mood" is Khoji's face for that line: normal, happy, laugh, sad, angry, wow, shy. Use "normal" for most lines. Use another mood ONLY when the line really carries that feeling: laugh only for a real joke, sad for a sad fact, angry only for a strong warning ("ये मत करना!"), wow for an amazing fact, shy for a thank-you. Never write laughing sounds like "हा हा" or "हे हे" in the text.
8. "image": an English prompt for ONE picture that shows exactly what this line says (objects, place, action). Cinematic, no text, no letters, no logos, no brand, no famous person. Never show Khoji, a cartoon boy or the narrator: Khoji is added separately; line 1 shows the most exciting picture of the topic itself. Use "same" (keep the previous picture) at most for one line in a row, so the pictures keep changing.
9. "badge": optional short big text with the key number (e.g. "10 लाख फोन = 34 किलो सोना"), only on 3-6 key lines. "tag": only "कदम 1", "कदम 2"... on the lines of a step-by-step process, otherwise empty.
10. "style": make Khoji entertaining like a Bollywood hero at the right moments:
   - "filmy": write Khoji's own dialogue in two spoken beats. First point to something the viewer can see; after an em dash, land a short reveal that changes how we read the clue. Use a concrete verb. Avoid stock hero lines, threats, actor references and repeated catchphrases.
   - "shayari": two short, balanced lines separated by " / ". Use an easy rhyme with different end words. The first line paints a picture; the second discovers something in it. Keep the underlying facts intact and use words a child might actually say.
   Short: one original filmy dialogue and one short shayari on separate beats. Put both in the spoken text. Let Khoji smile and invite the viewer to solve the clue with him. Long: two of each, spaced across distinct discoveries. Keep the first line conversational and reserve the performance for a payoff. Give the pair different punchlines.
11. Accuracy over drama: never use absolute words (सारा, हमेशा, कभी नहीं, सबसे, हर) unless strictly true — prefer "ज़्यादातर", "लगभग", "माना जाता है". Never invent details of a story (who, what tool, how) that the sources do not say. A warning takes at most 3 lines in a row; no more than 3 lines in a row with the same strong mood.
12. Make it entertaining: a hook question at the start, one or two light jokes, a "मज़ेदार किस्सा" if one exists, a safety warning if the topic has danger, and a short recap before the end.

For each format, silently compare three Hindi titles drawn from that script's actual scenes. Pick the most specific, conversational one. Lead with a recognizable object, dilemma or surprising detail; promise only the answer the viewer gets. Vary the construction by topic. Avoid channel-name prefixes, generic 'का सच', invented stakes and unsupported numbers. Name the thing itself in the first words, as people type it in search ("गैस सिलेंडर के नीचे छेद क्यों होता है?", not "वह गोल छेद किसलिए बना है?"); never start with वह/यह/ये or a date. A question title ends with "?". short_title also names the thing.
Choose thumbnail_scene as the one-based LONG scene number that most clearly illustrates the title. Prefer an early scene when equally clear.

Reply with ONLY a JSON object (no markdown) in this form:
{{"slug": "english-kebab-case-short-name", "topic": "Hindi topic title", "title": "YouTube title in Hindi (max 70 chars)",
 "short_title": "Hindi title for the specific clue answered in the Short (max 65 chars)", "thumbnail_scene": 1, "thumbnail_text": "2-4 Hindi words that name the thing and the surprise or stake, e.g. गैस सिलेंडर में छेद क्यों?",
 "description": "2-3 line Hindi YouTube description", "tags": ["8-12 tags, Hindi and English"],
 "sources": [{{"name": "source name", "url": "https://..."}}],
 "short": [{{"mood": "normal", "style": "", "text": "...", "image": "...", "badge": "", "tag": ""}}],
 "long": [{{"mood": "normal", "style": "", "text": "...", "image": "...", "badge": "", "tag": ""}}]}}"""


class ApiError(RuntimeError):
    def __init__(self, msg, code):
        super().__init__(msg); self.code = code


def _post(url, body, headers, timeout=300):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    try:
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    except urllib.error.HTTPError as e:
        raise ApiError(f"{url.split('/')[2]} error {e.code}: {e.read()[:400].decode('utf-8', 'replace')}", e.code)


def _get(url, timeout=60):
    return json.load(urllib.request.urlopen(url, timeout=timeout))


def _json_from(text):
    """Find the script JSON in the answer, even with extra text or several JSON blocks around it."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    text = re.sub(r"```(?:json)?", "", text)
    dec, best = json.JSONDecoder(), None
    for variant in (text, re.sub(r",\s*([}\]])", r"\1", text)):
        for m in re.finditer(r"\{", variant):
            try:
                obj, _ = dec.raw_decode(variant, m.start())
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and ("long" in obj or "short" in obj):
                size = len(obj.get("long") or []) + len(obj.get("short") or [])
                if best is None or size > best[0]:
                    best = (size, obj)
        if best:
            return best[1]
    raise RuntimeError("AI ne script poori nahi likhi (JSON nahi mila). Dobara chalaiye.")


GEM = "https://generativelanguage.googleapis.com/v1beta/models"
_GEMINI_ACTIVE_KEY = None
BAD_MODEL = re.compile(r"(preview|exp|tts|image|live|audio|embed|robotic|thinking|computer|vision|native|learnlm|-\d{3}$)", re.I)


def order_models(names):
    """Same choice as the Sahayak app (web/js/gemini.js): newest gemini-N-flash first, then flash-latest, then lite."""
    ver = lambda n: float(re.match(r"gemini-(\d+(?:\.\d+)?)", n).group(1))
    ok = [n for n in names if not BAD_MODEL.search(n)]
    flash = sorted([n for n in ok if re.fullmatch(r"gemini-[\d.]+-flash", n)], key=ver, reverse=True)
    lite = sorted([n for n in ok if re.fullmatch(r"gemini-[\d.]+-flash-lite", n)], key=ver, reverse=True)
    latest = [n for n in ("gemini-flash-latest",) if n in names]
    return flash + latest + lite


def gemini_models(key):
    names, page = [], ""
    try:
        for _ in range(10):
            r = _get(f"{GEM}?pageSize=1000&key={key}" + (f"&pageToken={page}" if page else ""))
            names += [m["name"].split("/", 1)[-1] for m in r.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
            page = r.get("nextPageToken")
            if not page:
                break
    except Exception as e:
        print("Gemini model list failed:", type(e).__name__)
    return order_models(names) or ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-flash"]


def _gemini_keys(primary=None):
    """Primary key first unless this process already failed over; never print either value."""
    global _GEMINI_ACTIVE_KEY
    # _3 is the owner's common key, kept as the last backup behind a channel's own keys
    values = [primary, os.environ.get("GEMINI_API_KEY"), os.environ.get("GEMINI_API_KEY_2"),
              os.environ.get("GEMINI_API_KEY_3")]
    out = []
    for value in values:
        value = str(value or "").strip()
        if value and value not in out:
            out.append(value)
    if _GEMINI_ACTIVE_KEY in out:
        out.remove(_GEMINI_ACTIVE_KEY)
        out.insert(0, _GEMINI_ACTIVE_KEY)
    return out


def _activate_gemini_key(key):
    global _GEMINI_ACTIVE_KEY
    _GEMINI_ACTIVE_KEY = key


def _next_gemini_key(keys, current):
    global _GEMINI_ACTIVE_KEY
    try:
        index = keys.index(current)
        _GEMINI_ACTIVE_KEY = keys[index + 1] if index + 1 < len(keys) else current
    except ValueError:
        _GEMINI_ACTIVE_KEY = current


def _quota_error(exc):
    """Only quota/rate-limit responses trigger key rotation; invalid keys do not."""
    if getattr(exc, "code", None) == 429:
        return True
    return getattr(exc, "code", None) == 403 and bool(
        re.search(r"RESOURCE_EXHAUSTED|quota|rate.?limit|per.?day|daily limit|requests per minute|tokens per minute", str(exc), re.I)
    )


def gemini(prompt, key):
    """Try the primary Gemini key, then its backup only on quota/rate limits."""
    keys = _gemini_keys(key)
    if not keys:
        raise RuntimeError("Gemini API key nahi mili")
    last = None
    for key_no, active_key in enumerate(keys, 1):
        quota_hit = False
        for model in gemini_models(active_key)[:6]:
            for search in (True, False):
                body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.8, "maxOutputTokens": 32000}}
                if search:
                    body["tools"] = [{"google_search": {}}]
                try:
                    d = _post(f"{GEM}/{model}:generateContent?key={active_key}", body, {})
                except ApiError as e:
                    last = e
                    print(f"Gemini key {key_no}, {model}{' + search' if search else ''}: {e.code}")
                    if _quota_error(e):
                        quota_hit = True
                        print(f"Gemini key {key_no} quota reached; switching to backup key", flush=True)
                        break
                    if e.code == 404:
                        break
                    if search and e.code in (400, 403):
                        continue
                    break
                except (TimeoutError, urllib.error.URLError, ConnectionError) as e:
                    last = e
                    print(f"Gemini key {key_no}, {model}: {type(e).__name__}")
                    break
                c = (d.get("candidates") or [{}])[0]
                answer = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
                if not answer.strip():
                    last = RuntimeError(f"{model}: empty answer ({c.get('finishReason', '?')})")
                    continue
                found = []
                for ch in (c.get("groundingMetadata") or {}).get("groundingChunks", []):
                    w = ch.get("web") or {}
                    if w.get("uri"):
                        found.append({"name": w.get("title", "web"), "url": w["uri"]})
                _activate_gemini_key(active_key)
                return answer, found, f"Gemini {model}" + (" + Google Search" if search else "")
            if quota_hit:
                break
        if quota_hit:
            _next_gemini_key(keys, active_key)
            continue
        if last:
            break
    raise RuntimeError(f"Gemini nahi chala: {last}")


PLAIN_MODELS = ("gemini-flash-latest", "gemini-2.5-flash")
# 22 Dec: each model has its own free daily limit. Quiz 1 stopped at the first model's 429 and the day lost its
# CA/GK/Computer/Science questions; with these models a quota error moves to the next model of the same key first.
QUOTA_MODELS = ("gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest", "gemini-2.5-flash-lite")


LITE_MODEL = "gemini-flash-lite-latest"


def gemini_plain(prompt, key, models=PLAIN_MODELS, next_model_on_quota=False):
    """The asked models first; when they are out of quota or busy, the light model, whose free daily limit is its own.

    24 Dec: a festival video stopped because gemini-flash-latest had no requests left on any key, while the light
    model still answered on every key."""
    try:
        return _gemini_plain(prompt, key, models, next_model_on_quota)
    except (ApiError, RuntimeError) as first:
        busy = isinstance(first, ApiError) and (_quota_error(first) or first.code == 404 or first.code >= 500)
        if not busy or LITE_MODEL in models:
            raise
        print(f"Gemini: asked models not free now ({first.code}); trying {LITE_MODEL}", flush=True)
        try:
            return _gemini_plain(prompt, key, (LITE_MODEL,), next_model_on_quota)
        except (ApiError, RuntimeError):
            raise first


def _gemini_plain(prompt, key, models=PLAIN_MODELS, next_model_on_quota=False):
    """One request per model; rotate to the backup key only on quota/rate-limit errors (with
    next_model_on_quota, first to the key's next model, whose daily limit is separate)."""
    keys = _gemini_keys(key)
    if not keys:
        raise RuntimeError("Gemini API key nahi mili")
    last = None
    for key_no, active_key in enumerate(keys, 1):
        quota_hit = False
        for model in models:
            body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.8, "maxOutputTokens": 8000, "responseMimeType": "application/json"}}
            try:
                d = _post(f"{GEM}/{model}:generateContent?key={active_key}", body, {}, timeout=240)
            except ApiError as e:
                last = e
                print(f"Gemini key {key_no}, {model}: {e.code}", flush=True)
                if _quota_error(e):
                    quota_hit = True
                    if next_model_on_quota:
                        print(f"Gemini key {key_no}, {model}: limit reached; next model", flush=True)
                        continue
                    print(f"Gemini key {key_no} quota reached; switching to backup key", flush=True)
                    break
                if e.code == 404 or (next_model_on_quota and e.code == 503):
                    continue
                raise
            c = (d.get("candidates") or [{}])[0]
            answer = "".join(part.get("text", "") for part in c.get("content", {}).get("parts", []))
            if not answer.strip():
                raise RuntimeError(f"{model}: empty answer ({c.get('finishReason', '?')})")
            _activate_gemini_key(active_key)
            return answer, model
        if quota_hit:
            _next_gemini_key(keys, active_key)
            continue
        if last:
            break
    if isinstance(last, ApiError):
        raise last
    raise RuntimeError(f"Gemini quota/key error: {last}")


def gemini_with_images(prompt, images, key):
    """Gemini reads pictures too; quota/rate limits automatically move to the backup key."""
    keys = _gemini_keys(key)
    if not keys:
        raise RuntimeError("Gemini API key nahi mili")
    parts = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(b).decode()}} for b in images]
    last = None
    for key_no, active_key in enumerate(keys, 1):
        quota_hit = False
        for model in gemini_models(active_key)[:6]:
            try:
                d = _post(f"{GEM}/{model}:generateContent?key={active_key}",
                          {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0.8, "maxOutputTokens": 8000}}, {})
            except ApiError as e:
                last = e
                print(f"Gemini key {key_no}, {model} (pictures): {e.code}")
                if _quota_error(e):
                    quota_hit = True
                    print(f"Gemini key {key_no} quota reached; switching to backup key", flush=True)
                    break
                if e.code == 404 or e.code >= 500:
                    continue
                raise
            c = (d.get("candidates") or [{}])[0]
            answer = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
            if answer.strip():
                _activate_gemini_key(active_key)
                return answer
            last = RuntimeError(f"{model}: empty answer ({c.get('finishReason', '?')})")
        if quota_hit:
            _next_gemini_key(keys, active_key)
            continue
        if last:
            break
    raise RuntimeError(f"Gemini nahi chala: {last}")

def sarvam(prompt, key):
    d = _post("https://api.sarvam.ai/v1/chat/completions",
              {"model": os.environ.get("SARVAM_CHAT_MODEL", "sarvam-105b"), "messages": [{"role": "user", "content": prompt}],
               "max_tokens": 30000, "temperature": 0.7}, {"api-subscription-key": key})
    m = d["choices"][0]["message"]
    return m.get("content") or "", []


GROQ = "https://api.groq.com/openai/v1"
# Preferred first; only models the key's /models list shows are used (22 Dec: owner's free key, 11 models)
GROQ_PREFER = ("openai/gpt-oss-120b", "llama-3.3-70b-versatile", "moonshotai/kimi-k2-instruct-0905",
               "moonshotai/kimi-k2-instruct", "meta-llama/llama-4-maverick-17b-128e-instruct", "qwen/qwen3-32b",
               "openai/gpt-oss-20b", "meta-llama/llama-4-scout-17b-16e-instruct")
GROQ_UA = "Mozilla/5.0 (compatible; SahayakStudio/1.0)"


def groq_models(key, get=None):
    """The preferred chat models this key can use, best first."""
    if get is None:
        def get(url):
            import urllib.request
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "User-Agent": GROQ_UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
    have = {m.get("id") for m in get(f"{GROQ}/models").get("data", [])}
    return [m for m in GROQ_PREFER if m in have]


def groq_wait(exc):
    """Seconds Groq asks to wait after a per-minute limit (429 'try again in 12.3s'), at most 65; None otherwise."""
    if getattr(exc, "code", None) != 429 or "per day" in str(exc):
        return None
    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", str(exc))
    return min(65.0, (int(m.group(1) or 0) * 60 + float(m.group(2)) if m else 30.0) + 1)


def groq(prompt, key, post=None, models=None, sleep=None):
    """Owner (22 Dec): scripts are written with the free Groq key, so Gemini's daily limit is kept for watching
    and comparing the finished videos. Returns (text, model); the next model is tried on any error.
    23 Dec: a per-minute token limit (429) is waited out once instead of dropping to a weaker writer."""
    post = post or (lambda url, body, headers: _post(url, body, headers, timeout=180))
    if sleep is None:
        import time
        sleep = time.sleep
    models = models if models is not None else groq_models(key)
    if not models:
        raise RuntimeError("Groq: none of the preferred models is available")
    print("Groq models: " + ", ".join(models), flush=True)
    last = None
    for model in models:
        for attempt in (1, 2):
            try:
                body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.6, "max_tokens": 6000}
                if model.startswith("openai/gpt-oss"):   # 23 Dec v8: its thinking used every token, the answer was empty
                    body.update(reasoning_effort="low", include_reasoning=False)
                d = post(f"{GROQ}/chat/completions", body, {"Authorization": f"Bearer {key}", "User-Agent": GROQ_UA})
                text = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                if text.strip():
                    return text, model
                last = RuntimeError(f"empty reply from {model}")
                print(f"Groq {model}: empty reply" + (", asking once more" if attempt == 1 else ""), flush=True)
                continue
            except (ApiError, OSError, KeyError, IndexError, ValueError) as exc:
                last = exc
                print(f"Groq {model} failed: {str(exc)[:200]}", flush=True)
                wait = groq_wait(exc) if attempt == 1 else None
                if wait is None:
                    break
                print(f"Groq per-minute limit: waiting {wait:.0f} s", flush=True)
                sleep(wait)
    raise RuntimeError(f"Groq unavailable: {last}")


CF_TEXT_MODELS = ("@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/meta/llama-3.1-8b-instruct")

def cloudflare(prompt, account, token):
    """Backup writer: Cloudflare Workers AI with the account and token already used for images
    (free daily allocation shared with images; a model that needs the paid plan answers 403 and the next is tried)."""
    last = None
    for model in CF_TEXT_MODELS:
        try:
            d = _post(f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}",
                      {"messages": [{"role": "user", "content": prompt}], "max_tokens": 4000, "temperature": 0.7},
                      {"Authorization": f"Bearer {token}"}, timeout=180)
            r = d.get("result") or {}
            text = r.get("response") or ((r.get("choices") or [{}])[0].get("message") or {}).get("content")
            if isinstance(text, (dict, list)):
                text = json.dumps(text, ensure_ascii=False)
            if text:
                return text, model
            last = RuntimeError(f"empty reply from {model}")
        except (ApiError, OSError, KeyError, IndexError, ValueError) as exc:
            last = exc
            print(f"Cloudflare {model} failed: {str(exc)[:200]}", flush=True)
    raise RuntimeError(f"Cloudflare Workers AI unavailable: {last}")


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


REVIEW = EDITORIAL_GUIDE + "\n\n" + """You are a strict fact-checker and script editor for the Hindi family discovery channel "सच समझो" (narrator: खोजी).
Below is a DRAFT script as JSON. Check it line by line, fix what is wrong, and return the corrected script.

Check:
1. Every fact, number, date, name and story detail. Use Google Search if you can. If something is wrong, overstated or not supported by reliable sources, rewrite the line to the correct, careful version (or remove it). Absolute words (सारा, हमेशा, कभी नहीं, सबसे, हर) only when strictly true. A duty or rule ("अनिवार्य", "ज़रूरी", "नियम", "कानून", "जुर्माना", "बंद") only when an official government page states it for that group of people (adults vs children, etc.); otherwise say what the official page says (e.g. "सलाह दी जाती है"). What a card, QR code or chip stores only as the issuing body's official page says. Every word must be a real Hindi word spelt correctly; rewrite any garbled or misheard word.
2. Every source: keep only real, reliable pages that actually support the script (official bodies, universities, journals, encyclopedias). Replace or remove dead or doubtful links. At least 3 sources.
3. "mood" must fit the line: laugh only on a real joke, angry only on a warning, sad only on a sad fact, wow on an amazing fact; happy for a playful invitation or affectionate payoff; otherwise normal. Never more than 3 lines in a row with angry or sad; a warning is at most 3 lines.
4. "style" filmy / shayari: keep them (short: 1 filmy + 1 shayari on separate lines, long: 2 filmy + 2 shayari), original (no copied film lines, no actor or film names), shayari as "line one / line two" with rhyme. Read the lines aloud: replace generic boasts, forced rhymes and tongue-twisters with a visible detail and a clear payoff. Keep the em dash before a filmy reveal and the slash between the two verses.
5. Check that both openings start with visible evidence or a topic-specific question that creates curiosity. The Short builds clue by clue and gives its full answer in the last two lines, ending on a true, hopeful line (owner: "suru mein curiosity, last mein result ek dum hope bana ke"). Remove greetings, unsupported teasers and repetition. Check that each title and the thumbnail phrase match what viewers actually see.
   Numbers in words in "text". No company/brand history, no specific government or living person. No "हा हा" written.
6. Keep the length: keep the Short at 90-150 seconds (12-18 lines, about 200-320 words; shorten it if it is longer), long 55-70 lines. Keep each line's "image" unless you changed what the line is about (then write a new English image prompt, no text/logos, never Khoji).

Check that Khoji's invitation names something actually visible, the following shots build towards the answer, and the long explores distinct follow-up questions. Replace generic host patter with a specific action or observation suited to this topic.
Perform an editorial pass on the finished pair. Compare the meanings of consecutive lines:
merge paraphrases that explain the same step twice, even if they use different words. In the Short,
show the most revealing visible event within the first two shots, then explain how it happened.
Keep the question and its answer understandable when watched alone. In the long, line two must
introduce evidence or a concrete distinction. Replace promises about what the video will cover.
Match changed narration with its image and reselect thumbnail_scene if lines move. Preserve the
source-supported facts. Read each spoken line for natural Hindi and split breathless sentences.
Check that the story follows the angle the user requested. If it crosses topics (e.g. farm to shop), cover both. Replace textbook phrasing and delete any unsupported price, yield, earnings or anecdote.

Return ONLY the corrected JSON in exactly the same form as the draft, plus "notes": a list of short Hindi notes, one per change you made (what was wrong → what you changed). If nothing was wrong, "notes": [].

DRAFT:
{draft}"""


def _ok_script(x):
    return isinstance(x, dict) and len(_norm_lines(x.get("short"))) >= 5 and len(_norm_lines(x.get("long"))) >= 35


def opening_issues(script):
    issues = []
    for section in ("short", "long"):
        seen = set()
        for number, line in enumerate(script[section][:3], 1):
            words = " ".join(line["text"].split()).strip("।?! ")
            if words in seen:
                issues.append(f"{section} {number}: repeated opening line")
            seen.add(words)
            if any(phrase in words for phrase in ("इस वीडियो में आप", "आज हम जानेंगे", "आज हम बात करेंगे")):
                issues.append(f"{section} {number}: replace preview with the first piece of evidence")
    return issues


def review(s, gk, sk, quick=False):
    """Second AI pass: fact-check and fix the draft, so the owner gets a checked script."""
    draft = json.dumps({k: s.get(k) for k in ("slug", "topic", "title", "short_title", "thumbnail_scene", "thumbnail_text", "description", "tags", "sources", "short", "long")}, ensure_ascii=False)
    prompt = REVIEW.format(draft=draft)
    for old, new in (QUICK_REVIEW if quick else ()):
        prompt = prompt.replace(old, new)
    issues = opening_issues(s)
    if issues:
        prompt += "\nSpecific opening edits:\n" + "\n".join(issues)
    r, errs = None, []
    providers = (["gemini"] if gk else []) + (["sarvam"] if sk else [])
    repair_attempted = False
    for name in providers:
        try:
            if name == "gemini":
                text, found, who = gemini(prompt, gk)
            else:
                (text, found), who = sarvam(prompt, sk), "Sarvam"
            r = _json_from(text)
            if not _ok_script(r):
                raise RuntimeError("जाँच का जवाब अधूरा था")
            # the checked lines as the video reads them (a line without words is dropped, not a crash)
            remaining = opening_issues({"short": _norm_lines(r.get("short")), "long": _norm_lines(r.get("long"))})
            if remaining:
                prompt += "\nRewrite these opening lines before returning the full script: " + ", ".join(remaining)
                if name == providers[-1] and not repair_attempted:
                    repair_attempted = True
                    providers.append(name)
                raise RuntimeError(", ".join(remaining))
            break
        except Exception as e:
            r = None; errs.append(f"{name}: " + " ".join(str(e).split())[:90])
    if r is None:
        raise RuntimeError("स्क्रिप्ट की जाँच पूरी नहीं हुई। " + "; ".join(errs))
    s["short"], s["long"] = _norm_lines(r.get("short")), _norm_lines(r.get("long"))
    for k in ("title", "short_title", "thumbnail_scene", "thumbnail_text", "description", "tags"):
        if r.get(k):
            s[k] = r[k]
    srcs = [x for x in r.get("sources", []) if isinstance(x, dict) and x.get("url")] or s["sources"]
    seen = {x["url"] for x in srcs}
    s["sources"] = srcs + [x for x in found if x["url"] not in seen][:4]
    notes = [" ".join(str(n).split()) for n in (r.get("notes") or []) if str(n).strip()]
    s["notes"] = (notes or ["कोई गलती नहीं मिली।"]) + [f"जाँचा: {who}"]
    return s


def calm_streaks(lines, notes):
    """Code check: never more than 3 lines in a row that are angry (or sad)."""
    for mood in ("angry", "sad"):
        run = 0
        for l in lines:
            run = run + 1 if l["mood"] == mood else 0
            if run > 3:
                l["mood"] = "normal"; run = 0
                notes.append(f"लगातार {mood} भाव 3 लाइन से ज़्यादा था → एक लाइन सामान्य की।")


# 20 Dec (owner: "Haan teeno banao"): the quick fact categories (body science, temple history) win at 30-60 s.
SHORT_SPEC = ('"short": 90-150 seconds (owner, 19 Dec: 1-3 minutes, never over 170 s): 12-18 lines, about 200-320 '
              'spoken Hindi words in total. Hook in the first line, the full answer, one safety or myth point, a short recap.')
QUICK_SPEC = ('"short": 30-60 seconds (owner, 20 Dec: the quick fact Shorts that win in this category): 7-11 lines, about '
              '75-140 spoken Hindi words in total. Hook in the first line (the surprising fact as a question), the answer in '
              'plain words, one striking detail, a one-line result. At most one filmy or shayari line in the Short.')
QUICK_REVIEW = (("keep the Short at 90-150 seconds (12-18 lines, about 200-320 words; shorten it if it is longer)",
                 "keep the Short at 30-60 seconds (7-11 lines, about 75-140 words; shorten it if it is longer)"),
                ("(short: 1 filmy + 1 shayari on separate lines,", "(short: at most 1 filmy or shayari line,"))


def write(topic, quick=False):
    prompt = RULES.format(topic=topic)
    if quick:
        assert SHORT_SPEC in prompt
        prompt = prompt.replace(SHORT_SPEC, QUICK_SPEC)
    gk, sk = os.environ.get("GEMINI_API_KEY"), os.environ.get("SARVAM_API_KEY")
    text = None
    if gk:
        try:
            text, found, who = gemini(prompt, gk)
        except Exception as e:
            if not sk:
                raise
            print("Gemini failed, using Sarvam:", e)
    if text is None and sk:
        text, found = sarvam(prompt, sk)
        who = "Sarvam" + (" (Gemini nahi chala → Sarvam)" if gk else "")
    elif text is None:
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
    s["slug"] = re.sub(r"[^a-z0-9-]+", "-", str(s.get("slug", "")).lower()).strip("-")[:40].rstrip("-") or "khoj"
    s["writer"] = who
    s = review(s, gk, sk, quick)
    for sec in ("short", "long"):
        calm_streaks(s[sec], s["notes"])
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
