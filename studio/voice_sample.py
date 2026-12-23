"""Samples of the Simran voice in a few settings, for the owner to hear before anything changes (23 Dec: the side-by-
side comparison keeps saying our voice is flat). Writes OUT/<name>.wav and prints which settings Sarvam accepted.

    python studio/voice_sample.py OUT
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

TEXT = ("गणित के टॉप सवाल! हर सवाल पर तीन सेकंड, स्कोर गिनिए! ... जवाब है C, सैंतालीस। "
        "कितने सही हुए? कमेंट में लिखिए, और दोस्तों को भेजिए!")
SETTINGS = {
    "1-abhi-jaisi": {"pace": 1.0},
    "2-thodi-tez": {"pace": 1.1},
    "3-zyada-josh": {"pace": 1.1, "temperature": 0.9},
}


def main(out):
    os.makedirs(out, exist_ok=True)
    key = (os.environ.get("SARVAM_API_KEY_2") or os.environ.get("SARVAM_API_KEY") or "").strip()
    for name, extra in SETTINGS.items():
        body = {"text": TEXT, "target_language_code": "hi-IN", "speaker": "simran", "model": "bulbul:v3",
                "speech_sample_rate": 24000, **extra}
        req = urllib.request.Request("https://api.sarvam.ai/text-to-speech", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "api-subscription-key": key})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                audio = json.loads(r.read())["audios"][0]
            with open(os.path.join(out, name + ".wav"), "wb") as f:
                f.write(base64.b64decode(audio))
            print(f"{name}: ok {extra}")
        except urllib.error.HTTPError as e:
            print(f"{name}: HTTP {e.code} {e.read()[:200].decode('utf-8', 'replace')}")


if __name__ == "__main__":
    main(sys.argv[1])
