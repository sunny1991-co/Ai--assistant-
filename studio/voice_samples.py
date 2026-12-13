"""Voice samples for the festival videos (owner: "ai voice kahi na lage, ek dum pandit ji jaise").
The same short Mahashivratri passage in each available voice, dry and with the mandir acoustics, so the
owner can listen and choose. Nothing here changes the voice the videos use.
Output: NN-name.mp3 files and samples.txt (which file is which, and which voices were not available)."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import bhakti_voice

TEXT = [
    "भक्तों, क्या आप जानते हैं, महाशिवरात्रि की रात को इतना विशेष क्यों माना जाता है?",
    "देखिए, फाल्गुन मास की कृष्ण चतुर्दशी की यह रात, भगवान शिव और माता पार्वती के मिलन की रात मानी जाती है।",
    "इस दिन सच्चे मन से शिवलिंग पर जल और बेलपत्र अर्पित कीजिए, और ॐ नमः शिवाय का जप कीजिए।",
    "ध्यान दीजिए, व्रत अपनी सेहत के अनुसार ही रखें। हर हर महादेव!",
]


def _mp3(wav, dst):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav), "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "128k", str(dst)], check=True)


def _join(parts, dst, gap=0.6):
    """The lines one after another with a short breath between them."""
    lst = Path(dst).with_suffix(".txt")
    silence = Path(dst).with_name("gap.wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    f"anullsrc=r=48000:cl=mono", "-t", str(gap), str(silence)], check=True)
    norm = []
    for i, p in enumerate(parts):
        n = Path(dst).with_name(f"{Path(dst).stem}-{i}.wav")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(p), "-ar", "48000", "-ac", "1",
                        str(n)], check=True)
        norm += [n, silence]
    lst.write_text("".join(f"file '{x.resolve()}'\n" for x in norm), encoding="utf-8")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:a", "pcm_s16le", str(dst)], check=True)
    return dst


def edge(work, tag):
    parts = []
    for i, t in enumerate(TEXT):
        mp3 = work / f"{tag}-{i}.mp3"
        bhakti_voice.edge_raw(t, "man", mp3)
        parts.append(mp3)
    return _join(parts, work / f"{tag}.wav")


def gemini(work, tag, voice):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY नहीं है")
    text = " ".join(TEXT)          # one call: the model keeps one natural flow across the lines
    dst = work / f"{tag}.wav"
    bhakti_voice.gemini_line(text, "man", dst, key, style=bhakti_voice.PANDIT_STYLE, voice=voice)
    return dst


def sarvam(work, tag, speaker):
    import media
    lines = [{"text": t, "mood": "normal"} for t in TEXT]
    out = media.make_voices(str(work / tag), lines, speaker=speaker, log=lambda *a: print(*a, file=sys.stderr, flush=True))
    return _join([p for p, _ in out], work / f"{tag}.wav")


OPTIONS = [
    ("A", "माइक्रोसॉफ्ट मधुर (अभी वाली आवाज़)", lambda w, t: edge(w, t)),
    ("B", "गूगल Gemini — Charon, पंडित जी शैली", lambda w, t: gemini(w, t, "Charon")),
    ("C", "गूगल Gemini — Algenib (गहरी, भारी), पंडित जी शैली", lambda w, t: gemini(w, t, "Algenib")),
    ("D", "गूगल Gemini — Sadaltager (ज्ञानी, ठहरी हुई), पंडित जी शैली", lambda w, t: gemini(w, t, "Sadaltager")),
    ("E", "सर्वम Bulbul — Shubh", lambda w, t: sarvam(w, t, "shubh")),
]


def main(out):
    out = Path(out)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    # file names stay ASCII (GitHub release assets reject Devanagari names)
    notes = ["आवाज़ के नमूने — एक ही पाठ, हर आवाज़ में दो रूप:",
             "  X-saada.mp3  = सादा: जैसी आवाज़ आती है",
             "  X-mandir.mp3 = मंदिर: हल्की गर्माहट और कमरे जैसी गूँज (मंदिर में प्रवचन जैसा)", ""]
    made = 0
    for letter, label, make in OPTIONS:
        try:
            wav = make(work, letter)
            _mp3(wav, out / f"{letter}-saada.mp3")
            _mp3(bhakti_voice.mandir(wav, work / f"{letter}-mandir.wav"), out / f"{letter}-mandir.mp3")
            notes.append(f"{letter}: {label}")
            made += 1
        except Exception as exc:  # noqa: BLE001 - one voice missing must not stop the others
            notes.append(f"{letter}: {label} — नहीं बन सकी ({type(exc).__name__}: {str(exc)[:80]})")
            print(f"{letter} failed: {exc}", file=sys.stderr, flush=True)
    notes += ["", "पसंद की आवाज़ का अक्षर (और सादा/मंदिर) बताइए; फिर वही पर्व की वीडियो में लगेगी।"]
    (out / "samples.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print("\n".join(notes))
    if not made:
        raise SystemExit("कोई भी आवाज़ नहीं बन सकी")


def rashifal_sample(out, day):
    """Owner: "bolne ka style logon ko attract kare" + "per day new tasveer" — only a ~20 s sample, never a video:
    the day's opening, one sign from today's ख़ास लिस्ट and the close, in the Pandit voice with each line's own
    delivery, plus that day's new pictures for the listed signs (at most three Cloudflare pictures)."""
    import shutil
    import panchang
    import rashifal
    import rashifal_art
    out = Path(out)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    p = panchang.compute(day)
    hook = rashifal.hook_line(p)[0]
    close, best = rashifal.close_line(p)
    sign = best[0]
    h = p["houses"][sign]
    ex = rashifal.example()["rashi"][sign]               # stand-in reading (the video's comes from the writer)
    from datetime import date
    upay = rashifal.upay_for(sign, date.fromisoformat(day))
    parts = rashifal.SIGN_WAYS[0](sign, rashifal.sky_short(sign, h), ex["khas"], ex["bache"], upay)
    parts[0] = rashifal.MARKS[rashifal.turn(p, len(rashifal.MARKS), rashifal.SIGNS.index(sign))].format(
        sign=sign, sky=rashifal.sky_short(sign, h))
    label = rashifal.balance(h, p["moon_sign"])[0]
    lines = [dict(kind="hook", text=rashifal.say(hook)), dict(kind="sign", balance=label, text=rashifal.say(" ".join(parts))),
             dict(kind="end", text=rashifal.say(close))]
    for l in lines:
        l.update(mood="normal", say_as=rashifal.say_as(l))
    voices = bhakti_voice.make_voices(str(work / "voice"), lines, profile="pandit-rashifal")
    wav = _join([v for v, _ in voices], work / "rashifal.wav", gap=0.35)
    _mp3(wav, out / "rashifal-sample.mp3")
    art, new = rashifal_art.daily(work, day, signs=best[:3])
    for k, s in enumerate(best[:3], 1):
        if art.get(s):
            shutil.copy(art[s], out / f"rashifal-art-{k}.jpg")
    notes = [f"राशिफल नमूना ({day}) — आवाज़: {bhakti_voice.LAST_PROVIDER}", ""] + \
            [f"{l['say_as']} ({sec:.1f} s): {l['text']}" for l, (_, sec) in zip(lines, voices)] + \
            ["", f"नई तस्वीरें: {new} ({', '.join(best[:3])})", "राशि की पंक्ति का 'ख़ास/बचें' उदाहरण से लिया है; वीडियो में रोज़ का लिखा आएगा।"]
    (out / "samples.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print("\n".join(notes))


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[2] == "--rashifal":
        rashifal_sample(sys.argv[1], sys.argv[3])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "voice-samples")
