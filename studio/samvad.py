"""Samvad (संवाद): two holy characters speaking to each other in one realistic, moving Short — each with their own
voice (Microsoft Madhur deep for Mahadev, Swara for Mata Parvati, Madhur for the narrator), a name pill while
they speak, film-style shots (medium shots from a little distance, over the shoulder, wide) so no lip-sync is needed.

The events are fixed here, from a well-known prasang; the spoken words are a simple भाव-रूप (no shlok or
chaupai is quoted), and the video says so. Nothing is uploaded."""
import argparse
import json
from pathlib import Path

import kahani
import paurani

SAMVAD = {
    "shiv-parvati": dict(
        title="शिव-पार्वती संवाद",
        note="भाव-रूप, श्रीरामचरितमानस (बालकाण्ड) के प्रसंग से प्रेरित",
        look=("Lord Shiva: serene, powerful Indian ascetic god, long matted dark hair tied high with a crescent moon "
              "and a thin stream of the Ganga, vertical third-eye mark, ash-smeared skin with a soft blue tint, "
              "rudraksha beads, a calm cobra around his neck, tiger-skin cloth, trishul with a damru beside him. "
              "Goddess Parvati: graceful Indian goddess with a gentle radiant face, red silk saree with gold border, "
              "traditional gold jewellery, red bindi. Setting: snowy peaks of Mount Kailash, soft golden light"),
        effect="snow",
        lines=[
            dict(kind="hook", who="narrator", text="कैलाश पर्वत पर, माँ पार्वती ने महादेव से कौन-सा प्रश्न पूछा?", scene=0,
                 image="Wide shot: Lord Shiva sitting in meditation on a rock among snowy Kailash peaks, Goddess Parvati "
                       "approaching gently from the side", camera="in"),
            dict(kind="scene", who="narrator", text="बर्फ़ से ढके कैलाश पर महादेव ध्यान में बैठे थे। तभी धीरे-धीरे माँ पार्वती उनके पास आईं।",
                 scene=0),
            dict(kind="scene", who="woman", speaker="माँ पार्वती", speaker_color=(150, 20, 40),
                 text="हे नाथ, मेरे मन में एक प्रश्न है। कृपा करके मुझे श्रीराम की कथा सुनाइए।", scene=1,
                 image="Medium shot of Goddess Parvati with folded hands, looking up respectfully towards Lord Shiva, "
                       "seen over Shiva's shoulder, snowy peaks softly blurred behind", camera="left"),
            dict(kind="scene", who="deep", speaker="महादेव", speaker_color=(30, 60, 120),
                 text="देवी, तुम्हारा यह प्रश्न सुनकर मेरा मन प्रसन्न हो गया। आओ, बैठो, मैं तुम्हें श्रीराम की कथा सुनाता हूँ।",
                 scene=2, image="Medium shot of Lord Shiva, eyes gently open, a soft smile, one hand raised in blessing, "
                                "seen from the side, Kailash peaks and golden light behind", camera="in"),
            dict(kind="scene", who="woman", speaker="माँ पार्वती", speaker_color=(150, 20, 40),
                 text="प्रभु, मैं पूरे मन से सुनूँगी।", scene=3,
                 image="Goddess Parvati sitting beside Lord Shiva on a rock, listening with devotion, seen from behind "
                       "her shoulder, Shiva speaking calmly, snow falling", camera="right"),
            dict(kind="next", who="narrator", text="और फिर कैलाश पर गूँजने लगी, श्रीराम की पावन कथा। ऐसी और कथाओं के लिए चैनल सब्सक्राइब करें।",
                 scene=4, image="Wide cinematic shot: Lord Shiva and Goddess Parvati seated together on Kailash, divine "
                                "golden light around them, snowy peaks, a calm sky at dawn", camera="out"),
        ]),
}

