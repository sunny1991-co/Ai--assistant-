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
        self.assertEqual(ns["LYRICS"], GOOD); self.assertEqual(ns["DURATION"], 150.0)
        self.assertIn('["uv", "sync"]', src); self.assertIn("acestep-download", src)
        self.assertIn("ACE-Step/ACE-Step-1.5", src)
        self.assertNotIn("/kaggle/working/ace", src)                  # models never become notebook output

    def test_duration_is_a_full_song(self):
        self.assertEqual(music_studio.duration_for(GOOD), 120.0)                 # 18 lines × 4.5 s + 6 tags × 6 s = 117 → 120
        longer = GOOD.replace("[Outro]", "[Bridge]\nएक\nदो\nतीन\nचार\n[Chorus]\nक\nख\nग\nघ\n[Outro]")
        self.assertEqual(music_studio.duration_for(longer), 26 * 4.5 + 8 * 6)
        self.assertEqual(music_studio.duration_for("[Verse 1]\nएक"), 120.0)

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
        with patch.object(media, "make_images", fake_images):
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


if __name__ == "__main__":
    unittest.main()
