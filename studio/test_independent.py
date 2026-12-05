import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import independent

def fixture():
    def scenes(n, words):
        return [{"text": " ".join(["कथा"] * words), "image": "Room or temple scene " + str(i), "mood": "normal", "layout": [["बिस्तर",5,10,40,50]]} for i in range(n)]
    return {"title":"परीक्षण", "short_title":"कथा", "description":"परीक्षण", "short":scenes(6,15), "long":scenes(30,24)}

class StudioTests(unittest.TestCase):
    def test_daily_edition(self):
        import rashifal
        readings = dict.fromkeys(rashifal.SIGNS, "पुराने दोस्त से बात हो सकती है।")
        bday = {"करें": ["परिवार के साथ मीठा खाएँ", "किसी पुराने मित्र को फोन करें"], "न करें": ["छोटी बातों पर गुस्सा न करें", "जल्दबाजी में बड़ा फैसला टालें"]}
        with patch.dict(os.environ, {"SARVAM_API_KEY":"test"}, clear=True), patch.object(rashifal.writer, "sarvam", return_value=(json.dumps({"short":readings, "जन्मदिन":bday}), [])):
            edition = rashifal.plan("2026-12-04")
        self.assertEqual(len(edition["short"]), 14)
        self.assertEqual([s["text"].split("।")[0].removesuffix(" राशि") for s in edition["short"][:12]], rashifal.SIGNS)
        self.assertEqual([s["image"] for s in edition["short"][12:]], ["@birthday-0", "@birthday-1"])
        self.assertIn("किसी पुराने मित्र को फोन करें।", edition["short"][12]["text"])
        self.assertIn("🎂 जिनका आज जन्मदिन है", edition["description"])
        self.assertIn("4 दिसंबर 2026", edition["title"])
        with TemporaryDirectory() as tmp:
            rashifal.draw_cards(tmp, edition["continuity"], edition["short"])
            for scene in edition["short"]:
                self.assertTrue(Path(independent.media.image_file(tmp, scene["image"])).is_file())
        # no invented birthday text: missing twice → the run fails
        with patch.dict(os.environ, {"SARVAM_API_KEY":"test"}, clear=True), patch.object(rashifal.writer, "sarvam", return_value=(json.dumps({"short":readings}), [])) as ai:
            with self.assertRaisesRegex(ValueError, "Birthday"):
                rashifal.plan("2026-12-04")
            self.assertEqual(ai.call_count, 2)

    def test_youtube_text_per_channel(self):
        daily = {"title":"5 दिसंबर 2026 का राशिफल","short_title":"आज की 12 राशियाँ","description":"मनोरंजन के लिए काल्पनिक दैनिक राशिफल।\n\n🎂 जन्मदिन","disclosure":"मनोरंजन के लिए काल्पनिक दैनिक राशिफल; ज्योतिषीय दावा नहीं।","sources":[]}
        t = independent.youtube_text("sanatan", daily, ["short"], daily=True, topic="दैनिक राशिफल 2026-12-05")
        self.assertEqual(t.count("ज्योतिषीय दावा नहीं"), 1)
        self.assertIn("#Shorts", t); self.assertIn("#राशिफल", t); self.assertNotIn("स्रोत", t)
        katha = {"title":"राम कथा भाग 2","short_title":"x","description":"कथा","sources":[{"name":"रामचरितमानस","url":"https://example.org"}]}
        t = independent.youtube_text("sanatan", katha, ["long"], series=True)
        self.assertNotIn("Short", t); self.assertIn("#रामकथा", t); self.assertIn("स्रोत", t)
        t = independent.youtube_text("sanatan", katha, ["short", "long"], series=True)
        self.assertIn("Short का शीर्षक", t); self.assertIn("Related video", t)
        room = {"title":"छोटा कमरा","short_title":"नया कमरा","description":"बदलाव","sources":[]}
        t = independent.youtube_text("makeover", room, ["short", "long"], topic="छोटा बेडरूम")
        self.assertIn("#नयारूप", t); self.assertIn("AI-निर्मित काल्पनिक डिजाइन", t); self.assertNotIn("स्रोत", t); self.assertIn("बेडरूम", t)

    def test_katha_teaser_reuses_episode(self):
        spec = {"number": 2}
        lines = [{"text":"कथा","image":f"@scene-{i}","mood":"normal"} for i in range(30)]
        voices = [(f"v{i}.wav", 12.0) for i in range(30)]
        with TemporaryDirectory() as d, patch.object(independent.independent_voice, "make_voices", return_value=[("close.wav", 4.0)]) as voice, \
                patch.object(independent, "make_scene") as scene, patch.object(independent, "run"), \
                patch.object(independent.quality, "finish_audio"), patch.object(independent.quality, "verify_video", side_effect=lambda p, w, h, t: {"duration_seconds": t}):
            r = independent.make_teaser(Path(d), Path(d), lines, voices, spec)
        self.assertTrue(45 <= r["duration_seconds"] <= 58)
        self.assertIn("भाग 002", voice.call_args.args[1][0]["text"])
        self.assertEqual({c.args[0].rsplit("/", 1)[-1] for c in scene.call_args_list}, {"scene-0.jpg", "scene-1.jpg", "scene-2.jpg", "scene-3.jpg"})
        self.assertTrue(all(c.args[4:6] == (1080, 1920) for c in scene.call_args_list))

    def test_makeover_voice_retry_then_sarvam(self):
        import makeover_voice as mv
        line = [{"text":"नया कमरा","mood":"normal"}]
        with TemporaryDirectory() as d, patch.object(mv, "synthesize", side_effect=ConnectionError("closed")), patch.object(mv.time, "sleep") as sleep, \
                patch.dict(os.environ, {"SARVAM_API_KEY":"x"}, clear=True), patch.object(mv.media, "make_voices", return_value=[("s.wav", 2.0)]) as sarvam:
            self.assertEqual(mv.make_voices(d, line), [("s.wav", 2.0)])
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [5, 10, 20])
        self.assertEqual(sarvam.call_args.kwargs["speaker"], "shubh")
        self.assertEqual(mv.LAST_PROVIDER, "sarvam-bulbul-v3-shubh")
        with TemporaryDirectory() as d, patch.object(mv, "synthesize", side_effect=ConnectionError("closed")), patch.object(mv.time, "sleep"), patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "MAKEOVER_VOICE_UNAVAILABLE"):
                mv.make_voices(d, line)

    def test_room_layout_and_voice_profiles(self):
        import independent_room as room
        import independent_voice as voice
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(640,360),"red").save(d/"room.jpg")
            room.compose(d/"room.jpg",d/"layout.jpg",1080,1920,room.PREVIEW[0],0,4)
            with Image.open(d/"layout.jpg") as im:
                self.assertEqual(im.size,(1080,1920))
                self.assertGreater(im.getpixel((100,500))[0],150)
                self.assertGreater(im.getpixel((980,500))[0],150)
            with self.assertRaises(ValueError):
                room.validate_layout([["बिस्तर",90,80,30,40]])
        self.assertEqual(voice.phrases("मेष राशि। आज धैर्य रखें।"),["मेष राशि।","आज धैर्य रखें।"])
        self.assertLess(voice.PROFILES["rashifal"][0],voice.PROFILES["sanatan"][0])
        self.assertGreaterEqual(voice.PROFILES["rashifal"][2],1.0)
    def test_real_pause_samples(self):
        import numpy as np
        import soundfile
        import independent_voice as voice
        from unittest.mock import Mock
        model=Mock()
        model.create.return_value=(np.full(2400,.2,dtype=np.float32),24000)
        with TemporaryDirectory() as d, patch.object(voice,"load_voice",return_value=model):
            files=voice.make_voices(d,[{"text":"मेष राशि। आज धैर्य रखें।","mood":"normal"}],profile="rashifal")
            samples,rate=soundfile.read(files[0][0])
            self.assertEqual(model.create.call_count,2)
            self.assertAlmostEqual(files[0][1],.2+.48+1.15,places=2)
            self.assertTrue(np.all(samples[-rate:]==0))
            self.assertEqual(model.create.call_args.kwargs["speed"],.81)
    def test_katha_order_and_daily_idempotency(self):
        from daily_katha import choose, ASSETS
        from katha_catalog import specification
        day="2026-12-04"
        def completed(n, series="ram", date="2026-12-03"):
            return {"tag_name":specification(series,n)["tag"],"draft":False,"body":"Edition-day: "+date,
                    "assets":[{"name":x,"state":"uploaded","size":1} for x in ASSETS]}
        self.assertEqual(choose("ram",[],day)["number"],1)
        self.assertEqual(choose("ram",[completed(1)],day)["number"],2)
        self.assertIsNone(choose("ram",[completed(1,date=day)],day))
        self.assertEqual(choose("krishna",[completed(1)],day)["number"],1)
        self.assertEqual(choose("ram",[{"tag_name":specification("ram",1)["tag"],"draft":True}],day)["number"],1)
        with self.assertRaises(ValueError): choose("ram",[completed(2)],day)
        with self.assertRaises(ValueError): choose("ram",[{"tag_name":specification("ram",1)["tag"],"draft":False}],day)
    def test_makeover_full_screen_pan(self):
        import numpy as np, subprocess
        from PIL import Image
        g = np.tile(np.linspace(0, 255, 512, dtype=np.uint8), (512, 1))
        with TemporaryDirectory() as d:
            d = Path(d)
            Image.fromarray(np.stack([g, g, g], -1)).save(d / "room.jpg")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "2", str(d / "v.wav")], check=True)
            def frame(path, t):
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", str(path), "-frames:v", "1", str(d / "f.png")], check=True)
                return np.asarray(Image.open(d / "f.png").convert("RGB")).astype(int)
            for i in (0, 1):
                independent.make_scene(d / "room.jpg", d / "v.wav", 2, d / f"s{i}.mp4", 270, 480, "", "makeover", i, None)
                a, b = frame(d / f"s{i}.mp4", 0.05), frame(d / f"s{i}.mp4", 1.9)
                self.assertEqual(a.shape, (480, 270, 3))
                # no padding bars: top and bottom rows are the picture, not the old 0x152b32 fill
                for row in (a[2], a[-3]):
                    self.assertGreater(np.abs(row - [0x15, 0x2b, 0x32]).sum(axis=1).mean(), 40)
                moved = b.mean() - a.mean()
                self.assertGreater(abs(moved), 40)
                self.assertEqual(moved > 0, i == 0)  # direction alternates scene to scene
        cap = independent.quality
        with TemporaryDirectory() as d:
            cap.write_captions(Path(d) / "c.ass", "पुरानी अलमारी थी, जिससे कमरा और भी तंग लगता था।", 6, 1080, 1920, "makeover")
            lines = [l.rsplit(",,", 1)[-1].strip() for l in (Path(d) / "c.ass").read_text(encoding="utf-8").splitlines() if l.startswith("Dialogue")]
        self.assertTrue(all(not l.startswith("जिससे") or l == lines[1] for l in lines))
        self.assertEqual(lines[0], "पुरानी अलमारी थी,")
        self.assertIn("pulled back", independent.BRANDS["makeover"][2])
        self.assertIn("never a frontal close-up", independent.BRANDS["makeover"][2])

    def test_katha_continues_from_previous_ending(self):
        from daily_katha import choose, previous_context, ASSETS
        from katha_catalog import specification
        prev = {"continuity": "Respectful traditional Indian devotional illustration, warm muted gold.",
                "long": [{"text": f"दृश्य {i} की कथा।"} for i in range(28)] + [{"text": "अगले भाग में राम नाम की महिमा समझेंगे।"}, {"text": "जय श्रीराम।"}]}
        rel = {"tag_name": specification("ram", 1)["tag"], "draft": False, "body": "Edition-day: 2026-12-05",
               "assets": [{"name": x, "state": "uploaded", "size": 1, "id": 7} for x in ASSETS]}
        spec = choose("ram", [rel], "2026-12-06")
        self.assertEqual(spec["number"], 2)
        spec = previous_context(spec, [rel], fetch=lambda a: json.dumps(prev, ensure_ascii=False))
        self.assertTrue(spec["previous_ending"].endswith("जय श्रीराम।"))
        self.assertIn("दृश्य 27", spec["previous_ending"])
        self.assertEqual(spec["previous_continuity"], prev["continuity"])
        # missing or broken previous script never blocks the next episode
        bare = previous_context(choose("ram", [rel], "2026-12-06"), [rel], fetch=lambda a: (_ for _ in ()).throw(OSError("net")))
        self.assertEqual(bare["number"], 2); self.assertNotIn("previous_ending", bare)
        self.assertNotIn("previous_ending", previous_context(specification("ram", 1), []))
        # prompt carries the ending; copied opening → one retry; anchor kept from part 1
        ending = "इसी मंगल भावना के साथ आज का पहला भाग यहीं समाप्त करते हैं और आगे बढ़ते हैं"
        spec2 = dict(specification("ram", 2), previous_ending=ending, previous_continuity=prev["continuity"])
        p = fixture(); p["short"] = []; p["continuity"] = "A different new art style for characters and settings in this episode."
        good = [{"text": " ".join(["कथा"] * 28), "image": "Illustration " + str(i // 3), "mood": "normal"} for i in range(30)]
        bad = [dict(good[0], text=ending + " " + " ".join(["कथा"] * 12))] + good[1:]
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake"}, clear=True), patch.object(independent.writer, "gemini",
                side_effect=[(json.dumps(dict(p, long=bad), ensure_ascii=False), [], "m"), (json.dumps(dict(p, long=good), ensure_ascii=False), [], "m")]) as ai:
            result = independent.plan("sanatan", spec2["topic"], "long", spec2)
        self.assertEqual(ai.call_count, 2)
        self.assertIn("CONTINUE FROM PREVIOUS EPISODE", ai.call_args_list[0].args[0])
        self.assertIn(ending, ai.call_args_list[0].args[0])
        self.assertEqual(result["continuity"], prev["continuity"])
        t = independent.youtube_text("sanatan", result, ["long"], series=True)
        self.assertIn("पिछला भाग: भाग 001 — मंगलाचरण और गुरु वंदना", t)
        self.assertIn("अगला भाग: भाग 003", t)

    def test_katha_long_plan(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=fixture()
        p["short"]=[]
        p["continuity"]="Temple manuscript and devotional storytelling"
        p["long"]=[{"text":" ".join(["कथा"]*28),"image":"Illustration "+str(i//3),"mood":"normal"} for i in range(30)]
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"}),patch.object(independent.writer,"gemini",return_value=(json.dumps(p),[],"mock")) as ai:
            result=independent.plan("sanatan",spec["topic"],"long",spec)
        self.assertEqual(result["episode"]["number"],1)
        self.assertEqual(result["title"],spec["topic"])
        self.assertIn("SERIAL EPISODE",ai.call_args.args[0])
        self.assertEqual(result["sources"][0]["url"],spec["source_url"])
        with TemporaryDirectory() as d,patch.object(independent,"plan",return_value=result),patch.object(independent.independent_voice,"make_voices",return_value=[("fake",1)]*30),patch.object(independent.ImageProviders,"make_images") as images:
            with self.assertRaisesRegex(ValueError,"outside 9–11 minutes"):
                independent.produce("sanatan",spec["topic"],Path(d)/"out","long",series_spec=spec)
            images.assert_not_called()
    def test_katha_bounded_length_retry(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=fixture()
        p["short"]=[]
        p["continuity"]="Temple manuscript and devotional storytelling"
        def response(words):
            return (json.dumps(dict(p,long=[{"text":" ".join(["कथा"]*words),"image":"Illustration "+str(i//3),"mood":"normal"} for i in range(30)])),[],"mock")
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",side_effect=[response(42),response(28)]) as ai:
            result=independent.plan("sanatan",spec["topic"],"long",spec)
            self.assertEqual(ai.call_count,2)
            self.assertIn("LENGTH CORRECTION",ai.call_args.args[0])
            self.assertEqual(sum(len(x["text"].split()) for x in result["long"]),840)
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",return_value=response(42)) as ai:
            with self.assertRaisesRegex(ValueError,"narration length outside bounds"):
                independent.plan("sanatan",spec["topic"],"long",spec)
            self.assertEqual(ai.call_count,2)
    def test_katha_continuity_retry(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=fixture()
        p["short"]=[]
        p["long"]=[{"text":" ".join(["कथा"]*28),"image":"Illustration "+str(i//3),"mood":"normal"} for i in range(30)]
        good=dict(p,continuity="Temple manuscript, consistent traditional Indian devotional illustration")
        def response(x):
            return (json.dumps(x),[],"mock")
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",side_effect=[response(dict(p,continuity={})),response(good)]) as ai:
            self.assertEqual(independent.plan("sanatan",spec["topic"],"long",spec)["continuity"],good["continuity"])
            self.assertEqual(ai.call_count,2)
        with patch.dict(os.environ,{"GEMINI_API_KEY":"fake"},clear=True),patch.object(independent.writer,"gemini",return_value=response(dict(p,continuity="x"*601))) as ai:
            with self.assertRaisesRegex(ValueError,"continuity anchor"):
                independent.plan("sanatan",spec["topic"],"long",spec)
            self.assertEqual(ai.call_count,2)
    def test_curated_ram_opening_and_timing(self):
        from katha_catalog import specification
        spec=specification("ram",1)
        p=independent.curated_ram_opening(spec)
        self.assertEqual(p["episode"],spec)
        self.assertEqual(p["script_origin"],"curated_original_retelling")
        self.assertTrue(1000 <= sum(len(x["text"].split()) for x in p["long"]) <= 1250)
        self.assertIsNone(independent.curated_ram_opening(specification("ram",2)))
        self.assertIsNone(independent.curated_ram_opening(specification("krishna",1)))
        with TemporaryDirectory() as d:
            d=Path(d)
            with patch.object(independent,"run") as run:
                voices,tempo=independent.fit_ram_narration([("fake",444.6)],d)
                self.assertEqual(tempo,1)
                run.assert_not_called()
            independent.run("-f","lavfi","-i","sine=frequency=440:sample_rate=8000:duration=550",d/"sample.wav")
            voices,tempo=independent.fit_ram_narration([(str(d/"sample.wav"),550)],d)
            self.assertTrue(.88 <= tempo <= 1.12)
            self.assertTrue(595 <= voices[0][1] <= 605)
    def test_both_brands(self):
        for channel in independent.BRANDS:
            with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(fixture()), [], "mock")) as ai:
                plan=independent.plan(channel,"test")
                self.assertEqual(len(plan["short"]),6)
                self.assertIn(independent.BRANDS[channel][0], ai.call_args.args[0])
                self.assertEqual(plan["sources"],[])
    def test_cache_isolation_and_corruption(self):
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            (d/"img").mkdir()
            (d/"voice").mkdir()
            (d/"img"/"bad.jpg").write_bytes(b"broken")
            (d/"voice"/"bad.wav").write_bytes(b"broken")
            Image.new("RGB",(32,32)).save(d/"img"/"good.jpg")
            independent.repair_media(d)
            self.assertFalse((d/"img"/"bad.jpg").exists())
            self.assertFalse((d/"voice"/"bad.wav").exists())
            self.assertTrue((d/"img"/"good.jpg").exists())
            self.assertNotEqual(independent.cache_identity("makeover","topic","short"),independent.cache_identity("sanatan","topic","short"))
            self.assertNotEqual(independent.cache_identity("makeover","topic","short"),independent.cache_identity("makeover","topic","both"))
    def test_image_provider_quota(self):
        from independent_providers import ImageProviders
        from independent import media
        with TemporaryDirectory() as d, patch.dict(os.environ, {"INDEPENDENT_HF_TOKEN":"mock"}):
            lines=[{"image":"one"},{"image":"two"}]
            with patch.object(media,"make_images",side_effect=RuntimeError("Cloudflare daily free picture limit is used up.")) as cf:
                router=ImageProviders(0)
                with self.assertRaisesRegex(RuntimeError,"IMAGE_QUOTA_PAUSED"):
                    router.make_images(d,lines,"")
                self.assertEqual(router.attempts,0)
                router=ImageProviders(1)
                with patch.object(router,"hf_image") as hf:
                    with self.assertRaisesRegex(RuntimeError,"IMAGE_QUOTA_PAUSED"):
                        router.make_images(d,lines,"")
                    self.assertEqual(hf.call_count,1)
                    self.assertEqual(cf.call_count,2)
            with patch.object(media,"make_images",side_effect=RuntimeError("Invalid credentials")):
                router=ImageProviders(1)
                with self.assertRaisesRegex(RuntimeError,"Invalid credentials"):
                    router.make_images(d,lines,"")
                self.assertEqual(router.attempts,0)
    def test_short_only(self):
        p=fixture()
        p["long"]=[]
        with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(p), [], "mock")) as ai:
            result=independent.plan("makeover","test","short")
            self.assertEqual(len(result["short"]),6)
            self.assertIn("Generate only the short",ai.call_args.args[0])
    def test_reject_image_reference(self):
        p=fixture()
        p["short"][0]["image"]="@../escape"
        with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(p), [], "mock")):
            with self.assertRaises(ValueError): independent.plan("makeover","test")
    def test_makeover_pan_reaches_both_edges(self):
        import subprocess
        from PIL import Image, ImageDraw
        with TemporaryDirectory() as d:
            d=Path(d)
            im=Image.new("RGB",(320,320),"white")
            draw=ImageDraw.Draw(im)
            draw.rectangle((0,0,30,319),fill="red")
            draw.rectangle((289,0,319,319),fill="blue")
            im.save(d/"room.png")
            independent.run("-f","lavfi","-i","sine=frequency=440:duration=2",d/"voice.wav")
            dst=d/"room.mp4"
            independent.make_scene(d/"room.png",d/"voice.wav",2,dst,180,320,channel="makeover")
            def frame(t):
                raw=subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",str(dst),"-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"])
                return Image.frombytes("RGB",(180,320),raw)
            # the whole room is seen during the scene: left wall at the start, right wall at the end
            left,right=frame(0).getpixel((3,160)),frame(1.95).getpixel((176,160))
            self.assertGreater(left[0],left[2]+80)
            self.assertGreater(right[2],right[0]+80)
    def test_real_ffmpeg_scene(self):
        import subprocess
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(320,240),"white").save(d/"test.jpg")
            independent.run("-f","lavfi","-i","sine=frequency=440:duration=1",d/"voice.wav")
            independent.make_scene(d/"test.jpg",d/"voice.wav",1,d/"video.mp4",320,240,"नया कमरा")
            independent.quality.finish_audio(d/"video.mp4",d/"final.mp4","makeover")
            self.assertEqual(independent.quality.verify_video(d/"final.mp4",320,240,1)["audio"],"aac")
            independent.quality.make_thumbnail(d/"test.jpg",d/"test.jpg",d/"thumb.jpg","makeover")
            self.assertTrue((d/"thumb.jpg").is_file())
            result=subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(d/"video.mp4")])
            self.assertEqual({s["codec_type"] for s in json.loads(result)["streams"]},{"audio","video"})

    def test_transitions_and_voice_gate(self):
        import subprocess
        from PIL import Image
        with TemporaryDirectory() as d:
            d=Path(d)
            Image.new("RGB",(320,240),"red").save(d/"old.jpg")
            Image.new("RGB",(320,240),"blue").save(d/"new.jpg")
            independent.run("-f","lavfi","-i","sine=frequency=440:duration=2",d/"voice.wav")
            for brand in independent.BRANDS:
                dst=d/(brand+".mp4")
                independent.make_scene(d/"new.jpg",d/"voice.wav",2,dst,320,240,"नया दृश्य",brand,1,d/"old.jpg")
                independent.quality.verify_video(dst,320,240,2)
                independent.quality.verify_narration(dst)
                def pixel(time):
                    raw=subprocess.check_output(["ffmpeg","-v","error","-ss",str(time),"-i",str(dst),"-frames:v","1","-vf","crop=2:2:0:0","-pix_fmt","rgb24","-f","rawvideo","-"])
                    return tuple(raw[:3])
                first,last=pixel(0),pixel(1.5)
                self.assertGreater(first[0],first[2])  # every studio now dissolves from the previous scene
                self.assertGreater(last[2],last[0])
            independent.run("-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","2",d/"silent.wav")
            with self.assertRaises(ValueError):
                independent.quality.verify_narration(d/"silent.wav")

if __name__=="__main__":
    unittest.main()
