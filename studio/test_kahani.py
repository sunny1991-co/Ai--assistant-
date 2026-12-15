import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

import kahani
import kahani_motion as motion


def story(words=11, scenes=6):   # owner (15 Dec): each part under 50 s
    text = " ".join(["भक्त"] * words)
    part = lambda n: {"title": f"भाग {n}", "hook": "उस रात मंदिर के द्वार पर कौन खड़ा था?",
                      "scenes": [{"text": text, "image": f"poor devotee scene {n}-{k}", "effect": "diya", "camera": "in"}
                                 for k in range(scenes)],
                      "cliff": "और तभी दरवाज़ा अपने आप खुल गया…"}
    return {"title": "गरीब भक्त", "continuity": "An old thin Indian devotee in a white dhoti and saffron shawl, grey beard, "
            "small village temple on a hill.", "parts": [part(n) for n in (1, 2, 3)]}


def picture(path, seed=0):
    im = Image.new("RGB", (1024, 1024), (40, 60, 90))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 600, 1024, 1024), fill=(90, 70, 40))
    d.ellipse((380 + seed * 10, 380, 640 + seed * 10, 900), fill=(230, 150, 60))      # the subject
    im.save(path)


class KahaniTests(unittest.TestCase):
    def test_script_checks_and_one_rewrite(self):
        good = story()
        self.assertEqual(kahani.check(good), [])
        bad = story()
        bad["parts"][0]["hook"] = "कहानी शुरू"
        bad["parts"][1]["scenes"][0]["text"] += " गीता में कहा है"
        problems = kahani.check(bad)
        self.assertTrue(any("hook" in x for x in problems))
        self.assertTrue(any("श्लोक" in x for x in problems))
        self.assertTrue(any("शब्द" in x for x in kahani.check(story(words=4))))
        outline = {k: good[k] for k in ("title", "continuity")}
        outline["parts"] = [{"summary": "s", "turn": "t"}] * 3
        asked = []
        broken = [True]

        def ask(text):
            asked.append(text)
            if "ढाँचा बनाइए" in text:
                return json.loads(json.dumps(outline))
            n = int(text.split("केवल **भाग ")[1][0])
            if n == 2 and broken:                 # a cut-off reply, then one with a problem, then a good one
                broken.pop()
                raise ValueError("AI reply had no JSON")
            if n == 2 and "कमियाँ" not in text:
                return json.loads(json.dumps(bad["parts"][1]))
            return json.loads(json.dumps(good["parts"][n - 1]))
        p = kahani.plan("गरीब भक्त और भगवान", ask)
        self.assertEqual(len(asked), 6)            # outline, part 1, part 2 ×3, part 3
        self.assertIn("कमियाँ", asked[4])
        self.assertIn("भाग 2 का अंत", asked[5])   # each part knows where the last one stopped
        self.assertEqual(p["idea"], "गरीब भक्त और भगवान")
        self.assertEqual(kahani.check(p), [])
        with self.assertRaises(ValueError):
            kahani.plan("x", lambda t: outline if "ढाँचा बनाइए" in t else story(words=3)["parts"][0])

    def test_katha_keeps_the_catalog_events_and_source(self):
        import paurani
        good = story()
        asked = []

        def ask(text):
            asked.append(text)
            n = int(text.split("केवल **भाग ")[1][0])
            part = json.loads(json.dumps(good["parts"][n - 1]))
            part["scenes"][0]["impact"] = True
            return part
        p = kahani.plan("", ask, katha="narasimha")
        self.assertEqual(len(asked), 3)                    # no outline is invented: it comes from the catalog
        spec = paurani.CATALOG["narasimha"]
        for n, text in enumerate(asked):
            self.assertIn(spec["beats"][n], text)
            self.assertIn("कोई नया नाम", text)
        self.assertEqual(p["title"], spec["name"])
        self.assertEqual(p["note"], f"{spec['source']} पर आधारित")
        self.assertTrue(p["parts"][0]["scenes"][0]["impact"])
        boy = kahani.look_for(p, "Prahlada prays alone in the palace hall")
        self.assertIn("young boy", boy)
        self.assertNotIn("lion", boy)                       # the avatar never appears before his moment
        self.assertIn("lion", kahani.look_for(p, "Lord Narasimha appears from the pillar"))
        self.assertEqual(kahani._chunks("एक दो तीन चार पाँच छह"), ["एक दो तीन चार पाँच छह"])
        for key, spec in paurani.CATALOG.items():
            self.assertEqual(len(spec["beats"]), kahani.PARTS, key)
            for field in ("name", "source", "look"):
                self.assertTrue(spec[field].strip(), key)

    def test_samvad_gives_each_character_their_own_voice(self):
        import bhakti_voice
        import samvad
        p, lines = samvad.plan("shiv-parvati")
        who = bhakti_voice.speakers([{"text": x["text"], "who": x["who"]} for x in lines], "katha")
        self.assertEqual(who, [x["who"] for x in lines])
        self.assertEqual({"narrator", "woman", "deep"}, set(who))
        self.assertEqual({x.get("speaker") for x in lines if x["who"] == "deep"}, {"महादेव"})
        self.assertNotIn("॥", " ".join(x["text"] for x in lines))
        self.assertIn("भाव-रूप", p["note"])
        self.assertEqual(bhakti_voice.speakers([{"text": "a"}, {"text": "b"}], "katha"), ["man", "woman"])

    def test_four_pictures_a_part_with_face_close_ups(self):
        p = story()
        for part in p["parts"]:
            for k, sc in enumerate(part["scenes"]):
                sc["image"] = f"devotee scene {k}"
                sc["bhav"] = "श्रद्धा" if k else "गुस्सा"            # an unknown bhav is dropped
        lines = kahani.lines_of(p, 1)
        scenes = {x["scene"]: x for x in lines if x["kind"] == "scene"}
        self.assertEqual(len({x["image"] for x in scenes.values()}), 4)
        self.assertEqual(scenes[1]["image"], scenes[0]["image"])
        self.assertEqual(scenes[4]["image"], scenes[3]["image"])
        self.assertEqual([scenes[k]["camera"] for k in (1, 4)], ["close", "close"])
        self.assertIsNone(scenes[0]["bhav"])
        self.assertEqual(scenes[2]["bhav"], "श्रद्धा")
        self.assertEqual(lines[0]["bhav"], "आश्चर्य")
        self.assertEqual([x["bhav"] for x in lines if x["kind"] == "cliff"], ["रहस्य"])
        self.assertEqual([x["lead"] for x in lines if x["kind"] == "cliff"], [0.7])
        with tempfile.TemporaryDirectory() as tmp:          # the close-up moves towards the subject's head
            f = Path(tmp) / "a.png"
            picture(f, seed=12)
            near = np.zeros((round(motion.H * motion.MARGIN), round(motion.W * motion.MARGIN)), np.float32)
            near[900:2000, 750:1100] = 1.0                  # the subject: right of centre, head at y≈900
            with patch.object(motion, "depth", return_value=near), patch.object(motion, "LAST_DEPTH", "model"):
                sc = motion.Scene(f, "close")
                self.assertGreater(sc.fx, 0)
                centre, half = sc.oy + motion.H / 2 + sc.fy, motion.H / 2 / motion.CLOSE[0]
                self.assertLess(centre - half, 900)          # the head is in the upper half of the close-up
                self.assertGreater(centre, 900)
                self.assertEqual(sc.frame(0.5, 1.0).shape, (motion.H, motion.W, 3))

    def test_characters_speak_in_their_own_voices(self):
        import bhakti_voice
        self.assertTrue(set(kahani.VOICES) <= set(bhakti_voice.EDGE))
        self.assertEqual(bhakti_voice.EDGE["child"][0], "hi-IN-SwaraNeural")
        self.assertIn("asura", bhakti_voice.VOICE_FX)
        part = story()["parts"][0]
        part["scenes"][1].update(text="पिताजी, मेरे प्रभु हर जगह हैं, इस खंभे में भी हैं।", speaker="प्रह्लाद", voice="asura")
        self.assertEqual(kahani.check_part(part, 1, "narasimha"), [])
        bad = json.loads(json.dumps(part))
        bad["scenes"][4].update(text="मैं तुम्हें सौ वरदान दूँगा और सब जीत लूँगा, यही मेरा वचन है।", speaker="इंद्र")
        self.assertTrue(any("बोलने वाला" in x for x in kahani.check_part(bad, 1, "narasimha")))
        long = json.loads(json.dumps(part))
        long["scenes"][1]["text"] = " ".join(["प्रभु"] * 30)
        self.assertTrue(any("संवाद" in x for x in kahani.check_part(long, 1, "narasimha")))
        free = json.loads(json.dumps(part))
        free["scenes"][1]["voice"] = "robot"
        self.assertTrue(any("voice" in x for x in kahani.check_part(free, 1)))

        def ask(text):
            return json.loads(json.dumps(part))
        p = kahani.plan("", ask, katha="narasimha")
        said = p["parts"][0]["scenes"][1]
        self.assertEqual(said["voice"], "child")               # the catalog casts Prahlada, not the AI
        lines = kahani.lines_of(p, 1)
        self.assertEqual(lines[2]["who"], "child")
        self.assertEqual(lines[2]["speaker"], "प्रह्लाद")
        self.assertEqual({x["who"] for x in lines if not x.get("speaker")}, {"narrator"})

    def test_feelings_bend_a_character_voice_and_dots_are_a_beat(self):
        import bhakti_voice as bv
        self.assertEqual(bv.pause_marks("माँ… तुम")[0], ("माँ", "beat"))
        self.assertEqual(bv.pause_points("माँ… तुम", [("माँ", 0.0, 0.4), ("तुम", 0.5, 0.8)], {"comma": 0.3})[0][1],
                         0.3 * 2.2)
        sent = {}

        async def fake(text, voice, pitch, path, rate=None):
            sent.update(voice=voice, pitch=pitch, rate=rate)
            Path(path).write_bytes(b"x")
            return []
        with tempfile.TemporaryDirectory() as tmp, patch.object(bv, "_edge", fake):
            bv.edge_raw("नहीं!", "asura", Path(tmp) / "a.mp3", "क्रोध")
            self.assertEqual(sent["pitch"], "-19Hz")            # the asura's -20Hz, bent up by anger
            self.assertEqual(sent["rate"], "-4%")               # anger +2%, the asura 6% slower
            bv.edge_raw("माँ…", "man", Path(tmp) / "b.mp3", "करुणा")
            self.assertEqual(sent["pitch"], "-4Hz")             # the narrator follows the feeling fully

    def test_light_lip_sync(self):
        import wave
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "a.wav"
            sig = np.concatenate([np.zeros(12000), 0.5 * np.sin(np.arange(12000) * 0.3)])
            with wave.open(str(wav), "wb") as f:
                f.setnchannels(1); f.setsampwidth(2); f.setframerate(24000)
                f.writeframes((sig * 32767).astype(np.int16).tobytes())
            env = kahani.loudness_envelope(wav)
            self.assertLess(env[2:10].max(), 0.05)             # silence: closed
            self.assertGreater(env[16:22].min(), 0.8)          # a loud voice: open
            f = Path(tmp) / "p.png"
            picture(f)
            self.assertIsNone(motion.mouth_box(np.asarray(Image.open(f).convert("RGB"))))   # no face: no lip-sync
            sc = motion.Scene(f, "close")
            self.assertIsNone(sc.mouth)
            self.assertTrue(np.array_equal(sc.frame(.5, 1, 0), sc.frame(.5, 1, 1)))
            sc.mouth = (sc.cw / 2, sc.ch / 2, 60.0, 30.0)      # a mouth at the picture centre
            a, b = sc.frame(.5, 1, 0), sc.frame(.5, 1, 1)
            ys, xs = np.nonzero(np.abs(a - b).sum(axis=2) > 1)
            self.assertTrue(len(xs))
            self.assertLess(xs.max() - xs.min(), 400)          # only around the mouth
            self.assertLess(ys.max() - ys.min(), 400)

    def test_war_effects_draw(self):
        rgb = np.full((1920, 1080, 3), 100, np.float32)
        for kind in ("fire", "lightning", "dust"):
            air = motion.Atmosphere(kind, seed=1)
            seen = []
            for t in (0.1, 1.3):
                im = Image.fromarray(np.clip(air.tint(rgb, t), 0, 255).astype(np.uint8)).convert("RGBA")
                air.draw(im, t)
                seen.append(np.asarray(im))
            self.assertFalse(np.array_equal(seen[0], seen[1]), kind)
        self.assertGreater(motion.Atmosphere("lightning", seed=0).flash(0.1), .9)

    def test_any_json_reply_is_read(self):
        self.assertEqual(kahani.json_reply('ठीक है:\n```json\n{"title": "क", "parts": [1, 2,],}\n```'), {"title": "क", "parts": [1, 2]})
        self.assertEqual(kahani.json_reply('{"a": 1} और {"title": "x", "continuity": "y"}')["title"], "x")
        with self.assertRaises(ValueError):
            kahani.json_reply("कोई JSON नहीं")

    def test_lines_have_question_cliff_and_next_part(self):
        p = story()
        lines = kahani.lines_of(p, 1)
        self.assertEqual([x["kind"] for x in lines], ["hook"] + ["scene"] * 6 + ["cliff", "next"])
        self.assertIn("भाग दो कल", lines[-1]["text"])
        self.assertIn("सब्सक्राइब", kahani.lines_of(p, 3)[-1]["text"])
        self.assertTrue(all(p["continuity"][:30] in x["image"] for x in lines))
        self.assertEqual(lines[0]["image"], lines[1]["image"])          # the question shows the first scene

    def test_depth_parallax_moves_near_more_than_far(self):
        with tempfile.TemporaryDirectory() as tmp:
            picture(Path(tmp) / "a.jpg")
            with patch.object(motion, "MODEL", "/missing.onnx"):
                sc = motion.Scene(Path(tmp) / "a.jpg", "right", w=216, h=384)
            self.assertEqual(motion.LAST_DEPTH, "estimated")
            a, b = sc.frame(0.0, 0.0), sc.frame(1.0, 0.0)
            diff = np.abs(a - b).mean(axis=2)
            near = diff[int(384 * .85):, :].mean()
            far = diff[:int(384 * .15), :].mean()
            self.assertGreater(near, far)
            self.assertGreater(diff.mean(), 1.0)                        # the picture really moves

    def test_on_screen_text_has_every_glyph(self):
        import rashifal
        for text in [kahani.DISCLAIMER, *kahani.NEXT.values(), "भाग 1 | गरीब भक्त"]:
            self.assertEqual(rashifal.missing_glyphs(text), [], text)

    def test_atmosphere_draws_and_frames_loop(self):
        im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 255))
        for kind in motion.EFFECTS:
            motion.Atmosphere(kind).draw(im, 1.3)
        self.assertGreater(np.asarray(im)[..., :3].max(), 0)

    def test_produce_three_moving_shorts(self):
        p = story(words=14, scenes=5)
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
                    sec = 1.2 + .25 * len(x["text"].split())
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                    f"sine=f=220:d={sec}", "-ar", "48000", str(f)], check=True)
                    out.append((str(f), sec))
                return out
            with patch.object(motion, "MODEL", "/missing.onnx"), patch.object(motion, "W", 216), patch.object(motion, "H", 384), \
                    patch.object(kahani, "PART_SECONDS", (10, 120)), \
                    patch.object(kahani.Frames, "frame", lambda self, i: Image.new("RGB", (216, 384), (i % 255, 0, 0))):
                outline = dict(title=p["title"], continuity=p["continuity"], parts=[{"summary": "s", "turn": "t"}] * 3)
                ask = lambda t: json.loads(json.dumps(outline if "ढाँचा बनाइए" in t else p["parts"][int(t.split("केवल **भाग ")[1][0]) - 1]))   # noqa: E731
                r = kahani.produce("गरीब भक्त", Path(tmp) / "out", work, ask=ask,
                                   voice=voice, images=images)
            out = Path(tmp) / "out"
            for n in (1, 2, 3):
                self.assertTrue((out / f"part{n}.mp4").exists())
                self.assertTrue((out / f"thumbnail{n}.jpg").exists())
                self.assertEqual(r["parts"][n]["scenes"], 5)
            text = (out / "youtube.txt").read_text(encoding="utf-8")
            self.assertIn("काल्पनिक", text)
            self.assertIn("भाग 2 कल", text)


if __name__ == "__main__":
    unittest.main()
