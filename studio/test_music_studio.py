"""Music Studio: lyrics are checked, the Kaggle script is valid Python, the song is trimmed and made safe, the video passes
the final check. Kaggle itself is faked here."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import final_check
import music_studio

GOOD = """[Intro]
जय जय शिव शंकर भोले
[Verse 1]
कैलाश शिखर पर बैठे भोले
गंगा जटा में धारे भोले
डमरू बाजे डम डम डम
भक्तों के दुख हरते भोले
[Chorus]
हर हर महादेव बोलो मन से
शिव का नाम जपो हर पल से
भोले की महिमा सबसे न्यारी
जय हो शंकर जय त्रिपुरारी
[Verse 2]
नंदी संग विराजे स्वामी
सबके मन के अंतर्यामी
बेलपत्र जल अर्पण करते
श्रद्धा से हम वंदन करते
[Chorus]
हर हर महादेव बोलो मन से
शिव का नाम जपो हर पल से
भोले की महिमा सबसे न्यारी
जय हो शंकर जय त्रिपुरारी
[Outro]
ॐ नमः शिवाय ॐ नमः शिवाय"""


class MusicStudioTest(unittest.TestCase):
    def test_lyrics_rules(self):
        self.assertEqual(music_studio.check_lyrics(GOOD), [])
        self.assertTrue(music_studio.check_lyrics(GOOD.replace("[Chorus]", "[Mukhda]")))          # unknown tag
        self.assertTrue(music_studio.check_lyrics(GOOD.replace("हर हर महादेव बोलो मन से", "har har mahadev bolo")))  # not Devanagari
        once = GOOD[:GOOD.rfind("[Chorus]")]
        self.assertTrue(any("Chorus" in p for p in music_studio.check_lyrics(once)))          # the refrain must return

    def test_lyrics_retry_names_the_problem_then_accepts(self):
        asked = []
        answers = [json.dumps({"title": "x", "lyrics": "[Verse 1]\nएक पंक्ति"}, ensure_ascii=False),
                   json.dumps({"title": "भोले की महिमा", "lyrics": GOOD}, ensure_ascii=False)]
        def ask(prompt):
            asked.append(prompt); return answers[len(asked) - 1]
        title, lyrics = music_studio.write_lyrics("शिव", "bhajan", "k", ask=ask)
        self.assertEqual(title, "भोले की महिमा"); self.assertEqual(lyrics, GOOD)
        self.assertIn("पिछली बार की समस्याएँ", asked[1]); self.assertIn("कॉपीराइट", asked[0])

    def test_kernel_is_valid_python_and_uses_the_official_install(self):
        src = music_studio.kernel_source("caption 'quoted'", GOOD, 150.0)
        compile(src, "kernel", "exec")
        ns = {}
        exec(src.split("\nimport inspect", 1)[0], ns)                 # the constants at the top
        compile(ns["SING"], "sing", "exec")
        # 22 Dec: float16 NaN on Kaggle's T4 — the same language is tried again in float32, once
        self.assertIn("to_float32()", ns["SING"])
        self.assertIn('"NaN" in str(res.error)', ns["SING"])
        self.assertEqual(ns["LYRICS"], GOOD); self.assertEqual(ns["DURATION"], 150.0)
        self.assertIn('uv_bin, "sync"', src); self.assertIn("acestep-download", src)
        self.assertIn("ACE-Step/ACE-Step-1.5", src)
        self.assertNotIn("/kaggle/working/ace", src)                  # models never become notebook output

    def test_duration_is_a_full_song(self):
        self.assertEqual(music_studio.duration_for(GOOD), 120.0)                 # 18 lines × 4.5 s + 6 tags × 6 s = 117 → 120
        longer = GOOD.replace("[Outro]", "[Bridge]\nएक\nदो\nतीन\nचार\n[Chorus]\nक\nख\nग\nघ\n[Outro]")
        self.assertEqual(music_studio.duration_for(longer), 26 * 4.5 + 8 * 6)
        self.assertEqual(music_studio.duration_for("[Verse 1]\nएक"), 120.0)

    def test_short_cut_is_a_vertical_55_second_short(self):
        d = Path(tempfile.mkdtemp())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1920x1080:rate=24:duration=80",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=80", "-shortest", "-c:v", "libx264", "-preset",
                        "ultrafast", "-c:a", "aac", str(d / "long.mp4")], check=True)
        short = music_studio.short_cut(d, 80)
        report = final_check.check(short)          # the default Shorts limit: 55 s
        self.assertTrue(report["ok"], report)
        self.assertEqual((report["measured"]["width"], report["measured"]["height"]), (1080, 1920))
        self.assertLessEqual(report["measured"]["seconds"], 55.1)
        self.assertIsNone(music_studio.short_cut(d, 20))   # too short a song: no Short

    def test_finish_trims_and_makes_the_song_safe_then_video_passes_final_check(self):
        d = Path(tempfile.mkdtemp())
        raw = d / "song.mp3"
        # 2 s silence, 70 s of a loud (clipping) tone, 3 s silence
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        "sine=frequency=440:sample_rate=48000:duration=70", "-af",
                        "volume=12,adelay=2000|2000,apad=pad_dur=3", "-c:a", "libmp3lame", str(raw)], check=True)
        out = d / "out"; out.mkdir()
        sound = music_studio.finish(raw, out / "song.mp3")
        self.assertLessEqual(sound["true_peak"], -1.0)
        self.assertAlmostEqual(sound["lufs"], -14, delta=1.5)
        self.assertAlmostEqual(sound["seconds"], 70, delta=1.5)                        # silence trimmed
        import media
        def fake_images(folder, lines, log=print, *, style=""):
            for i, l in enumerate(lines):
                f = Path(media.image_file(folder, l["image"])); f.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                f"testsrc2=size=1344x768:rate=1:duration=1", "-frames:v", "1", str(f)], check=True)
        with patch.object(media, "make_images", fake_images), patch.dict("os.environ", {"DEPTH_CAMERA": "off"}):
            music_studio.video(d / "work", out, "शिव", out / "song.mp3", sound["seconds"])
        report = final_check.check(out / "long.mp4")
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["measured"]["width"], 1920)
        self.assertTrue(final_check.thumbnail_ok(out / "thumbnail.jpg"))

    def test_a_short_song_is_refused(self):
        d = Path(tempfile.mkdtemp())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=duration=20",
                        str(d / "s.mp3")], check=True)
        with self.assertRaisesRegex(RuntimeError, "छोटा"):
            music_studio.finish(d / "s.mp3", d / "o.mp3")


OWN = """भोले तेरे दर पर आया हूँ
दिल में आस लगाया हूँ
सुन ले मेरी विनती स्वामी
मैं तो तेरा जाया हूँ

