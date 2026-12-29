"""Which of the quiz's keys work right now (one tiny call each); prints only names and HTTP codes, never a key."""
import json
import os
import urllib.error
import urllib.request


def call(url, body=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, ""
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:160].decode("utf-8", "replace").replace("\n", " ")
    except Exception as e:  # noqa: BLE001
        return 0, type(e).__name__


def main():
    rows = []
    for name in ("SARVAM_1", "SARVAM_2", "SARVAM_3"):
        k = os.environ.get(name, "").strip()
        if not k:
            rows.append((name, "नहीं लगी", ""))
            continue
        code, why = call("https://api.sarvam.ai/text-to-speech",
                         {"text": "नमस्ते", "target_language_code": "hi-IN", "speaker": "simran", "model": "bulbul:v3"},
                         {"api-subscription-key": k})
        rows.append((name, code, why))
    for name in ("GEMINI_1", "GEMINI_2", "GEMINI_3"):
        k = os.environ.get(name, "").strip()
        if not k:
            rows.append((name, "नहीं लगी", ""))
            continue
        code, why = call(f"https://generativelanguage.googleapis.com/v1beta/models?key={k}")
        rows.append((name, code, why))
    acc, tok = os.environ.get("CF_ACCOUNT_ID", "").strip(), os.environ.get("CF_API_TOKEN", "").strip()
    if acc and tok:
        code, why = call("https://api.cloudflare.com/client/v4/user/tokens/verify",
                         headers={"Authorization": f"Bearer {tok}"})
        rows.append(("CLOUDFLARE", code, why))
    else:
        rows.append(("CLOUDFLARE", "नहीं लगी", ""))
    print("| key | result | note |\n|---|---|---|")
    for name, code, why in rows:
        mark = "✅ चल रही" if code == 200 else ("⚠️ क्रेडिट ख़त्म" if code == 402 else "❌")
        print(f"| {name} | {mark} ({code}) | {why[:100]} |")


if __name__ == "__main__":
    main()
