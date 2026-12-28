"""Owner (28 Dec): Exam Adda website, the chapter "अनुपात" in Sarvam's Simran voice, said as a teacher sitting in front
of the child would say it. One call per part, so the voice flows. Writes voice-samples/lesson-ratio/part-N.mp3 and full.mp3.
A part already made is not made again."""
import base64, json, os, subprocess, sys, urllib.error, urllib.request

OUT = "voice-samples/lesson-ratio"
PARTS = (
    "अच्छा सुनो... आज हम अनुपात सीखेंगे। नाम से डरना मत, बहुत आसान है! मान लो, राम के पास दो सेब हैं... और श्याम के "
    "पास तीन। अब कोई पूछे, दोनों का अनुपात क्या है? तो बस बोल दो, दो अनुपात तीन। हो गया! अनुपात का मतलब इतना ही है, कि "
    "एक चीज़ दूसरी के मुकाबले कितनी है।",
    "अब एक छोटी सी बात। अनुपात को हमेशा सबसे छोटा करके लिखते हैं। जैसे... दस अनुपात पंद्रह। सोचो, दस और पंद्रह, दोनों "
    "किससे कट जाएँगे? हाँ, पाँच से! पाँच दूनी दस, पाँच तिया पंद्रह। तो बचा क्या? दो अनुपात तीन।",
    "चलो, अब पैसे बाँटते हैं। पाँच सौ रुपये हैं, और दो दोस्तों में, दो अनुपात तीन में बाँटने हैं। कैसे करोगे? पहले हिस्से "
    "जोड़ो। दो और तीन, पाँच हिस्से। अब पाँच सौ के पाँच हिस्से करो... एक हिस्सा हुआ सौ रुपये का। तो पहले को मिले दो सौ, "
    "और दूसरे को तीन सौ। देखा, कितना आसान था!",
    "अब आखिरी बात, समानुपात। जब दो अनुपात बराबर हों, तो उसे समानुपात कहते हैं। जैसे, दो अनुपात तीन, बराबर, चार अनुपात "
    "कितना? यहाँ एक मज़ेदार तरकीब है। बीच वाले दोनों को गुणा करो, तीन चौके बारह। अब उसे पहले वाले से भाग दो। बारह भागे "
    "दो... छह! बस, यही जवाब है। समझ आया ना? चलो, अब नीचे के सवाल तुम खुद करके देखो।",
)


def say(text, key, extra):
    body = {"text": text, "target_language_code": "hi-IN", "speaker": "simran", "model": "bulbul:v3", "pace": 0.95,
            "speech_sample_rate": 24000, **extra}
    req = urllib.request.Request("https://api.sarvam.ai/text-to-speech", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "api-subscription-key": key})
    with urllib.request.urlopen(req, timeout=180) as r:
        return base64.b64decode(json.load(r)["audios"][0])


def main():
    os.makedirs(OUT, exist_ok=True)
    keys = list(dict.fromkeys(k for k in (os.environ.get("KEY_1"), os.environ.get("KEY_2")) if k))   # Exam Adda's own
    print("letters:", sum(map(len, PARTS)))
    for n, text in enumerate(PARTS, 1):
        wav, mp3 = f"/tmp/part-{n}.wav", f"{OUT}/part-{n}.mp3"
        if os.path.exists(mp3):
            continue
        for key, extra in [(k, e) for k in keys for e in ({"temperature": 0.8}, {})]:
            try:
                audio = say(text, key, extra)
                break
            except urllib.error.HTTPError as e:
                print(f"part {n}: HTTP {e.code} {e.read()[:200]!r}")
        else:
            print("not made")
            return 1
        with open(wav, "wb") as f:
            f.write(audio)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "apad=pad_dur=0.7", "-ac", "1", "-b:a", "64k", mp3], check=True)
        print(f"part {n}: made", extra)
    with open("/tmp/list.txt", "w") as f:
        f.writelines(f"file '{os.path.abspath(OUT)}/part-{n}.mp3'\n" for n in range(1, len(PARTS) + 1))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "/tmp/list.txt", "-c", "copy", f"{OUT}/full.mp3"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