# Owner: "free wala setup jo sabhi logo ko pasand aaye" — free AI pictures look most beautiful as devotional
# paintings (photo-real holy faces look artificial), and one warm storyteller voice sounds more natural than
# pitch-changed character voices. The characters' words are told by the storyteller ("महादेव बोले — …").
PAINTING = kahani.PAINTING
SAMVAD["shiv-parvati-chitra"] = dict(
    title="शिव-पार्वती संवाद",
    note="भाव-रूप, श्रीरामचरितमानस (बालकाण्ड) के प्रसंग से प्रेरित",
    style=PAINTING, voice_profile="pandit-short",
    look=("Lord Shiva: serene Indian ascetic god with a soft blue complexion, long matted hair tied high with a "
          "crescent moon, rudraksha beads, a calm cobra at his neck, a saffron shawl draped over both shoulders and "
          "a tiger-skin cloth, trishul beside him. Goddess Parvati: graceful goddess in a red silk saree with gold "
          "border covering her shoulders, gold jewellery, red bindi. Setting: snowy Mount Kailash at golden dawn"),
    effect="snow",
    lines=[
        dict(kind="hook", who="narrator", text="कैलाश पर माँ पार्वती ने महादेव से क्या माँगा?", scene=0,
             image="Wide view: Lord Shiva meditating on a rock among snowy Kailash peaks at dawn, Goddess Parvati "
                   "walking gently towards him from a distance", camera="in"),
        dict(kind="scene", who="narrator", scene=1, camera="left",
             text="बर्फ़ीले कैलाश पर महादेव ध्यान में थे। माँ पार्वती ने हाथ जोड़े, और बोलीं… नाथ, मुझे श्रीराम की कथा सुनाइए।",
             image="Goddess Parvati standing with folded hands, full figure, looking respectfully towards Lord Shiva "
                   "who sits a few steps away on a rock, snowy peaks behind"),
        dict(kind="scene", who="narrator", scene=2, camera="in",
             text="महादेव धीरे से मुस्कुराए… और बोले, देवी, आओ बैठो। आज मैं तुम्हें राम-कथा सुनाता हूँ।",
             image="Lord Shiva seated on a rock, eyes gently open, a soft smile, right hand raised in blessing, full "
                   "figure, golden light behind the Kailash peaks"),
        dict(kind="next", who="narrator", scene=3, camera="out",
             text="और कैलाश पर गूँजने लगी, श्रीराम की पावन कथा।",
             image="Lord Shiva and Goddess Parvati seated side by side on Kailash, both full figures, a divine golden "
                   "glow around them, snow falling softly, calm dawn sky"),
    ])


def plan(key):
    spec = SAMVAD[key]
    images = {x["scene"]: x["image"] for x in spec["lines"] if "image" in x}
    lines = []
    for x in spec["lines"]:
        y = dict(x)
        y.update(image=f"{spec['look']}. {images[x['scene']]}. {kahani.FRAME}",
                 effect=spec["effect"], camera=next(z["camera"] for z in spec["lines"] if z["scene"] == x["scene"] and "camera" in z),
                 impact=False, mood="normal")
        lines.append(y)
    hook = spec["lines"][0]["text"]
    p = dict(title=spec["title"], note=spec["note"], badge=spec["title"], next_text="ऐसी और कथाएँ — चैनल सब्सक्राइब करें",
             continuity=spec["look"], katha=None, samvad=key,
             parts=[dict(title=spec["title"], hook=hook, cliff=lines[-1]["text"], scenes=[])])
    return p, lines


def produce(key, out, work=None, voice=None, images=None, sample=False):
    import independent_quality as quality
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(work or out / "work")
    work.mkdir(parents=True, exist_ok=True)
    p, lines = plan(key)
    if sample:          # owner: a sample is only 15 s — the first two lines, two pictures, nothing more
        lines = lines[:2]
    import media
    if images is None:
        style = SAMVAD[key].get("style", paurani.STYLE)
        images = lambda ls: media.make_images(str(work), ls, style=style)   # noqa: E731
    firsts = {}
    for x in lines:
        firsts.setdefault(x["scene"], x)
    images(list(firsts.values()))
    if voice is None:
        import bhakti_voice
        profile = SAMVAD[key].get("voice_profile", "katha")
        voice = lambda ls: bhakti_voice.make_voices(str(work / "voice"), ls, profile=profile)   # noqa: E731
    voices = voice([{"text": x["text"], "mood": "normal", "who": x["who"]} for x in lines])
    pics = {k: media.image_file(str(work), x["image"]) for k, x in firsts.items()}
    raw = work / "samvad-raw.mp4"
    fr = kahani.render(p, 1, lines, voices, pics, raw, work)
    quality.verify_narration(raw)
    if sample:
        import episode
        quality.finish_katha_audio(raw, work / "samvad-sound.mp4")
        episode.cut_sample(work / "samvad-sound.mp4", out / "samvad.mp4")
    else:
        quality.finish_katha_audio(raw, out / "samvad.mp4")
    kahani.thumbnail(out / "thumbnail.jpg", p, 1, pics[min(2, max(pics))])
    sec = kahani._seconds(out / "samvad.mp4")
    import bhakti_voice
    report = dict(title=p["title"], seconds=round(sec, 2), frames=fr.count, voice=bhakti_voice.LAST_PROVIDER,
                  speakers=sorted({x["who"] for x in lines}), depth=kahani.motion.LAST_DEPTH)
    (out / "youtube.txt").write_text(
        f"{lines[0]['text']} | {p['title']} | पौराणिक कथा #shorts\n\n{p['note']}।\n\n"
        + "\n".join((x.get("speaker", "सूत्रधार") + ": " + x["text"]) for x in lines[1:])
        + "\n\nAI की मदद से बनाई गई तस्वीरें और आवाज़।\n#शिवपार्वती #महादेव #shorts #सनातन\n", encoding="utf-8")
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="a samvad Short between two holy characters")
    ap.add_argument("key", choices=sorted(SAMVAD))
    ap.add_argument("--out", required=True)
    ap.add_argument("--work")
    ap.add_argument("--sample", action="store_true", help="only a 15 s sample (two pictures)")
    a = ap.parse_args()
    print(json.dumps(produce(a.key, a.out, a.work, sample=a.sample), ensure_ascii=False, indent=1))
