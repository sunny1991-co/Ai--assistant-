"""Every key of the three channels in one table: is it saved, does it work now, how much free limit is left.

Owner (23 Dec): "sari keys jo hamen chahiye vah chalni chahiye". Read-only and tiny: one-word voice, one-word text, the
rest only account look-ups. Prints names and states, never a key or an account name.

    python studio/all_keys.py          → table; ends with exit code 1 when a key that is saved does not work
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

CHANNELS = (("SANATAN", "भजन और भाग्य"), ("KHOJ", "सच समझो"), ("QUIZ", "Exam Adda"), ("", "साझा"))


def call(url, body=None, headers=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                 {"Content-Type": "application/json", "User-Agent": "studio-key-check", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception:  # noqa: BLE001
        return 0, {}


def key(name, channel=""):
    return os.environ.get(name + (f"_{channel}" if channel else ""), "").strip()


def said(code, good):
    """(works, what to show). None = the key is right but its free limit is used up for now, or the service is busy."""
    if code == 200:
        return True, good
    if code in (402, 429):
        return None, "key सही, पर आज की limit/credit ख़त्म"
    if code in (0, 500, 502, 503, 504):
        return None, f"सेवा अभी व्यस्त ({code})"
    return False, f"नहीं चली (HTTP {code})"


def gemini(k):
    code, _ = call(f"https://generativelanguage.googleapis.com/v1beta/models?key={k}")
    if code != 200:
        return said(code, "")
    worst = None
    for model in ("gemini-3.8-flash", "gemini-flash-latest", "gemini-flash-lite-latest"):
        code, _ = call(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={k}",
                       {"contents": [{"parts": [{"text": "Say ok"}]}], "generationConfig": {"maxOutputTokens": 5}})
        if code == 200:
            return True, f"लिख रही ({model})"
        worst = code if code != 404 else worst
    return None, "key सही, पर आज की limit ख़त्म" if worst == 429 else f"key सही, सेवा अभी व्यस्त ({worst})"


def sarvam(k):
    code, _ = call("https://api.sarvam.ai/text-to-speech", {"text": "नमस्ते", "target_language_code": "hi-IN",
                                                           "speaker": "simran", "model": "bulbul:v3"},
                   {"api-subscription-key": k})
    return said(code, "आवाज़ बन रही")


def cloudflare(token, account):
    if not account:
        return False, "Account ID नहीं रखी"
    code, _ = call(f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/models/search?per_page=1",
                   headers={"Authorization": "Bearer " + token})
    return said(code, "तस्वीरें बन सकती हैं")


def huggingface(token):
    try:
        from huggingface_hub import HfApi
        q = HfApi(token=token).get_zero_gpu_quota()
        return (True if q.remaining >= 45 else None), f"{q.remaining:.0f}/{q.base:.0f} GPU सेकंड बाक़ी"
    except Exception as exc:  # noqa: BLE001 — never the message: it could name the account
        return False, f"नहीं चली ({type(exc).__name__})"


def kaggle(user, token):
    if not user:
        return False, "username नहीं रखा"
    with tempfile.TemporaryDirectory() as d:
        env = {k: v for k, v in os.environ.items() if not k.startswith("KAGGLE")}
        env.update(KAGGLE_USERNAME=user, KAGGLE_API_TOKEN=token, KAGGLE_KEY=token, KAGGLE_CONFIG_DIR=d)
        try:
            p = subprocess.run(["kaggle", "kernels", "list", "--mine", "--page-size", "1"], env=env, capture_output=True,
                               timeout=60)
        except Exception as exc:  # noqa: BLE001
            return None, f"जाँच नहीं हुई ({type(exc).__name__})"
    return (True, "लॉगिन सही") if p.returncode == 0 else (False, "लॉगिन नहीं हुआ")


def jobs():
    """[(channel, service, check or None when the key is not saved)]"""
    out = []

    def add(who, service, k, run):
        out.append((who, service, run if k else None))
    for c, who in CHANNELS:
        g, s, h = key("GEMINI_API_KEY", c), key("SARVAM_API_KEY", c), key("HF_TOKEN", c)
        cf, acc = key("CF_API_TOKEN", c), key("CF_ACCOUNT_ID", c)
        kt, ku = key("KAGGLE_API_TOKEN", c), key("KAGGLE_USERNAME", c)
        add(who, "Gemini", g, lambda g=g: gemini(g))
        add(who, "Sarvam", s, lambda s=s: sarvam(s))
        add(who, "Cloudflare", cf, lambda cf=cf, acc=acc: cloudflare(cf, acc))
        add(who, "Hugging Face", h, lambda h=h: huggingface(h))
        add(who, "Kaggle", kt, lambda kt=kt, ku=ku: kaggle(ku, kt))
    for service, name, run in (
            ("Gemini 2", "GEMINI_API_KEY_2", gemini), ("Sarvam 2 (Exam Adda)", "SARVAM_API_KEY_QUIZ_2", sarvam),
            ("Groq", "GROQ_API_KEY", lambda k: said(call("https://api.groq.com/openai/v1/models",
                                                       headers={"Authorization": "Bearer " + k})[0], "चल रही")),
            ("Pixabay", "PIXABAY_API_KEY", lambda k: said(call(f"https://pixabay.com/api/videos/?key={k}&q=india&per_page=3")[0], "चल रही")),
            ("Pixabay 2", "PIXABAY_API_KEY_2", lambda k: said(call(f"https://pixabay.com/api/videos/?key={k}&q=india&per_page=3")[0], "चल रही")),
            ("Freesound", "FREESOUND_API_KEY", lambda k: said(call(f"https://freesound.org/apiv2/search/text/?query=bell&page_size=1&token={k}")[0], "चल रही")),
            ("YouTube Data", "YOUTUBE_API_KEY", lambda k: said(call(f"https://www.googleapis.com/youtube/v3/i18nLanguages?part=snippet&key={k}")[0], "चल रही"))):
        k = key(name)
        add("साझा", service, k, lambda k=k, run=run: run(k))
    return out


def main():
    todo = jobs()
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda j: j[2]() if j[2] else ("", "नहीं रखी"), todo))
    print("| चैनल | सेवा | हाल | बात |\n|---|---|---|---|")
    for (who, service, _), (ok, text) in zip(todo, got):
        print(f"| {who} | {service} | {'⚪' if ok == '' else '✅' if ok else '⏳' if ok is None else '❌'} | {text} |")
    return 1 if any(ok is False for ok, _ in got) else 0


if __name__ == "__main__":
    sys.exit(main())
