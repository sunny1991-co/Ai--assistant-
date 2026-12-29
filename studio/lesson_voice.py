"""Owner (28 Dec): the Exam Adda website's chapters in Sarvam's Simran voice, said as a teacher sitting in front of the child.
Reads studio/lesson-voice/*.txt ("@chapter", then one line per part; " / " marks where the next line on the screen starts),
one call per part so the voice flows. Writes voice-samples/lessons/<chapter>-<part>.mp3 and times.json (start second of every
screen line). A part already made from the same words is not made again. Stops when the credit is over; never another voice."""
import base64, glob, hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.request

OUT = "voice-samples/lessons"


def parts():
    for path in sorted(glob.glob("studio/lesson-voice/*.txt")):
        name, n = "", 0
        for line in open(path, encoding="utf-8").read().strip().split("\n"):
            if line.startswith("@"):
                name, n = line[1:].strip(), 0
            elif line.strip():
                n += 1
                yield f"{name}-{n}", [s.strip() for s in line.split(" / ")]


def say(text, key):
    body = {"text": text, "target_language_code": "hi-IN", "speaker": "simran", "model": "bulbul:v3", "pace": 0.95,
            "speech_sample_rate": 24000, "temperature": 0.8}
    req = urllib.request.Request("https://api.sarvam.ai/text-to-speech", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "api-subscription-key": key})
    with urllib.request.urlopen(req, timeout=180) as r:
        return base64.b64decode(json.load(r)["audios"][0])


def starts(mp3, segs):
    """Where each screen line starts: its share of the letters, moved to the nearest pause in the voice."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp3, "-af", "silencedetect=n=-35dB:d=0.18", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log).groups()
    total = int(h) * 3600 + int(m) * 60 + float(s)
    pauses = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    letters, at, done = sum(map(len, segs)), [0.0], 0
    for seg in segs[:-1]:
        done += len(seg)
        guess = total * done / letters
        near = [p for p in pauses if abs(p - guess) < 2.5 and at[-1] + 1 < p < total - 1]
        at.append(round(min(near, key=lambda p: abs(p - guess)) if near else guess, 2))
    return at, round(total, 2)


def main():
    os.makedirs(OUT, exist_ok=True)
    book = f"{OUT}/times.json"
    times = json.load(open(book)) if os.path.exists(book) else {}
    keys = list(dict.fromkeys(k for k in (os.environ.get("KEY_1"), os.environ.get("KEY_2"), os.environ.get("KEY_3")) if k))   # Exam Adda's own
    used = made = 0
    try:
        for name, segs in parts():
            text, mp3 = " ".join(segs), f"{OUT}/{name}.mp3"
            mark = hashlib.sha256(text.encode()).hexdigest()[:12]
            if os.path.exists(mp3) and times.get(name, {}).get("text") == mark:
                continue
            audio, tries = None, 0
            while audio is None:
                if not keys:
                    print("CREDIT OVER at", name)
                    return 1
                try:
                    audio = say(text, keys[0])
                except urllib.error.HTTPError as e:
                    if e.code in (401, 402, 403):
                        print(f"{name}: HTTP {e.code}, this key is finished, {len(keys) - 1} left")
                        keys.pop(0)
                        continue
                    print(f"{name}: HTTP {e.code} {e.read()[:200]!r}")
                    tries += 1
                except (OSError, KeyError, ValueError) as e:
                    print(f"{name}: {type(e).__name__}")
                    tries += 1
                if tries >= 5:
                    print("NOT MADE", name)
                    return 1
                if audio is None:
                    time.sleep(6 * tries)
            with open("/tmp/a.wav", "wb") as f:
                f.write(audio)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/a.wav", "-af", "loudnorm=I=-17:TP=-1.5,apad=pad_dur=0.4",
                            "-ar", "24000", "-ac", "1", "-b:a", "48k", mp3], check=True)
            at, total = starts(mp3, segs)
            times[name] = {"text": mark, "at": at, "seconds": total}
            used, made = used + len(text), made + 1
            print(f"{name}: {total} s, {len(text)} letters, {at}", flush=True)
    finally:
        with open(book, "w") as f:
            json.dump(times, f, indent=0, sort_keys=True)
        print(f"made {made} parts, {used} letters, about Rs {used * 30 / 10000:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
