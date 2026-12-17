"""Check the studio keys (GitHub secrets) without spending the picture quota and without printing any key."""
import json, os, re, subprocess, urllib.request, urllib.error, sys


def call(url, headers=None, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json", **(headers or {})})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except Exception as e:
        return 0, {"error": type(e).__name__}


def kaggle_check(user, token):
    """True/False/None (None: the Kaggle CLI is not installed). Lists one of the account's own notebooks (free);
    with the CLI's debug lines, also checks that the token belongs to this username. Prints nothing of either."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("KAGGLE_")}
    env.update(KAGGLE_USERNAME=user, KAGGLE_API_TOKEN=token)
    try:
        r = subprocess.run(["kaggle", "kernels", "list", "--mine", "--page-size", "1"], capture_output=True, text=True,
                           timeout=120, env=env)
    except FileNotFoundError:
        return None, ""
    except subprocess.TimeoutExpired:
        return False, "Kaggle ने जवाब नहीं दिया"
    owner = re.search(r'"username"\s*:\s*"([^"]+)"', r.stdout + r.stderr)
    if r.returncode != 0:
        return False, "गलत/बंद टोकन"
    if owner and owner.group(1).lower() != user.lower():
        return False, "टोकन किसी और username का है — username और token एक ही अकाउंट के रखें"
    return True, "सही, GPU clip बन सकते हैं"


def gpu_rows():
    """The free GPU accounts: the channel's own (KAGGLE_*_CHANNEL, HF_TOKEN_CHANNEL, set by channel_keys.sh), else the common one."""
    rows = []
    own_user, own_token = os.environ.get("KAGGLE_USERNAME_CHANNEL", "").strip(), os.environ.get("KAGGLE_API_TOKEN_CHANNEL", "").strip()
    user = own_user or os.environ.get("KAGGLE_USERNAME", "").strip()
    token = own_token or os.environ.get("KAGGLE_API_TOKEN", "").strip()
    whose = "अपना" if own_user or own_token else "साझा"
    if not (user and token):
        missing = "username" if not user else "token"
        rows.append((f"Kaggle ({whose})", "❌" if whose == "अपना" else "⚪", f"{missing} GitHub mein नहीं रखा"))
    else:
        good, msg = kaggle_check(user, token)
        if good is not None:
            rows.append((f"Kaggle ({whose})", "✅" if good else "❌", msg))
    own_hf = os.environ.get("HF_TOKEN_CHANNEL", "").strip()
    hf = own_hf or os.environ.get("HF_TOKEN", "").strip()
    whose = "अपना" if own_hf else "साझा"
    if not hf:
        rows.append((f"Hugging Face ({whose})", "⚪", "GitHub mein नहीं रखा"))
    else:
        c, _ = call("https://huggingface.co/api/whoami-v2", {"Authorization": "Bearer " + hf})
        rows.append((f"Hugging Face ({whose})", "✅" if c == 200 else "❌", "सही टोकन" if c == 200 else ("गलत टोकन" if c in (401, 403) else f"HTTP {c}")))
    return rows


def main():
    acc, cf, sv, gm = (os.environ.get(k, "").strip() for k in ("CF_ACCOUNT_ID", "CF_API_TOKEN", "SARVAM_API_KEY", "GEMINI_API_KEY"))
    rows = []
    # Cloudflare: token valid? and allowed to use Workers AI on this account? (model list costs nothing)
    if not cf:
        rows.append(("Cloudflare token", "❌", "GitHub mein नहीं रखा"))
    else:
        c, j = call("https://api.cloudflare.com/client/v4/user/tokens/verify", {"Authorization": "Bearer " + cf})
        st = (j.get("result") or {}).get("status")
        rows.append(("Cloudflare token", "✅" if c == 200 and st == "active" else "❌", "सही और चालू" if st == "active" else f"गलत/बंद टोकन (HTTP {c})"))
        if not acc:
            rows.append(("Cloudflare Account ID", "❌", "GitHub mein नहीं रखा"))
        else:
            c, j = call(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/models/search?per_page=1", {"Authorization": "Bearer " + cf})
            rows.append(("Cloudflare Workers AI (तस्वीरें)", "✅" if c == 200 else "❌",
                         "इस अकाउंट पर तस्वीरें बन सकती हैं" if c == 200 else f"टोकन को इस Account ID पर Workers AI की इजाज़त नहीं (HTTP {c}) — 'Workers AI' template से नया टोकन बनाओ, Account ID मिलाओ"))
    # Sarvam: a one-word voice (tiny cost)
    if not sv:
        # Sarvam is a fallback lyrics writer, not the singer. ACE-Step makes the song vocals.
        # Gemini or Cloudflare can write lyrics without Sarvam, so do not block the GPU run for this optional key.
        writer_available = bool(gm or (acc and cf))
        rows.append(("Sarvam key (वैकल्पिक बोल-backup)", "⚪" if writer_available else "❌",
                     "नहीं रखा; Gemini/Cloudflare से बोल लिखे जा सकते हैं" if writer_available
                     else "नहीं रखा और कोई दूसरा बोल-लेखक उपलब्ध नहीं"))
    elif "--no-speech-test" in sys.argv:
        rows.append(("Sarvam key (वैकल्पिक बोल-backup)", "⚪", "key मौजूद; बिना API खर्च किए वैलिडिटी अपुष्ट"))
    else:
        c, j = call("https://api.sarvam.ai/text-to-speech", {"api-subscription-key": sv},
                    {"text": "नमस्ते", "target_language_code": "hi-IN", "speaker": "shubh", "model": "bulbul:v3", "speech_sample_rate": 8000})
        msg = "सही, आवाज़ बन रही है" if c == 200 else ("गलत key" if c in (401, 403) else ("credit/limit ख़त्म" if c in (402, 429) else f"HTTP {c}"))
        rows.append(("Sarvam key (आवाज़)", "✅" if c == 200 else "❌", msg))
    # Gemini: list models (free)
    if not gm:
        rows.append(("Gemini key (स्क्रिप्ट)", "⚪", "नहीं रखा — स्क्रिप्ट Sarvam लिखेगा"))
    else:
        c, j = call(f"https://generativelanguage.googleapis.com/v1beta/models?pageSize=50&key={gm}")
        flash = [m["name"].split("/")[-1] for m in j.get("models", []) if "flash" in m.get("name", "")]
        rows.append(("Gemini key (स्क्रिप्ट)", "✅" if c == 200 else "❌", f"सही ({len(flash)} flash मॉडल)" if c == 200 else ("गलत key" if c in (400, 401, 403) else f"HTTP {c}")))
    rows += gpu_rows()
    ok = all(r[1] != "❌" for r in rows)
    names = {"COMMON": "साझा (common)", "SANATAN": "सनातन रहस्य", "MAKEOVER": "नया रूप", "KHOJ": "सच समझो"}
    channel = os.environ.get("CHANNEL_KEYS", "COMMON")
    md = f"## 🔑 चाबी जाँच — {names.get(channel, channel)}\n\nजिस चैनल की अपनी चाबी नहीं है, वहाँ साझा चाबी जाँची गई।\n\n| चाबी | हाल | बात |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in rows)
    md += "\n" + ("✅ सब चाबियाँ ठीक हैं।" if ok else "❌ जो चाबी ग़लत है उसे Sahayak → Khoj Studio → 🔑 Chaabiyan में दोबारा रखें।") + "\n"
    print(md)
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        open(f, "a", encoding="utf-8").write(md)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
