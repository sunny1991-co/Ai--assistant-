import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import episode
import kahani
import kahani_motion as motion
import paurani
from test_kahani import picture


def chapter(n, words=24, speaker=True, gpu=2):
    text = " ".join(["भक्त"] * words)
    scenes = [{"text": text, "image": f"poor devotee moment {n}-{k // 2}", "effect": "diya", "camera": "in",
               "bhav": "श्रद्धा", "speaker": "", "voice": "", "gpu": k == gpu} for k in range(episode.SCENES)]
    if speaker:
        scenes[1].update(text=" ".join(["मैं"] * 12), speaker="रोहन", voice="child")
    return {"hook": "उस रात मंदिर के द्वार पर कौन खड़ा था?", "scenes": scenes, "turn": "और तभी दरवाज़ा अपने आप खुल गया…"}


OUTLINE = {"title": "गरीब भक्त", "continuity": "A thin Indian boy devotee in a white kurta, small village temple on a hill, "
           "warm oil lamps.", "chapters": [{"title": f"मोड़ {n}", "summary": "s", "turn": "t"} for n in range(1, 6)]}


def ask(text):
    if "ढाँचा बनाइए" in text:
        return json.loads(json.dumps(OUTLINE))
    n = int(text.split("केवल **अध्याय ")[1][0])
    return chapter(n)