डमरू वाले जटा धारी
तेरी महिमा सबसे न्यारी
गंगा बहती तेरी जटा से
पावन धरती सारी

नंदी संग कैलाश बिराजे
भक्तों के सब काज सँवारे
"""


class OwnLyricsTest(unittest.TestCase):
    """Owner: "bs main bhajan aur song likhun aur pura song automatic bane"."""

    def test_tagger_keeps_every_word_and_makes_a_singable_song(self):
        lyrics = music_studio.tag_lyrics(OWN)
        self.assertEqual(music_studio.check_lyrics(lyrics), [])
        sung = [l for l in lyrics.splitlines() if not l.startswith("[")]
        for line in OWN.strip().splitlines():
            if line.strip():
                self.assertIn(line.strip(), sung)
        self.assertGreaterEqual(lyrics.count("[Chorus]"), 2)
        self.assertTrue(lyrics.startswith("[Chorus]\nभोले तेरे दर पर आया हूँ"))     # the first stanza is the mukhda

    def test_a_repeated_stanza_is_the_mukhda_and_notes_are_dropped(self):
        text = "[मेरा नोट]\nपहला अंतरा एक\nपहला अंतरा दो\n\nमुखड़ा एक\nमुखड़ा दो\n\nमुखड़ा एक\nमुखड़ा दो"
        lyrics = music_studio.tag_lyrics(text)
        self.assertTrue(lyrics.startswith("[Chorus]\nमुखड़ा एक"))
        self.assertNotIn("नोट", lyrics)

    def test_gemini_polishes_and_the_title_is_the_owners(self):
        good = json.dumps({"title": "x", "lyrics": GOOD}, ensure_ascii=False)
        mine = GOOD.replace("[Chorus]", "").replace("[Verse 1]", "").replace("[Verse 2]", "")
        title, lyrics, how = music_studio.polish_lyrics(mine, "bhajan", "k", title="मेरा भजन", ask=lambda p: good)
        self.assertEqual((title, lyrics, how), ("मेरा भजन", GOOD, "gemini"))

    def test_without_gemini_or_when_it_fails_the_owners_words_stay(self):
        def broken(prompt):
            raise TimeoutError
        for key, ask in ((None, None), ("k", broken)):
            title, lyrics, how = music_studio.polish_lyrics(OWN, "song", key, ask=ask)
            self.assertEqual(how, "tagger")
            self.assertEqual(lyrics, music_studio.tag_lyrics(OWN))
            self.assertEqual(title, "भोले तेरे दर पर आया हूँ")

    def test_a_reply_that_drops_the_owners_words_is_not_used(self):
        other = json.dumps({"title": "x", "lyrics": GOOD}, ensure_ascii=False)       # a fine song, but not the owner's
        asked = []
        title, lyrics, how = music_studio.polish_lyrics(OWN, "bhajan", "k", ask=lambda p: asked.append(p) or other)
        self.assertEqual(how, "tagger"); self.assertEqual(len(asked), 2)
        self.assertIn("शब्द बदल गए", asked[1])

    def test_too_few_lines_is_explained(self):
        with self.assertRaisesRegex(RuntimeError, "12–40"):
            music_studio.polish_lyrics("बस एक पंक्ति", "song", None)

    def test_a_song_needs_no_deity(self):
        d = Path(tempfile.mkdtemp())
        (d / "bol.txt").write_text(OWN, encoding="utf-8")
        with patch.dict("os.environ", {}, clear=False), \
                patch("gpu_clip.run", return_value={"ok": False, "state": "no-credentials"}) as run, \
                self.assertRaisesRegex(SystemExit, "Kaggle"):
            import os; os.environ.pop("GEMINI_API_KEY", None)
            music_studio.main(["--kind", "song", "--lyrics-file", str(d / "bol.txt"), "--out", str(d / "o")])
        self.assertIn("Hindi melodic song", run.call_args.kwargs["source"])
        self.assertIn("डमरू वाले जटा धारी", (d / "o" / "bol.txt").read_text(encoding="utf-8"))
        self.assertEqual((d / "o" / "mere-bol.txt").read_text(encoding="utf-8").strip(), OWN.strip())
        with self.assertRaisesRegex(SystemExit, "देवता"):
            music_studio.main(["--kind", "bhajan", "--lyrics-file", str(d / "bol.txt"), "--out", str(d / "o")])

    def test_workflow_takes_lyrics_only_through_a_file(self):
        import yaml
        wf = yaml.safe_load((Path(__file__).parent.parent / ".github/workflows/music-studio.yml").read_text())
        step = next(s for s in wf["jobs"]["song"]["steps"] if s.get("id") == "make")
        self.assertNotIn("${{", step["run"])                       # inputs never pasted into the script
        self.assertEqual(step["env"]["LYRICS"], "${{ inputs.lyrics }}")
        d = Path(tempfile.mkdtemp())
        tricky = 'पंक्ति $(touch HACKED) `touch HACKED2` "उद्धरण" \'एक\' $HOME\nदूसरी पंक्ति'
        script = step["run"].replace("cd studio && python music_studio.py", "printf '%s\\n' \"$@\" > args.txt; true")
        subprocess.run(["bash", "-e", "-c", script], cwd=d, check=True,
                       env={"PATH": "/usr/bin:/bin", "RUNNER_TEMP": str(d), "LYRICS": tricky, "KIND": "song",
                            "DEITY": "", "TITLE": "t", "STYLE": ""})
        self.assertEqual((d / "mere-bol.txt").read_text(encoding="utf-8"), tricky + "\n")
        self.assertFalse((d / "HACKED").exists() or (d / "HACKED2").exists())
        self.assertIn("--lyrics-file", (d / "args.txt").read_text())


    def test_gemini_writes_a_whole_song_on_a_theme(self):
        asked = []
        good = json.dumps({"title": "माँ", "lyrics": GOOD}, ensure_ascii=False)
        title, lyrics = music_studio.write_lyrics("", "song", "k", ask=lambda p: asked.append(p) or good, theme="माँ का प्यार")
        self.assertEqual((title, lyrics), ("माँ", GOOD))
        self.assertIn("माँ का प्यार", asked[0]); self.assertIn("कॉपीराइट", asked[0])


    def test_daily_bhajan_takes_the_weekdays_deity_and_the_search_mood(self):
        import datetime as dt
        asked = []
        def suggest(q):
            asked.append(q)
            return ["hanuman bhajan mangalwar", "hanuman bhajan mangalwar", "https://x.example 12345", "hanuman bhajan bal roop"]
        deity, theme = music_studio.daily_pick(dt.date(2026, 12, 15), suggest=suggest)   # a Tuesday
        self.assertEqual(deity, "हनुमान")
        self.assertEqual(theme, "hanuman bhajan mangalwar, hanuman bhajan bal roop")      # no repeats, no links
        self.assertEqual(asked, ["hanuman bhajan", "हनुमान भजन"])
        self.assertEqual(music_studio.daily_pick(dt.date(2026, 12, 14), suggest=lambda q: [])[0], "शिव")   # Monday
        self.assertEqual(music_studio.daily_pick(dt.date(2026, 12, 14), suggest=lambda q: []), ("शिव", ""))  # offline
        good = json.dumps({"title": "बजरंग", "lyrics": GOOD}, ensure_ascii=False)
        prompts = []
        music_studio.write_lyrics(deity, "bhajan", "k", ask=lambda p: prompts.append(p) or good, theme=theme)
        self.assertIn("hanuman bhajan bal roop", prompts[0]); self.assertIn("बिल्कुल न लें", prompts[0])
        music_studio.write_lyrics(deity, "bhajan", "k", ask=lambda p: prompts.append(p) or good)
        self.assertNotIn("YouTube", prompts[-1])                                         # no theme: the old prompt


    def test_a_busy_gemini_does_not_stop_the_song(self):
        import writer
        calls, waits = [], []
        def gemini(prompt, key, models):
            calls.append(models[0])
            if len(calls) < 5:
                raise writer.ApiError("busy", 503)
            return '{"title": "t", "lyrics": "x"}', models[0]
        with patch.object(writer, "gemini_plain", gemini):
            self.assertIn('"title"', music_studio.ask_writer("k", sleep=waits.append)("p"))
        self.assertEqual(waits, [20, 60]); self.assertEqual(len(calls), 5)

    def test_then_sarvam_then_cloudflare(self):
        import writer
        busy = lambda *a, **k: (_ for _ in ()).throw(writer.ApiError("busy", 503))
        env = {"SARVAM_API_KEY": "s", "CF_ACCOUNT_ID": "a", "CF_API_TOKEN": "c"}
        with patch.object(writer, "gemini_plain", busy), patch.dict("os.environ", env), \
                patch.object(writer, "sarvam", side_effect=writer.ApiError("no credit", 402)), \
                patch.object(writer, "cloudflare", return_value=("from cloudflare", "m")):
            self.assertEqual(music_studio.ask_writer("k", sleep=lambda s: None)("p"), "from cloudflare")
        with patch.object(writer, "gemini_plain", side_effect=writer.ApiError("bad key", 400)), \
                patch.dict("os.environ", {}, clear=True), self.assertRaisesRegex(RuntimeError, "कोई सेवा"):
            waits = []
            music_studio.ask_writer("k", sleep=waits.append)("p")
        self.assertEqual(waits, [])                                    # a bad key is not waited on


class CameraTest(unittest.TestCase):
    """Owner: "realistic screen, kuch photo ke saath camera ka focus" — depth camera moves with focus pulls."""

    def test_focus_pull_and_dissolves_make_a_full_length_video(self):
        try:
            import cv2  # noqa: F401
            import numpy as np
        except ImportError:
            self.skipTest("opencv not installed")
        import depth_camera
        from PIL import Image
        d = Path(tempfile.mkdtemp())
        pics = []
        for i, colour in enumerate(("red", "green", "blue")):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            f"testsrc2=size=640x360:rate=1:duration=1,drawbox=c={colour}:t=40", "-frames:v", "1",
                            str(d / f"{i}.png")], check=True)
            pics.append(str(d / f"{i}.png"))
        ramp = lambda img: np.tile(np.linspace(0, 1, img.size[1], dtype=np.float32)[:, None], (1, img.size[0]))
        with patch.object(depth_camera, "depth", ramp):
            music_studio.camera(pics, d / "v.mp4", 6, size=(320, 180), fps=12)
            shot = depth_camera.FocusShot(Image.open(pics[0]), (320, 180), "dolly-in", ramp(Image.open(pics[0])))
            near, far = np.asarray(shot.frame(0.0), float), np.asarray(shot.frame(1.0), float)
        out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,nb_frames",
                                       "-of", "csv=p=0", str(d / "v.mp4")], text=True).strip().split(",")
        self.assertEqual(out[:2], ["320", "180"])
        self.assertGreaterEqual(int(out[2]), 6 * 12)                 # at least the song's length
        sharp = lambda a, rows: np.abs(np.diff(a[rows], axis=1)).mean()
        top, bottom = slice(10, 50), slice(130, 170)                 # top = far, bottom = near
        self.assertGreater(sharp(near, bottom) / sharp(near, top), sharp(far, bottom) / sharp(far, top))   # focus moved


class GeminiKeyFailoverTest(unittest.TestCase):
    """Quota exhaustion on the primary key must retry the same request with the backup."""

    def setUp(self):
        import writer
        writer._GEMINI_ACTIVE_KEY = None

    def test_plain_request_switches_to_backup_on_429(self):
        import writer
        calls = []
        def post(url, body, headers, timeout=300):
            calls.append(url)
            if "key=primary" in url:
                raise writer.ApiError("RESOURCE_EXHAUSTED quota exceeded", 429)
            return {"candidates": [{"content": {"parts": [{"text": '{"ok":true}'}]}}]}
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), \
                patch.object(writer, "gemini_models", return_value=["gemini-test"]), \
                patch.object(writer, "_post", side_effect=post):
            answer, model = writer.gemini_plain("prompt", "primary", models=("gemini-test",))
        self.assertEqual(answer, '{"ok":true}')
        self.assertEqual(model, "gemini-test")
        self.assertEqual(len(calls), 2)
        self.assertIn("key=primary", calls[0])
        self.assertIn("key=backup", calls[1])

    def test_light_model_answers_when_the_asked_one_is_out_or_busy(self):
        import writer
        for code in (429, 503):
            calls = []
            def post(url, body, headers, timeout=300):
                calls.append(url)
                if "flash-lite" not in url:
                    raise writer.ApiError("busy", code)
                return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
            writer._GEMINI_ACTIVE_KEY = None
            with patch.dict("os.environ", {}, clear=True), patch.object(writer, "_post", side_effect=post):
                self.assertEqual(writer.gemini_plain("p", "k"), ("ok", "gemini-flash-lite-latest"))
        with patch.dict("os.environ", {}, clear=True), patch.object(writer, "_post", side_effect=writer.ApiError("bad key", 400)) as sent:
            with self.assertRaises(writer.ApiError):
                writer.gemini_plain("p", "k")
        self.assertEqual(sent.call_count, 1)

    def test_quiz_tries_the_next_model_before_the_backup_key(self):
        import writer
        calls = []
        def post(url, body, headers, timeout=300):
            calls.append(url)
            if "m1:" in url or "m2:" in url:
                raise writer.ApiError("RESOURCE_EXHAUSTED quota exceeded", 429)
            return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), patch.object(writer, "_post", side_effect=post):
            answer, model = writer.gemini_plain("p", "primary", models=("m1", "m2", "m3"), next_model_on_quota=True)
        self.assertEqual((answer, model), ("ok", "m3"))
        self.assertTrue(all("key=primary" in u for u in calls))
        calls.clear()
        def all_out(url, body, headers, timeout=300):
            calls.append(url)
            if "key=primary" in url:
                raise writer.ApiError("RESOURCE_EXHAUSTED quota exceeded", 429)
            return {"candidates": [{"content": {"parts": [{"text": "backup"}]}}]}
        writer._GEMINI_ACTIVE_KEY = None
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), patch.object(writer, "_post", side_effect=all_out):
            answer, _ = writer.gemini_plain("p", "primary", models=("m1", "m2"), next_model_on_quota=True)
        self.assertEqual(answer, "backup")
        self.assertEqual(len(calls), 3)

    def test_owner_common_key_is_last_backup_behind_channel_keys(self):
        import writer
        env = {"GEMINI_API_KEY": "wife", "GEMINI_API_KEY_2": "wife2", "GEMINI_API_KEY_3": "owner"}
        with patch.dict("os.environ", env, clear=True):
            self.assertEqual(writer._gemini_keys("wife"), ["wife", "wife2", "owner"])
        with patch.dict("os.environ", {"GEMINI_API_KEY": "owner", "GEMINI_API_KEY_3": "owner"}, clear=True):
            self.assertEqual(writer._gemini_keys("owner"), ["owner"])

    def test_channel_keys_keeps_common_gemini_as_backup(self):
        script = ('export GEMINI_API_KEY=owner GEMINI_API_KEY_SANATAN=wife CHANNEL_KEYS=SANATAN; '
                  'source channel_keys.sh >/dev/null; echo "$GEMINI_API_KEY $GEMINI_API_KEY_3"')
        out = subprocess.run(["bash", "-c", script], cwd=Path(__file__).parent, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "wife owner")

    def test_403_resource_exhausted_switches_but_invalid_key_does_not(self):
        import writer
        calls = []
        def post(url, body, headers, timeout=300):
            calls.append(url)
            if "key=primary" in url:
                raise writer.ApiError("403 RESOURCE_EXHAUSTED: quota exceeded", 403)
            return {"candidates": [{"content": {"parts": [{"text": "backup worked"}]}}]}
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), \
                patch.object(writer, "gemini_models", return_value=["gemini-test"]), \
                patch.object(writer, "_post", side_effect=post):
            answer, _ = writer.gemini_plain("prompt", "primary", models=("gemini-test",))
        self.assertEqual(answer, "backup worked")
        self.assertEqual(len(calls), 2)

        calls.clear()
        def invalid(url, body, headers, timeout=300):
            calls.append(url)
            raise writer.ApiError("API_KEY_INVALID: invalid key", 403)
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), \
                patch.object(writer, "gemini_models", return_value=["gemini-test"]), \
                patch.object(writer, "_post", side_effect=invalid), \
                self.assertRaises(writer.ApiError):
            writer.gemini_plain("prompt", "primary", models=("gemini-test",))
        self.assertEqual(len(calls), 1)

    def test_search_request_switches_to_backup_on_quota(self):
        import writer
        calls = []
        def post(url, body, headers, timeout=300):
            calls.append(url)
            if "key=primary" in url:
                raise writer.ApiError("rate limit", 429)
            return {"candidates": [{"content": {"parts": [{"text": "answer"}]}}]}
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), \
                patch.object(writer, "gemini_models", return_value=["gemini-test"]), \
                patch.object(writer, "_post", side_effect=post):
            answer, sources, label = writer.gemini("prompt", "primary")
        self.assertEqual(answer, "answer")
        self.assertEqual(sources, [])
        self.assertEqual(len(calls), 2)
        self.assertIn("key=backup", calls[1])



    def test_backup_remains_active_for_later_calls_in_same_job(self):
        import writer
        calls = []
        def post(url, body, headers, timeout=300):
            calls.append(url)
            if "key=primary" in url:
                raise writer.ApiError("quota", 429)
            return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
        with patch.dict("os.environ", {"GEMINI_API_KEY_2": "backup"}, clear=True), \
                patch.object(writer, "gemini_models", return_value=["gemini-test"]), \
                patch.object(writer, "_post", side_effect=post):
            writer.gemini_plain("first", "primary", models=("gemini-test",))
            calls.clear()
            writer.gemini_plain("second", "primary", models=("gemini-test",))
        self.assertEqual(len(calls), 1)
        self.assertIn("key=backup", calls[0])


if __name__ == "__main__":
    unittest.main()
