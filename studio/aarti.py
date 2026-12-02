"""Make one original Hindi devotional song and temple-scene video."""
import base64
import math
import os
from pathlib import Path
import subprocess
import sys

import media


def aarti_song(deity, key):
    prompt = f"""Compose original Hindi aarti lyrics for {deity} in Devanagari and perform the complete aarti.
Use a memorable mukhda and three distinct antaras, return to the mukhda between them, and close with a final refrain and resolving bell.
Sing with a warm Indian lead and gentle answering congregation. Harmonium, manjira, dholak and subtle temple ambience under intelligible vocals.
Create a natural temple worship atmosphere, around three minutes. Provide the sung lyrics as text as well as the finished musical recording."""
    response = media._post("https://generativelanguage.googleapis.com/v1beta/interactions",
                           {"model": "lyria-3.5", "input": prompt},
                           {"x-goog-api-key": key, "Api-Revision": "2026-05-20",
                            "Content-Type": "application/json"}, timeout=600)
    blocks = [block for step in response.get("steps", []) if step.get("type") == "model_output"
              for block in step.get("content", [])]
    audio = next((b["data"] for b in blocks if b.get("type") == "audio" and b.get("data")), None)
    if not audio:
        raise RuntimeError("Gemini se gaayan ki audio nahi mili.")
    return base64.b64decode(audio, validate=True), "\n".join(b["text"] for b in blocks if b.get("type") == "text")


def video(out, pictures, song):
    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", str(song)], text=True))
    if not math.isfinite(duration) or duration <= 0:
        raise RuntimeError("Aarti audio ki duration nahi mili.")
    fps = 24
    frames = math.ceil(duration * fps / len(pictures))
    for i, picture in enumerate(pictures):
        vf = (f"scale=1440:810:force_original_aspect_ratio=increase,crop=1440:810,"
              f"zoompan=z='1+0.08*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
              f"d={frames}:s=1280x720:fps={fps},format=yuv420p")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-vf", vf, "-frames:v", str(frames),
                        "-c:v", "libx264", "-preset", "veryfast", str(out / f"scene{i}.mp4")], check=True)
    (out / "scenes.txt").write_text("".join(f"file 'scene{i}.mp4'\n" for i in range(len(pictures))))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "1", "-i", str(out / "scenes.txt"),
                    "-i", str(song), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-shortest", "-movflags", "+faststart", str(out / "aarti.mp4")], check=True)


def main(deity):
    deity = deity.strip()
    if not 1 <= len(deity) <= 120:
        raise ValueError("Devta ka naam 1–120 akshar mein likho.")
    if not all(os.getenv(k) for k in ("GEMINI_API_KEY", "CF_ACCOUNT_ID", "CF_API_TOKEN")):
        raise RuntimeError("Khoj ki Chaabiyan mein Gemini aur Cloudflare access jodein.")
    out = Path("aarti-out")
    out.mkdir(exist_ok=True)
    views = ["wide view of the decorated shrine at dusk", "close view of a brass diya and marigolds before the altar",
             "worshipper circling a lit brass thali before the idol", "devotees singing together facing the shrine",
             "hands playing manjira, shrine visible beyond", "final darshan of the flower-decorated idol in lamplight"]
    lines = [{"image": f"Devotional aarti for {deity} in an Indian temple: {view}."} for view in views]
    media.make_images(str(out), lines, style="Photorealistic devotional temple scene, warm natural light, respectful iconography, wide shot, no lettering. ")
    audio, lyrics = aarti_song(deity, os.environ["GEMINI_API_KEY"])
    song = out / "singing.audio"
    song.write_bytes(audio)
    if lyrics.strip():
        (out / "bol.txt").write_text(lyrics, encoding="utf-8")
    video(out, [media.image_file(str(out), line["image"]) for line in lines], song)


if __name__ == "__main__":
    main(sys.argv[1])
