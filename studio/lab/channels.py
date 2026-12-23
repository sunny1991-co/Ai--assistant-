"""The three channels' moving shots once with the real keys (a test: only files, nothing is uploaded to YouTube).

    python studio/lab/channels.py sanatan|quiz|khoj|pictures DAY OUT"""
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))


def main(channel, day, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if channel == "pictures":                          # two days' pictures only, to look at before any clip is made
        import bal_hanuman
        from PIL import Image
        for d in day.split(","):
            work = out / "work" / d
            work.mkdir(parents=True)
            got = bal_hanuman.same_face_pictures(work, d)
            sheet = Image.new("RGB", (280 * max(1, len(got)), 490))
            for n, f in enumerate(got):
                sheet.paste(Image.open(f).resize((280, 490)), (280 * n, 0))
            sheet.save(out / f"pictures-{d}.jpg", quality=88)
    elif channel == "sanatan":
        import bal_hanuman
        shutil.copy(bal_hanuman.make(day, out / "han", work=out / "work"), out / "hanuman.mp4")
    elif channel == "quiz":
        import quiz
        q = quiz.load(day)
        found = quiz.pictures(q)
        for qs in q["sets"].values():
            for x in qs:
                if found.get(x.get("image")):
                    x["picture"] = found[x["image"]]
        jobs = [j for j in quiz.video_jobs(q) if j[1] == "short"][:1]
        quiz.moving_openings(jobs)
        for name, _, _, qs in jobs:
            if qs[0].get("clip"):
                shutil.copy(qs[0]["clip"], out / f"quiz-{name}")
    else:
        import khoj, media, scriptmd
        slug = os.environ["SLUG"]
        d = HERE / "topics" / slug
        lines = scriptmd.parse((d / "script.md").read_text(encoding="utf-8"))["short"]
        imgs = [media.image_file(str(d), line["image"]) for line in lines]
        clips = khoj.start_clips(str(out / "work"), lines, imgs, minutes=12, pictures=1)()
        for n, c in enumerate(clips.values()):
            shutil.copy(c, out / f"khoj-{n}.mp4")
    shutil.rmtree(out / "work", ignore_errors=True)
    shutil.rmtree(out / "han", ignore_errors=True)
    print(sorted(p.name for p in out.iterdir()), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
# 23 Dec, pictures again: poses and camera angles
