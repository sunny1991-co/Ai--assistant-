import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import independent

def fixture():
    def scenes(n, words):
        return [{"text": " ".join(["कथा"] * words), "image": "Room or temple scene " + str(i), "mood": "normal"} for i in range(n)]
    return {"title":"परीक्षण", "short_title":"कथा", "description":"परीक्षण", "short":scenes(6,15), "long":scenes(30,24)}

class StudioTests(unittest.TestCase):
    def test_both_brands(self):
        for channel in independent.BRANDS:
            with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(fixture()), [], "mock")) as ai:
                plan=independent.plan(channel,"test")
                self.assertEqual(len(plan["short"]),6)
                self.assertIn(independent.BRANDS[channel][0], ai.call_args.args[0])
                self.assertEqual(plan["sources"],[])
    def test_reject_image_reference(self):
        p=fixture()
        p["short"][0]["image"]="@../escape"
        with patch.dict(os.environ, {"GEMINI_API_KEY":"fake"}), patch.object(independent.writer,"gemini",return_value=(json.dumps(p), [], "mock")):
            with self.assertRaises(ValueError): independent.plan("makeover","test")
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

if __name__=="__main__":
    unittest.main()
