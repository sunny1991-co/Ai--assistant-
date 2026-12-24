"""Test only: an original Ganesh aarti (our own words, kept exactly), six takes by ACE-Step in one free Kaggle session, each
heard by Gemini and compared with the words line by line.  python studio/lab/aarti/sing.py STUDIO_OF_MAIN OUT"""
import base64, difflib, json, os, re, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import gpu_clip, music_studio as ms, video_watch
here, out = Path(__file__).parent, Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
lyrics = (here / "bol.txt").read_text(encoding="utf-8").strip()
print("HEARD problems", ms.check_lyrics(lyrics), flush=True)
BASE = "Indian temple aarti, clear Hindi pronunciation, every word distinct, medium tempo, harmonium, dholak, manjira, temple bells, catchy joyful refrain, traditional and reverent"
VOICES = ["deep warm mature male lead singer, " + BASE] * 2 + ["sweet soulful female devotional lead singer, " + BASE] * 2 + ["warm male lead singer answered by a joyful congregation in the refrain, " + BASE] * 2
def swap(text, a, b):
    assert text.count(a) == 1, a
    return text.replace(a, b)
line = '        result.update(ok=True, path=a["path"], key=a.get("key"), seed=(a.get("params") or {}).get("seed"))\n'
ms.SING = swap(ms.SING, line, line + f'''        result["more"] = []
        for n, voice in enumerate({VOICES[1:]!r}, 2):
            try:
                params = GenerationParams(caption=voice, lyrics=job["lyrics"], duration=job["duration"], vocal_language=result["vocal_language"], inference_steps=8, shift=3.0)
                r = generate_music(dit, llm, params, config, save_dir=str(pathlib.Path.cwd() / "songs" / str(n)))
                result["more"].append([n, r.audios[0]["path"] if r.success and r.audios else None])
            except Exception as exc:
                result["more"].append([n, None]); result.setdefault("more_errors", []).append(repr(exc)[:200])
''')
line = '        report["clips"]["song"] = '
ms.KERNEL = swap(ms.KERNEL, line, '''        for n, p in sung.get("more", []):
            if p: shutil.copy(p, out / f"take-{n}.mp3")
''' + line)
rep = gpu_clip.run([("song", b"", VOICES[0])], f"sanatan-aarti-{os.environ['GITHUB_RUN_ID']}", out / "kaggle", time.monotonic() + ms.WAIT_MINUTES * 60,
                   source=ms.kernel_source(VOICES[0], lyrics, 155), what="songs")
print("HEARD kaggle", rep.get("state"), str(rep.get("error", ""))[:300], rep.get("more_errors"), flush=True)
raws = sorted((out / "kaggle").glob("song.*")) + sorted((out / "kaggle").glob("take-*.mp3"))
if not raws:
    sys.exit(1)
want = [l for l in lyrics.splitlines() if not l.startswith("[")]
plain = lambda s: re.sub(r"[^ऀ-ॿ]", "", s.replace("ँ", "ं"))
ask = ("Listen to this whole sung Hindi aarti. Do not guess from what an aarti usually says; write only what is really sung. Answer JSON only: {\"sung\": [\"each line in Devanagari as really heard\"], \"singer\": \"man/woman/choir, quality\", "
       "\"unclear_or_wrong_words\": [\"\"], \"noise_or_glitches\": \"\", \"ending\": \"natural or cut\"}")
for n, raw in enumerate(raws, 1):
    try:
        f = out / f"aarti-{n}.mp3"
        print("HEARD take", n, raw.name, ms.finish(raw, f), flush=True)
        part = {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(f.read_bytes()).decode()}}
        for t in range(3):
            try:
                h = video_watch.ask(part, video_watch.keys("sanatan")[:1], models=("gemini-flash-lite-latest",), prompt=ask); break
            except Exception as exc:  # noqa: BLE001
                h = {}; print("HEARD gemini", type(exc).__name__, flush=True); time.sleep(15)
        sung = plain("".join(map(str, h.get("sung", [])))); at, hits = 0, []
        for l in want:                                  # each written line looked for, in order, in what was heard
            w = plain(l); best = max(((difflib.SequenceMatcher(None, w, sung[i:i + len(w)]).ratio(), i) for i in range(at, max(at + 1, min(len(sung), at + 130)))), default=(0, at))
            hits.append(round(best[0], 2)); at = best[1] + len(w) if best[0] > 0.7 else at
        print("HEARD score", n, round(sum(hits) / len(hits), 3), "weak:", [(l, x) for l, x in zip(want, hits) if x < 0.85], json.dumps(h, ensure_ascii=False), flush=True)
    except Exception as exc:  # noqa: BLE001
        print("HEARD take failed", n, type(exc).__name__, str(exc)[:150], flush=True)
