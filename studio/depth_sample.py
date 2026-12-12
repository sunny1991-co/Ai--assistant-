"""The 15-second depth-camera check (owner: "depth wale camera se shuru karo"): one Rashifal sign scene (8 s,
vertical, the real sign pipeline) and one story-style shot sequence (7 s, 16:9, cinematic grade and bars).
Only what the check needs: no voice, no AI writing, at most one new picture (Cloudflare) for the story shot."""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

import depth_camera
import media
import rashifal
import rashifal_3d
import rashifal_art

STORY = ("cinematic film still, an old village priest in a simple white dhoti lighting a clay diya on the steps of a "
         "small stone temple at dusk, banyan tree and village houses behind, warm golden hour light, 35mm lens, "
         "shallow depth of field, photorealistic, modest, no text")
CINEMA = "photorealistic cinematic film still, natural skin, film lighting, highly detailed, no text, no letters, "


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    note = {"depth_model": depth_camera.available()}
    silent = out / "silent.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "9",
                    str(silent)], check=True)
    sign = "सिंह"
    i = rashifal.SIGNS.index(sign)
    rashifal_3d.set_day("2026-12-14")
    c1, c2 = rashifal.COLORS[sign]
    overlay = Image.new("RGBA", (rashifal_3d.W, rashifal_3d.H))
    rashifal_3d.sign_segment(rashifal_art.asset(sign), c1, c2, "सूर्य", overlay, silent, 8.0, out / "rashi.mp4", index=i)
    pic = None
    try:
        media.make_images(str(out / "pic"), [{"image": STORY}], style=CINEMA)
        pic = media.image_file(str(out / "pic"), STORY)
        note["story_picture"] = "new (Cloudflare)"
    except Exception as exc:  # noqa: BLE001
        note["story_picture"] = f"sign picture ({exc})"[:160]
        pic = rashifal_art.asset(sign)
    Image.open(pic).convert("RGB").save(out / "story-picture.jpg", quality=92)
    if note["depth_model"]:
        d = depth_camera.depth(Image.open(pic))
        Image.fromarray((d * 255).astype("uint8")).save(out / "story-depth.jpg")
    depth_camera.sample(pic, out / "story.mp4", size=(1920, 1080), seconds=7.0)
    (out / "notes.json").write_text(json.dumps(note, ensure_ascii=False, indent=1))
    print(json.dumps(note, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
