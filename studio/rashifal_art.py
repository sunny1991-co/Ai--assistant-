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

# Owner: "per day new tasveer bane" — every day a new picture for each sign: the same recognisable subject, in a
# different setting and light each day (a sign never gets yesterday's setting). Made with the free Cloudflare
# pictures; if they are out or fail, that sign uses the owner-approved picture, so the video is never held up.
SETTINGS = ("at golden sunrise above snowy Himalayan peaks", "beside a still lotus pond with floating diyas at dusk",
            "in the courtyard of an ancient carved stone temple lit by lamps", "inside a swirling violet and blue cosmic nebula",
            "above a calm ocean under a huge full moon", "in a field of glowing marigold flowers in warm evening light",
            "among soft clouds at dawn with a large glowing mandala halo behind", "on a riverbank ghat at twilight with "
            "hundreds of tiny lamps reflected in the water")

def daily_prompt(sign, day):
    from datetime import date
    n = date.fromisoformat(day).toordinal() if isinstance(day, str) else day.toordinal()
    return SUBJECT[sign] + ", " + SETTINGS[(n + 3 * SIGNS.index(sign)) % len(SETTINGS)]

def daily(work, day, log=print, signs=SIGNS):
    """{sign: picture path} for this day, and how many are new. New pictures are cached in work/art."""
    folder = Path(work) / "art"
    lines = [{"image": daily_prompt(s, day), "sign": s} for s in signs]
    try:
        media.make_images(str(folder), lines, log, style=STYLE)
    except Exception as exc:          # the limit, a network error: keep whatever was made, the rest use the approved art
        log(f"New sign pictures stopped ({exc}); the rest use the approved pictures")
    out, new = {}, 0
    for l in lines:
        f = Path(media.image_file(str(folder), l["image"]))
        if f.exists() and f.stat().st_size > 10_000:
            out[l["sign"]], new = f, new + 1
        else:
            out[l["sign"]] = asset(l["sign"])
    return out, new

# Real motion for each sign's picture on the free GPU (owner: "ab free GPU hai, uske hisaab se banao")
MOTION = {
    "मेष": "the golden ram slowly raises its head and breathes, its horns catching the light",
    "वृषभ": "the golden bull slowly turns its head and breathes calmly, dust of light rising around its hooves",
    "मिथुन": "the two divine figures slowly turn toward each other and smile, robes moving softly",
    "कर्क": "the golden crab slowly lifts its claws, moonlight shimmering over its shell",
    "सिंह": "the majestic lion slowly lifts its head, its glowing mane moving in the wind",
    "कन्या": "the maiden gently lifts the sheaf of wheat, her golden robes moving softly in the breeze",
    "तुला": "the golden scales gently sway and settle into perfect balance, light glinting on them",
    "वृश्चिक": "the golden scorpion slowly raises its tail, light shimmering along its body",
    "धनु": "the divine archer slowly draws the glowing bow, the string tightening, the arrow glowing",
    "मकर": "the golden makara slowly turns its head and its tail moves gracefully like in water",
    "कुंभ": "the stream of glowing water keeps pouring from the golden kalash, ripples of light spreading",
    "मीन": "the two golden fish slowly swim around each other in a circle, light ripples behind them",
}
CAMERA = "Divine light rays shimmer and golden particles drift, very slow gentle camera push in. Natural smooth motion, stable shapes."

def clip_jobs(art, order):
    """[(name, picture bytes, prompt)] for the free GPU pool, most important signs first."""
    return [(f"rashi-{SIGNS.index(s) + 1:02d}", Path(art[s]).read_bytes(), MOTION[s] + ". " + CAMERA)
            for s in order if art.get(s)]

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
