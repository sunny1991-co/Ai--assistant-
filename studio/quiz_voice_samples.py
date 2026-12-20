"""Owner (20 Dec): "sabhi ai jaise voice hai, sarvam chunno" — one quiz line in each Sarvam lady's voice, so the
owner can pick the channel's voice (set it as the QUIZ_VOICE variable). A name Sarvam does not know is skipped."""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(__file__))
import media

LINE = ("क्या आप जानते हैं, सिर्फ़ दस सेकंड में किसी भी संख्या का पाँच प्रतिशत निकल सकता है? ट्रिक बहुत आसान है। "
        "पहले दस प्रतिशत निकालिए, फिर उसका आधा कर दीजिए। जैसे, सोलह सौ चालीस का दस प्रतिशत, एक सौ चौंसठ। "
        "उसका आधा, बयासी! तो सही जवाब है, विकल्प बी, बयासी।")
SPEAKERS = ("ritu", "priya", "neha", "pooja", "simran", "kavya", "ishita", "shreya", "roopa")


def main(out="voice-samples/sarvam"):
    os.makedirs(out, exist_ok=True)
    made = []
    keys = [os.environ[k] for k in ("SARVAM_API_KEY", "SARVAM_KEY_2", "SARVAM_KEY_3", "SARVAM_KEY_4", "SARVAM_KEY_5",
                                    "SARVAM_KEY_6") if os.environ.get(k)]
    for i, key in enumerate(keys, 1):           # the first key that still has credit (a few hundred letters)
        os.environ["SARVAM_API_KEY"] = key
        try:
            media.make_voices(os.path.join(out, ".cache"), [{"text": "नमस्ते", "mood": "normal"}], speaker="ritu")
            print(f"key {i} has credit")
            break
        except Exception as e:                  # noqa: BLE001
            print(f"key {i}: {e}")
    else:
        print("no Sarvam key has credit")
        return 1
    for n, sp in enumerate(SPEAKERS, 1):
        try:
            (wav, sec), = media.make_voices(os.path.join(out, ".cache"), [{"text": LINE, "mood": "normal"}], speaker=sp)
        except Exception as e:                                # noqa: BLE001 — an unknown name: next one
            print(f"{sp}: skipped ({e})")
            continue
        mp3 = os.path.join(out, f"{n}-{sp}.mp3")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "128k", mp3], check=True)
        made.append(f"{sp} ({sec:.1f} s)")
    print("made:", ", ".join(made) or "none")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
