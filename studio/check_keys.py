"""Check the studio keys (GitHub secrets) without spending the picture quota and without printing any key."""
import json, os, urllib.request, urllib.error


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
        rows.append(("Sarvam key (आवाज़)", "❌", "GitHub mein नहीं रखा"))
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
    ok = all(r[1] != "❌" for r in rows)
    names = {"COMMON": "साझा (common)", "SANATAN": "सनातन रहस्य", "MAKEOVER": "नया रूप", "KHOJ": "खोज की दुनिया"}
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
