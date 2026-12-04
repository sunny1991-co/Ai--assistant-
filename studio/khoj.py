"""Khoj ki Duniya studio.

  python studio/khoj.py script "पुराने फोन से सोना कैसे निकलता है"   → studio/topics/<slug>/script.md (for review)
  python studio/khoj.py make <slug> [short|long|both]                → studio/topics/<slug>/out/: short.mp4, long.mp4, thumbnail.jpg, youtube.txt
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scriptmd, writer, media  # noqa: E402

TOPICS = os.environ.get("KHOJ_TOPICS", os.path.join(HERE, "topics"))
CACHE = os.environ.get("KHOJ_CACHE", os.path.join(HERE, ".cache"))


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def summary(md):
    f = os.environ.get("GITHUB_STEP_SUMMARY")
    if f:
        open(f, "a", encoding="utf-8").write(md + "\n")


def cmd_script(topic):
    log("writing script:", topic)
    s = writer.write(topic)
    s["sources"] = writer.check_sources(s["sources"])
    slug = s["slug"]; n = 2
    while os.path.exists(os.path.join(TOPICS, slug)):
        slug = f"{s['slug']}-{n}"; n += 1
    d = os.path.join(TOPICS, slug); os.makedirs(d)
    for x in s["sources"]:
        if not x.pop("ok", True):
            x["name"] = "⚠ (लिंक नहीं खुला, जाँचें) " + x.get("name", "")
    md = scriptmd.dump(s)
    open(os.path.join(d, "script.md"), "w", encoding="utf-8").write(md)
    log(f"saved studio/topics/{slug}/script.md ({len(s['short'])} short lines, {len(s['long'])} long lines, writer: {s['writer']})")
    summary(f"## ✅ स्क्रिप्ट तैयार: `{slug}`\n\nलिखी: {s['writer']} · Short {len(s['short'])} लाइन · Long {len(s['long'])} लाइन\n\n"
            + "".join(f"- {n}\n" for n in s.get("notes", [])) + "\n"
            f"**आगे:** ऑटो मोड में Short और लंबी वीडियो अपने आप शुरू होंगी।\n\n"
            f"बदलना हो तो `studio/topics/{slug}/script.md` फ़ाइल GitHub पर ✏️ से बदलें।\n\n---\n\n" + md)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        open(out, "a").write(f"slug={slug}\n")
    return slug


def cmd_make(slug, which="both"):
    import render  # needs numpy + pillow; only loaded for videos
    d = os.path.join(TOPICS, slug)
    sp = os.path.join(d, "script.md")
    if not os.path.exists(sp):
        raise SystemExit(f"No script: studio/topics/{slug}/script.md")
    s = scriptmd.parse(open(sp, encoding="utf-8").read())
    out = os.path.join(d, "out"); os.makedirs(out, exist_ok=True)
    fmts = ["short", "long"] if which == "both" else [which]
    for fmt in fmts:
        if not s[fmt]:
            raise SystemExit(f"script.md has no {fmt.upper()} lines")
    for fmt in fmts:
        lines = s[fmt]
        log(f"{fmt}: {len(lines)} lines → pictures")
        media.make_images(d, lines, log)
        imgs = [media.image_file(d, line["image"]) for line in lines]
        for language in ("hi-IN", "en-IN"):
            narration = lines
            sources = s["sources"] if fmt == "long" else []
            title = s["title"]
            filename = f"{fmt}.mp4"
            if language == "en-IN":
                narration = [dict(line, **{k: media.english(line[k]) for k in ("text", "tag", "badge")
                                          if line.get(k)}) for line in lines]
                sources = [dict(source, name=media.english(source.get("name", ""))) for source in sources]
                title = media.english(title)
                filename = f"{fmt}-en.mp4"
            log(f"{fmt} {language}: voice")
            vf = media.make_voices(os.path.join(CACHE, "voice"), narration, log=log, language=language)
            dst = os.path.join(out, filename)
            total, _ = render.render(fmt, narration, vf, imgs, dst, CACHE, sources, title, log, language=language)
            log(f"{fmt} {language}: done {total:.0f} s → {dst}")
    # Use a picture from a format rendered in this run.
    src = s[fmts[-1]]
    scene = str(s.get("thumbnail_scene", "")).strip()
    index = int(scene) - 1 if scene.isdecimal() and len(scene) <= 4 else -1
    pick = src[index] if "long" in fmts and 0 <= index < len(src) else src[0]
    render.thumbnail(media.image_file(d, pick["image"]), s.get("thumbnail_text") or s["title"] or s["topic"], os.path.join(out, "thumbnail.jpg"), CACHE)
    srcs = "\n".join(f"• {x['name']} {x['url']}".strip() for x in s["sources"])
    short_title = s.get("short_title") or s["title"] or s["topic"]
    yt = (f"शीर्षक: {s['title']}\n\nविवरण:\n{s['description']}\n\nजानकारी के स्रोत:\n{srcs}\n\n#खोजकीदुनिया #KhojKiDuniya\n\n"
          f"टैग: {', '.join(s['tags'])}\n\nShort का शीर्षक: {short_title[:80]} #Shorts\n")
    if which == "both":
        yt += "\nअपलोड के बाद: Short की Related video में इसी विषय की लंबी वीडियो चुनें।\n"
    open(os.path.join(out, "youtube.txt"), "w", encoding="utf-8").write(yt)
    log("all done:", out)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("script", "make"):
        print(__doc__); sys.exit(1)
    try:
        if sys.argv[1] == "script":
            cmd_script(" ".join(sys.argv[2:]))
        else:
            cmd_make(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "both")
    except RuntimeError as e:
        summary(f"## ❌ रुक गया\n\n{e}")
        print("ERROR:", e); sys.exit(2)