class EpisodeTests(unittest.TestCase):
    def test_chapter_checks(self):
        self.assertEqual(episode.check_outline(OUTLINE), [])
        self.assertEqual(episode.check_chapter(chapter(1), 1), [])
        short = episode.check_chapter(chapter(1, words=8), 1)
        self.assertTrue(any("शब्द" in x for x in short))
        bad = chapter(2)
        bad["hook"] = "कहानी शुरू"
        for k in (3, 5, 7):
            bad["scenes"][k].update(text=" ".join(["तुम"] * 12), speaker="माँ", voice="woman")
        bad["scenes"][1]["text"] = " ".join(["मैं"] * 40)                 # too long for a character
        problems = episode.check_chapter(bad, 2)
        self.assertTrue(any("hook" in x for x in problems))
        self.assertFalse(any("संवाद" in x for x in problems))             # dialogue is tidied, never a failure
        episode.tidy_dialogue(bad["scenes"])
        self.assertEqual([s["speaker"] for s in bad["scenes"] if s["speaker"]], ["माँ", "माँ", "माँ"])
        self.assertTrue(any("8 दृश्य" in x for x in episode.check_chapter({**chapter(1), "scenes": chapter(1)["scenes"][:6]}, 1)))

    def test_painting_style_and_varied_pictures(self):
        import samvad
        self.assertIs(samvad.PAINTING, kahani.PAINTING)
        self.assertIn("painting", kahani.PAINTING)
        c = chapter(1)
        for k in (0, 2, 4):
            c["scenes"][k]["image"] = "close-up portrait of the old devotee's face"
        self.assertIn("3 तस्वीरें", episode.variety_problem(c, 1))
        self.assertIsNone(episode.variety_problem(chapter(1), 1))
        asked = []

        def ask_close(text):
            asked.append(text)
            if "ढाँचा बनाइए" in text:
                return json.loads(json.dumps(OUTLINE))
            n = int(text.split("केवल **अध्याय ")[1][0])
            got = chapter(n)
            if "ध्यान दें" not in text:                     # first answer: all close-ups; the retry is varied
                for k in (0, 2, 4, 6):
                    got["scenes"][k]["image"] = f"close-up face {n}-{k}"
            return got
        p = episode.plan("गरीब भक्त", ask_close)
        self.assertTrue(all(episode.variety_problem(c, 1) is None for c in p["chapters"]))
        self.assertEqual(sum("ध्यान दें" in x for x in asked), 5)

    def test_katha_episode_needs_checked_chapter_events(self):
        key = next(k for k, v in paurani.CATALOG.items() if not v.get("episode_beats"))
        with self.assertRaises(ValueError):
            episode.plan("", ask, key)

    def test_plan_lines_pictures_and_gpu_moments(self):
        p = episode.plan("गरीब भक्त", ask)
        self.assertEqual(len(p["chapters"]), 5)
        lines = episode.lines_of(p)
        self.assertEqual(len(lines), 5 * (episode.SCENES + 2) + 1)
        self.assertEqual(len({x["image"] for x in lines}), 20)               # 20 pictures, each shown twice
        close = [x for x in lines if x["kind"] == "scene" and (x["scene"] % episode.SCENES) in episode.SHARED]
        self.assertTrue(all(x["camera"] == "close" for x in close))
        said = [x for x in lines if x.get("speaker")]
        self.assertEqual({x["who"] for x in said}, {"child"})                   # the character's own voice
        self.assertEqual(len(said), 5)
        gpu = [x for x in lines if x["gpu"]]
        self.assertEqual(len(gpu), episode.GPU_MAX)                          # five asked, three kept
        self.assertTrue(all(x["camera"] != "close" and x["moment"] for x in gpu))
        self.assertEqual([x["kind"] for x in lines[:2]], ["hook", "scene"])
        self.assertEqual(lines[-1]["kind"], "next")

    def test_produce_episode_shorts_and_gpu_bonus(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"

            def images(lines):
                import media
                for k, x in enumerate(lines):
                    f = Path(media.image_file(str(work), x["image"]))
                    f.parent.mkdir(parents=True, exist_ok=True)
                    if not f.exists():
                        picture(f, k % 5)

            def voice(lines):
                out = []
                for k, x in enumerate(lines):
                    f = work / f"v{k}.wav"
                    sec = .6 + .06 * len(x["text"].split())
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                    f"sine=f=220:d={sec}", "-ar", "48000", str(f)], check=True)
                    out.append((str(f), sec))
                return out
            submitted = []

            def gpu_run(jobs, slug, out, deadline, **size):
                submitted.extend(name for name, _, _ in jobs)
                Path(out).mkdir(parents=True, exist_ok=True)
                name = jobs[0][0]                                               # one clip came back, the rest did not
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=green:s=208x120:d=2",
                                "-r", "25", str(Path(out) / f"{name}.mp4")], check=True)
                return {"ok": True, "state": "done", "clips": {name: {"ok": True}}}
            frame = lambda self, i: Image.new("RGB", (self.w, self.h), (i % 255, 0, 0))   # noqa: E731
            with patch.object(motion, "MODEL", "/missing.onnx"), patch.object(motion, "W", 216), \
                    patch.object(motion, "H", 384), patch.object(episode, "WIDE", (384, 216)), \
                    patch.object(episode, "SECONDS", (30, 900)), patch.object(episode, "SHORT_SECONDS", (3, 20)), \
                    patch.object(kahani.Frames, "frame", frame):
                r = episode.produce("गरीब भक्त", Path(tmp) / "out", work, ask=ask, voice=voice, images=images,
                                    gpu_run=gpu_run)
            out = Path(tmp) / "out"
            for f in ("episode.mp4", "thumbnail.jpg", "short1.mp4", "short3.mp4", "thumbnail-short2.jpg", "youtube.txt"):
                self.assertTrue((out / f).exists(), f)
            self.assertEqual(len(submitted), episode.GPU_MAX)
            self.assertEqual(r["gpu"]["joined"], 1)
            self.assertEqual(r["pictures"], 20)
            self.assertEqual(len(r["shorts"]), 3)
            self.assertTrue(all(s["seconds"] <= 23 for s in r["shorts"]))
            self.assertIn("render", r["clock_seconds"])
            w, h = (int(v) for v in subprocess.check_output(
                ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                 str(out / "episode.mp4")], text=True).strip().split(","))
            self.assertEqual((w, h), (384, 216))
            green = subprocess.check_output(
                ["ffmpeg", "-loglevel", "error", "-ss", "1", "-i", str(out / "episode.mp4"), "-frames:v", "1", "-f", "rawvideo",
                 "-pix_fmt", "rgb24", "-"])
            text = (out / "youtube.txt").read_text(encoding="utf-8")
            self.assertIn("00:00 अध्याय 1 — मोड़ 1", text)
            self.assertIn("अध्याय 5", text)
            self.assertIn("short3.mp4", text)
            self.assertEqual(len(green), 384 * 216 * 3)

    def test_sample_is_only_fifteen_seconds_and_two_pictures(self):
        reply = {"title": "माटी का दीया", "hook": "क्या एक गरीब का माटी का दीया भगवान तक पहुँचेगा?",
                 "scenes": [{"text": " ".join(["गाँव"] * 12), "image": "a small village at dusk, an old man far away",
                             "effect": "diya", "camera": "in"},
                            {"text": " ".join(["मैं"] * 12), "image": "the old man holding a clay lamp", "effect": "none",
                             "camera": "out", "speaker": "माधव", "voice": "elder"}]}
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "work"
            drawn, spoken = [], []

            def images(lines):
                import media
                drawn.extend(lines)
                for k, x in enumerate(lines):
                    f = Path(media.image_file(str(work), x["image"]))
                    f.parent.mkdir(parents=True, exist_ok=True)
                    picture(f, k)

            def voice(lines):
                spoken.extend(lines)
                out = []
                for k, x in enumerate(lines):
                    f = work / f"v{k}.wav"
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=6",
                                    "-ar", "48000", str(f)], check=True)
                    out.append((str(f), 6.0))
                return out
            frame = lambda self, i: Image.new("RGB", (self.w, self.h), (i % 255, 0, 0))   # noqa: E731
            with patch.object(motion, "MODEL", "/missing.onnx"), patch.object(episode, "WIDE", (384, 216)), \
                    patch.object(kahani.Frames, "frame", frame):
                def gpu_run(jobs, out, deadline):                  # one of the two clips comes back
                    Path(out).mkdir(parents=True, exist_ok=True)
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                    "color=c=green:s=208x120:d=2", "-r", "25", str(Path(out) / "s1.mp4")], check=True)
                    return {"ok": True, "state": "done", "by": {"s1": "huggingface"}}
                r = episode.produce_sample("गरीब भक्त", Path(tmp) / "out", work, ask=lambda t: json.loads(json.dumps(reply)),
                                           voice=voice, images=images, gpu_run=gpu_run)
                made = (len(drawn), len(spoken), [x.get("who") for x in spoken])

                def no_gpu(*a):                                     # "GPU band": the free minutes are never touched
                    raise AssertionError("GPU used although it was off")
                shutil.rmtree(work / "gpu")                        # same pictures, no clips left over
                off = episode.produce_sample("गरीब भक्त", Path(tmp) / "off", work,
                                             ask=lambda t: json.loads(json.dumps(reply)), voice=voice, images=images,
                                             gpu_run=no_gpu, gpu=False)
                self.assertEqual((off["gpu_clips"], off["gpu"]["state"]), ([], "off"))
            self.assertEqual(made[:2], (2, 3))
            self.assertEqual(made[2], ["narrator", "narrator", "elder"])
            self.assertEqual(r["pictures"], 2)
            self.assertTrue(14.5 <= r["seconds"] <= 15.5, r["seconds"])           # 18 s of voice, cut to 15
            self.assertEqual(r["gpu_clips"], ["s1"])
            # the clip is drawn as scene 2's picture: green at its start (scene 2 begins at 12 s)
            px = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-ss", "12.5", "-i", str(Path(tmp) / "out" / "sample.mp4"),
                                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
            self.assertEqual(len(px), 384 * 216 * 3)

    def test_ten_second_sample_asks_for_fewer_words(self):
        x = {"title": "दीया", "hook": "क्या भगवान सुनेंगे?",
             "scenes": [{"text": " ".join(["गाँव"] * 7), "image": "a village"}, {"text": " ".join(["मैं"] * 8), "image": "a man"}]}
        self.assertIn("10 सेकंड", episode.sample_prompt("भक्त", 10))
        self.assertEqual(episode.check_sample(x, 10), [])
        self.assertTrue(episode.check_sample(x, 15))                 # too short for 15 s
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "a.mp4", Path(tmp) / "b.mp4"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x36:d=14", "-f", "lavfi",
                            "-i", "sine=d=14", "-shortest", str(src)], check=True)
            episode.cut_sample(src, dst, 10)
            self.assertAlmostEqual(kahani._seconds(dst), 10, delta=0.2)

    def test_clip_motion_is_smooth_and_never_stops(self):
        """Owner: "movement beech mein ruk rahi hai". A 16 fps GPU clip has no repeated frames at 25 fps, the
        hand-off from the clip to the moving picture has no jump, and a long scene never sits on one slow move."""
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            picture(tmp / "p.png")
            clip = tmp / "s0.mp4"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                            "testsrc2=size=832x480:rate=16:duration=3", "-pix_fmt", "yuv420p", str(clip)], check=True)
            lines = [dict(kind="scene", text="भक्त दीया जलाता रहा", scene=0, chapter=0, effect="none", camera="in",
                          who="narrator")]
            p = dict(title="t", chapters=[dict(title="t")])
            fr = episode.EpisodeFrames(p, 1, lines, [(str(tmp / "v.wav"), 16.0)], {0: tmp / "p.png"}, clips={0: clip})
            n = len(fr.clips[0])
            self.assertGreaterEqual(n, int(3 * episode.SLOW * kahani.FPS) - 6)          # slowed: ~3.6 s
            pic = lambda t: fr.picture(0, t).astype(np.float32)                         # noqa: E731
            steps = [np.abs(pic((i + 1) / kahani.FPS) - pic(i / kahani.FPS)).mean() for i in range(n - 1)]
            self.assertGreater(min(steps), 0.05)                                       # no repeated frame
            done = n / kahani.FPS
            self.assertLess(np.abs(pic(done) - pic(done - 1 / kahani.FPS)).mean(), 12)  # no jump at the hand-off
            kinds = [w if w == "clip" else w.camera for _, _, w in fr.segments(0)]
            self.assertEqual(kinds[:2], ["clip", "in"])
            self.assertTrue(all(e - a <= episode.SHOT + 1e-6 for a, e, w in fr.segments(0) if w != "clip"))
            self.assertGreaterEqual(len(set(kinds)), 3)                                 # different camera moves

    def test_cinematic_finish_and_new_camera_angles(self):
        """Owner: "camera ka angle theek ho… realistic cinematic lage". The 16:9 episode gets film colour and
        2.39:1 bars with the caption still on top; its Shorts get the colour without bars; orbit and crane move
        near things more than far ones."""
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            picture(tmp / "p.png")
            lines = [dict(kind="scene", text="भक्त दीया जलाता रहा और मंदिर में रोशनी फैल गई", scene=0, chapter=0,
                          effect="none", camera="in", who="narrator")]
            p = dict(title="t", chapters=[dict(title="t")])
            fr = episode.EpisodeFrames(p, 1, lines, [(str(tmp / "v.wav"), 6.0)], {0: tmp / "p.png"})
            im = np.asarray(fr.frame(30), dtype=float)
            self.assertEqual(im.shape[:2], (1080, 1920))
            self.assertLess(im[:40].mean(), 3)                                   # the top bar
            low = im[1000:1075, 300:1620]
            self.assertGreater(low.max(), 200)                                   # the caption over the lower bar
            self.assertEqual(episode.ShortFrames.GRADE, {"letterbox": False})
            self.assertIn("orbit", [w.camera for _, _, w in fr.segments(0)] + list(motion.EXTRA))
            for cam in motion.EXTRA:
                sc = motion.Scene(tmp / "p.png", cam, 320, 180)
                sc.d[:] = 0.0
                sc.dd = sc.d[:180, :320].copy()
                sc.dd[:, :160] = 1.0                                             # left half near
                a, b = sc.frame(0.0, 0.0), sc.frame(1.0, 0.0)
                near, far = np.abs(b[:, 20:140] - a[:, 20:140]).mean(), np.abs(b[:, 180:300] - a[:, 180:300]).mean()
                self.assertGreater(near, far, cam)

    def test_no_gpu_clip_leaves_the_episode_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(episode.merge_clips(Path(tmp) / "a.mp4", Path(tmp) / "b.mp4", []))

    def test_on_screen_text_has_every_glyph(self):
        import rashifal
        for text in ["अध्याय 3 — मोड़", "चैनल सब्सक्राइब करें", "गरीब भक्त | पूरी कथा", episode.SHORT_OUTRO]:
            self.assertEqual(rashifal.missing_glyphs(text), [], text)


if __name__ == "__main__":
    unittest.main()
