"""A few takes of one short devotional song (ACE-Step on Kaggle's free GPU) and what Gemini hears in each.

    python studio/lab/song.py song.json OUT"""
import base64
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gpu_clip
import music_studio as ms

LISTEN = """Listen to this short Hindi devotional song. Be strict. JSON only:
{"heard": [{"start": seconds, "end": seconds, "words": "exactly what is sung, in Devanagari"}],
 "words_clear": 1-10, "voice_quality": 1-10, "music_quality": 1-10, "emotion": 1-10,
 "problems": ["noise, robotic voice, wrong words, abrupt cut ... with the second"],
 "calm_part": [start, end], "strongest_part": [start, end]}
The lyrics should be:
"""


def swap(text, old, new):
    assert old in text, old
    return text.replace(old, new)


def source(job):
    """The music studio's own program, asked for several takes instead of one."""
    src = ms.kernel_source(job["caption"], job["lyrics"], job["seconds"])
    more = (f"\\n        for _ in range({job['takes'] - 1}):"
            "\\n            try:"
            "\\n                generate_music(dit, llm, params, config, save_dir=str(pathlib.Path.cwd() / \\\"songs\\\"))"
            "\\n            except Exception as exc:"
            "\\n                result.setdefault(\\\"tries\\\", []).append([\\\"more\\\", repr(exc)[:200]])")
    line = 'result.update(ok=True, path=a["path"], key=a.get("key"), seed=(a.get("params") or {}).get("seed"))'
    sing = swap(ms.SING.replace("DIT_NAME", ms.DIT).replace("LM_NAME", ms.LM), line,
                line + more.replace("\\n", "\n").replace('\\"', '"'))
    compile(sing, "sing.py", "exec")
    old = ms.SING.replace("DIT_NAME", ms.DIT).replace("LM_NAME", ms.LM)
    src = swap(src, repr(old), repr(sing))
    src = swap(src, '        report["clips"]["song"] =',
               '        for i, f in enumerate(sorted((root / "songs").rglob("*.mp3"))):\n'
               '            shutil.copy(f, out / f"take{i}.mp3")\n        report["clips"]["song"] =')
    compile(src, "kernel.py", "exec")
    return src


def main(job, out):
    job, out = json.loads(Path(job).read_text(encoding="utf-8")), Path(out)
    rep = gpu_clip.run([("song", b"", "")], f"sanatan-lab-{os.environ.get('GITHUB_RUN_ID', int(time.time()))}", out / "k",
                       time.monotonic() + 55 * 60, source=source(job), what="songs")
    print({k: rep.get(k) for k in ("state", "error", "tries", "dtype", "steps")}, flush=True)
    import video_watch as vw
    heard = {}
    for n, f in enumerate(sorted((out / "k").glob("take*.mp3")) or sorted((out / "k").glob("song.*"))):
        name = f"{job['name']}-{n}.mp3"
        (out / name).write_bytes(f.read_bytes())
        try:
            heard[name] = vw.ask({"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(f.read_bytes()).decode()}},
                                 vw.keys(), prompt=LISTEN + job["lyrics"])
        except Exception as exc:  # noqa: BLE001
            heard[name] = {"error": type(exc).__name__}
    (out / f"{job['name']}-heard.json").write_text(json.dumps(heard, ensure_ascii=False, indent=1), encoding="utf-8")
    if not heard:
        raise SystemExit("no song")


if __name__ == "__main__":
    main(*sys.argv[1:3])
