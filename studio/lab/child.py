"""Test only: a child's voice for Bal Hanuman. Sarvam has no child, so women's voices are raised in pitch and size (shorter
vocal tract), and Gemini listens to all of them once and picks the most natural child. Never uploads to YouTube.
    python studio/lab/child.py OUT"""
import base64, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import video_watch, writer  # noqa: E402
import media  # noqa: E402

LINES = ("राम जी, ये दीया आपके लिए है!", "इतनी बारिश! मैं इसे बुझने नहीं दूँगा।", "अरे! ये तो बुझ गया।", "राम... राम... राम...",
         "इतनी सारी रोशनी?", "प्रभु! आप आ गए!", "जय श्री राम!")
SPEAKERS = ("simran", "priya", "shreya", "ishita")
SHIFT = {"a": (1.14, 1.14), "b": (1.22, 1.08)}      # (size of the voice, extra pitch)


def child(src, dst, size, pitch):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af",
                    f"aresample=48000,asetrate={int(48000 * size)},aresample=48000,rubberband=pitch={pitch}:tempo={1 / size:.4f}:formant=preserved:pitchq=quality,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,highpass=f=140", dst], check=True)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    parts, names = [], []
    for sp in SPEAKERS:
        try:
            wavs = [f for f, _ in media.make_voices(str(out / "raw" / sp), [{"text": t, "mood": "wow"} for t in LINES], speaker=sp)]
        except Exception as exc:  # noqa: BLE001
            print(sp, str(exc)[:160]); continue
        for v, (size, pitch) in SHIFT.items():
            made = []
            for i, w in enumerate(wavs):
                f = out / f"child-{sp}-{v}-{i}.wav"
                child(w, str(f), size, pitch); made.append(f)
            lst = out / "l.txt"; lst.write_text("".join(f"file '{f.resolve()}'\n" for f in made))
            mp3 = out / f"{sp}-{v}.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-b:a", "64k", mp3], check=True)
            names.append(f"{sp}-{v}")
            parts += [{"text": f"Voice {sp}-{v}:"}, {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(mp3.read_bytes()).decode()}}]
    ask = ("These are test voices for a small boy of about 5-6 years (little Hanuman) in a tender devotional Short. Listen to each one "
           "fully. Answer JSON only: {\"voices\": {\"<name>\": {\"sounds_like\": \"real child / woman / cartoon / robot\", \"natural\": 0-10, "
           "\"emotion\": 0-10, \"bad_words\": \"mispronounced or cut words, by line\"}}, \"best\": \"<name>\", \"why\": \"one line\"}. Names: " + ", ".join(names))
    body = {"contents": [{"role": "user", "parts": parts + [{"text": ask}]}], "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    for key in video_watch.keys("sanatan")[:2]:
        for model in ("gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest"):
            try:
                d = writer._post(f"{writer.GEM}/{model}:generateContent?key={key}", body, {}, timeout=200)
                got = video_watch.parse("".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]))
                print("HEARD", model, json.dumps(got, ensure_ascii=False)); return
            except Exception as exc:  # noqa: BLE001
                print(model, type(exc).__name__, getattr(exc, "code", ""))


main(Path(sys.argv[1]))
