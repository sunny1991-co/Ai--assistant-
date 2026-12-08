"""One-time sign artwork for the Rashifal Short (owner: "AI chitra + 3D graha"): two Cloudflare FLUX candidates
per sign; the owner picks one, and the pick is kept in studio/assets/rashifal/ and reused every day."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

import media

SIGNS = "मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
STYLE = ("premium devotional cinematic artwork, photorealistic, majestic, glowing gold, divine light rays, "
         "deep cosmic sky with nebula and stars, soft golden mist and light particles, subject centered, "
         "symmetrical composition, dark edges, no text, no letters, no words, no logos, no watermark, ")
SUBJECT = {
    "मेष": "a powerful majestic golden ram made of glowing gold, with a fiery red planet Mars behind it",
    "वृषभ": "a huge majestic golden bull made of glowing gold, with the shining pale golden planet Venus behind it",
    "मिथुन": "two graceful divine golden human figures standing side by side, robed, with the small grey planet Mercury behind them",
    "कर्क": "a glowing golden crab shining with silver moonlight, with a large full Moon behind it",
    "सिंह": "a majestic golden lion with a radiant mane, with a blazing radiant Sun behind it",
    "कन्या": "a graceful divine maiden in golden robes holding a sheaf of wheat, with the planet Mercury behind her",
    "तुला": "golden balance scales of justice glowing with divine light, with the planet Venus behind them",
    "वृश्चिक": "a glowing golden scorpion with a raised tail, with the red planet Mars behind it",
    "धनु": "a divine golden archer drawing a glowing bow toward the sky, with the banded planet Jupiter behind",
    "मकर": "a traditional Indian makara, a mythical sea creature with a crocodile head and fish tail, made of gold, "
            "with the ringed planet Saturn behind it",
    "कुंभ": "a sacred golden kalash pot pouring a stream of glowing water, with the ringed planet Saturn behind it",
    "मीन": "two glowing golden fish swimming in a circle, with the banded planet Jupiter behind them",
}
VARIANT = ("", "seen from a slightly low angle, dramatic rim light, ")
ASSETS = Path(__file__).with_name("assets") / "rashifal"

def asset(sign):
    """The chosen artwork for a sign, or None while the owner has not picked one yet."""
    path = ASSETS / f"{SIGNS.index(sign) + 1:02d}.jpg"
    return path if path.exists() else None

def candidates(out):
    out = Path(out)
    lines = [{"image": VARIANT[v] + SUBJECT[s], "sign": s, "v": v} for s in SIGNS for v in range(2)]
    media.make_images(str(out), lines, style=STYLE)
    for l in lines:
        src = Path(media.image_file(str(out), l["image"]))
        src.replace(out / f"{SIGNS.index(l['sign']) + 1:02d}-{l['v'] + 1}.jpg")
    return out

def contact_sheet(out):
    out = Path(out)
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", 34)
    sheet = Image.new("RGB", (4 * 2 * 300, 3 * 350), "#0b0b1a")
    d = ImageDraw.Draw(sheet)
    for i, s in enumerate(SIGNS):
        for v in range(2):
            with Image.open(out / f"{i + 1:02d}-{v + 1}.jpg") as im:
                x, y = ((i % 4) * 2 + v) * 300, (i // 4) * 350
                sheet.paste(im.convert("RGB").resize((290, 290)), (x + 5, y + 5))
                d.text((x + 150, y + 320), f"{s} {v + 1}", font=font, fill="#ffe3a3", anchor="mm")
    sheet.save(out / "00-sab-rashiyan.jpg", quality=90)

if __name__ == "__main__":
    contact_sheet(candidates(sys.argv[1]))
