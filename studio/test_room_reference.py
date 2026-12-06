"""Offline tests: no API calls or secrets."""
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import room_reference as rr

class RoomReferenceTest(unittest.TestCase):
    def test_chain_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            lines = [{"image": "stage " + str(i)} for i in range(6)]
            calls = []
            def fake(prompt, refs, destination):
                calls.append(list(refs))
                Image.new("RGB", rr.SIZE, "tan").save(destination)
            with patch.object(rr, "generate", fake):
                rr.make_images(work, lines, "")
                self.assertEqual([len(x) for x in calls], [0,1,2,2,2,2])
                self.assertEqual(calls[2][1], calls[1][0])
                rr.make_images(work, lines, "")
                self.assertEqual(len(calls), 6)
                calls[3][0].unlink()
                rr.make_images(work, lines, "")
                self.assertEqual(len(calls), 10)
            data = rr.multipart("paint", calls[1], "test")
            self.assertIn(b'name="input_image_0"', data)
            with Image.open(io.BytesIO(rr.reference_bytes(calls[1][0]))) as im:
                self.assertLess(max(im.size), 512)

    def test_fixed_frame_mp4(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            im = Image.new("RGB",(320,320),"white")
            im.paste("red",(0,0,30,320))
            im.paste("blue",(290,0,320,320))
            im.save(p/"room.png")
            def run(*args):
                subprocess.run(["ffmpeg","-v","error","-y",*map(str,args)],check=True)
            run("-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","1",p/"audio.wav")
            rr.render_scene(p/"room.png",p/"audio.wav",1,p/"room.mp4",180,320,None,run)
            for t in ("0.05","0.85"):
                raw = subprocess.check_output(["ffmpeg","-v","error","-ss",t,"-i",str(p/"room.mp4"),"-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"])
                frame = Image.frombytes("RGB",(180,320),raw)
                left,right=frame.getpixel((3,160)),frame.getpixel((176,160))
                self.assertGreater(left[0],left[2]+80)
                self.assertGreater(right[2],right[0]+80)

if __name__ == "__main__":
    unittest.main()
