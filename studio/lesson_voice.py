"""Owner (28 Dec): the Exam Adda website's chapters in Sarvam's Simran voice, said as a teacher sitting in front of the child.
Reads studio/lesson-voice/*.txt ("@chapter", then one line per part; " / " marks where the next line on the screen starts),
one call per screen line. Writes voice-samples/lessons/<chapter>-<part>.mp3 and times.json (start second of every
screen line). A part already made from the same words is not made again. Stops when the credit is over; never another voice."""
import base64, concurrent.futures, glob, hashlib, json, os, subprocess, sys, threading, time, urllib.error, urllib.request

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


class Keys:
    """Exam Adda's own keys; one that is out of credit is put away."""

    def __init__(self):
        self.lock, self.left = threading.Lock(), list(dict.fromkeys(k for k in (os.environ.get(f"KEY_{i}") for i in range(1, 8)) if k))
        print(len(self.left), "keys")

    def first(self):
        with self.lock:
            return self.left[0] if self.left else None

    def finished(self, key, code):
        with self.lock:
            if key in self.left:
                self.left.remove(key)
                print(f"HTTP {code}, this key is finished, {len(self.left)} left", flush=True)


def line(text, keys):
    """One screen line as raw sound, or None when the credit is over."""
    tries = 0
    while tries < 12:
        key = keys.first()
        if not key:
            return None
        try:
            return say(text, key)
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403):
                keys.finished(key, e.code)
                continue
            if e.code != 429:
                print(f"HTTP {e.code} {e.read()[:200]!r}", flush=True)
        except (OSError, KeyError, ValueError) as e:
            print(type(e).__name__, flush=True)
        tries += 1
        time.sleep(min(30, 4 * tries))
    return None


def sound(wav):
    """Plain samples without the silence around them."""
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-af",
                           "silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse",
                           "-f", "s16le", "-ac", "1", "-ar", "24000", "-"], input=wav, capture_output=True, check=True).stdout


def part(job, keys):
    """Every line is made by itself, so where it starts is known, and no word can be cut."""
    name, segs, mp3 = job
    pcm, at, sec = b"", [], 48000
    for seg in segs:
        wav = line(seg, keys)
        if wav is None:
            return name, None
        at.append(round(len(pcm) / sec, 3))
        pcm += sound(wav) + bytes(int(0.5 * sec) // 2 * 2)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "-", "-af",
                    "loudnorm=I=-17:TP=-1.5", "-ar", "24000", "-ac", "1", "-b:a", "48k", mp3], input=pcm, check=True)
    return name, {"at": at, "seconds": round(len(pcm) / sec, 2)}


def main():
    os.makedirs(OUT, exist_ok=True)
    book = f"{OUT}/times.json"
    times = json.load(open(book)) if os.path.exists(book) else {}
    keys, jobs, marks, used, made = Keys(), [], {}, 0, 0
    for name, segs in parts():
        text, mp3 = " ".join(segs), f"{OUT}/{name}.mp3"
        mark = hashlib.sha256(text.encode()).hexdigest()[:12]
        if not (os.path.exists(mp3) and times.get(name, {}).get("text") == mark):
            jobs.append((name, segs, mp3))
            marks[name] = (mark, len(text))
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for name, got in pool.map(lambda j: part(j, keys), jobs):
                if got is None:
                    continue
                times[name] = {"text": marks[name][0], **got}
                used, made = used + marks[name][1], made + 1
                print(f"{name}: {got['seconds']} s, {marks[name][1]} letters", flush=True)
    finally:
        with open(book, "w") as f:
            json.dump(times, f, indent=0, sort_keys=True)
        print(f"made {made} of {len(jobs)} parts, {used} letters, about Rs {used * 30 / 10000:.0f}")
    return 0 if made == len(jobs) else 1


if __name__ == "__main__":
    sys.exit(main())
