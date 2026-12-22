"""Daily Katha story Shorts (owner, 19 Dec: "Katha Shorts 1-3 minute").

The 19 Dec research: on similar channels every top bhakti video was a 1–3 minute Short telling ONE complete, moving
story (median 131 s), while our 11-minute episodes got 34–104 views. One traditional bhakta story a day, in turn,
retold in the narrator's own Hindi with the tradition it comes from named; the long series goes on as before.

    python studio/katha_shorts.py topic YYYY-MM-DD   → prints the day's story topic
"""
from __future__ import annotations

import sys
from datetime import date, timedelta

# (story, the tradition or text it comes from): well known bhakta stories, never invented ones
STORIES = (
    ("सुदामा के चावल और श्रीकृष्ण की मित्रता", "श्रीमद्भागवत पुराण"),
    ("शबरी के जूठे बेर और प्रभु श्रीराम", "रामायण परंपरा"),
    ("केवट ने प्रभु राम के चरण क्यों धोए", "श्रीरामचरितमानस"),
    ("करमाबाई की खिचड़ी और जगन्नाथ जी", "लोक-परंपरा"),
    ("धन्ना जाट और पत्थर में प्रकट भगवान", "भक्तमाल परंपरा"),
    ("नरसी मेहता का मायरा", "भक्त परंपरा"),
    ("संत गोरा कुम्हार की भक्ति", "वारकरी परंपरा"),
    ("बालक ध्रुव की तपस्या", "श्रीमद्भागवत पुराण"),
    ("भक्त प्रह्लाद और नरसिंह भगवान", "श्रीमद्भागवत पुराण"),
    ("गजेंद्र मोक्ष: हाथी की पुकार", "श्रीमद्भागवत पुराण"),
    ("द्रौपदी की लाज और श्रीकृष्ण", "महाभारत परंपरा"),
    ("विदुर के घर साग और श्रीकृष्ण", "महाभारत परंपरा"),
    ("मीराबाई और विष का प्याला", "भक्त परंपरा"),
    ("संत नामदेव और विट्ठल का भोग", "वारकरी परंपरा"),
    ("संत तुकाराम की गाथा जो नदी से लौट आई", "वारकरी परंपरा"),
    ("जटायु का बलिदान", "रामायण"),
    ("गिलहरी और राम सेतु", "लोक-परंपरा"),
    ("हनुमान जी ने सिंदूर क्यों लगाया", "लोक-परंपरा"),
    ("भक्त पुंडलिक और ईंट पर खड़े विट्ठल", "वारकरी परंपरा"),
    ("श्रवण कुमार की माता-पिता सेवा", "रामायण परंपरा"),
    ("अजामिल और नारायण का नाम", "श्रीमद्भागवत पुराण"),
    ("संत रविदास: मन चंगा तो कठौती में गंगा", "भक्त परंपरा"),
    ("कन्नप्पा की अनोखी शिव भक्ति", "शैव परंपरा"),
    ("मार्कंडेय और महाकाल", "पुराण परंपरा"),
    ("सावित्री और सत्यवान", "महाभारत"),
    ("राजा रंतिदेव का दान", "श्रीमद्भागवत पुराण"),
    ("एकलव्य की गुरुभक्ति", "महाभारत"),
    ("राजा हरिश्चंद्र का सत्य", "पुराण परंपरा"),
    ("यशोदा मैया और ऊखल से बँधे कान्हा", "श्रीमद्भागवत पुराण"),
    ("गोवर्धन पर्वत और ब्रजवासियों की रक्षा", "श्रीमद्भागवत पुराण"),
    ("नारद मुनि का अहंकार", "पुराण परंपरा"),
    ("सखुबाई और विट्ठल", "वारकरी परंपरा"),
)
PREFIX = "कथा Short: "

RULES = """KATHA STORY SHORT (replaces the Short length above): tell ONE complete story in a vertical Short of 75–110
seconds: 16–22 scenes, 200–280 Hindi words in total, each scene one short sentence (about 4–6 seconds). Story: {story} (as told in {source}). Retell it in your own
simple, warm Hindi; say once that it comes from {source}; never present tradition as proven history, never invent
verses or quotations. First line: a moving hook that makes the viewer stay (the bhakta's trouble or a question),
not a greeting; its picture is the most striking moment of the story (the miracle or the turning point), never a
person just standing. Build to the emotional turning point, then end with the one-line lesson and, as the very last line, ask the
viewer to write «{comment}» in the comments (e.g. "अगर आपको भी प्रभु पर ऐसा भरोसा है, तो कमेंट में लिखिए {comment}।");
never ask them to subscribe. ONE NEW PICTURE PER SCENE (owner, 21 Dec: a
picture held 10–17 s made a video where "kuch bhi nahi hai"): every scene has its own image prompt that SHOWS exactly
what that scene's words say happening, as an action with hands, objects and place (e.g. lighting the clay stove,
stirring khichdi in a pot, Lord Jagannath eating khichdi from her hands, tears on her cheeks) — never a character
just standing or looking; no two scenes share an image prompt. SAME FACE IN EVERY
SHOT: first fix one English visual description for each main character (age, build, face, hair, clothing and its colours,
e.g. "Karmabai, a frail elderly widow, silver hair in a low bun, round kind face, plain white cotton saree with a thin red
border") and copy it word for word into every image prompt where that character appears. The picture model keeps
bold, unusual marks better than a face (22 Dec: the devotee's beard and hair changed shot to shot), so give each main
character 2-3 ANCHORS that never change: a head-cloth or turban of one named colour (or plainly "bare head, short
grey hair"), a specific tilak (e.g. "red U-shaped tilak"), and one fixed ornament or prop (e.g. "rudraksha mala",
"brass lota"); state hair and beard length plainly (e.g. "short black beard"); vary the shot size (wide,
medium, close-up on the face or hands) and the camera angle like a film, never the character's look. title and short_title:
the same title, at most 60 characters: the bhakta or the deity in the first words, then a curiosity hook that the
story truly answers, best as a question or with a strong feeling word (e.g. "केवट ने प्रभु राम को नाव में क्यों नहीं
बैठाया?", "सुदामा की पोटली देख क्यों रो पड़े श्रीकृष्ण?"); never a false or frightening claim, no date, no hashtags. Return short scenes only; long must be empty."""


# Owner (20 Dec): the closing call is a comment, not "सब्सक्राइब करें" — what top bhakti Shorts ask for.
KRISHNA = ("कृष्ण", "कान्हा", "सुदामा", "मीरा", "विट्ठल", "नरसी", "नामदेव", "तुकाराम", "पुंडलिक", "गोवर्धन", "विदुर",
           "द्रौपदी", "यशोदा", "जगन्नाथ", "गोरा कुम्हार", "सखुबाई")
HARI = ("एकादशी", "गजेंद्र", "ध्रुव", "प्रह्लाद", "अजामिल", "रंतिदेव", "नारद")
SHIV = ("शिव", "महाकाल", "कन्नप्पा", "मार्कंडेय")


def comment_word(name):
    """What the viewer is asked to write in the comments: राधे राधे for a Krishna bhakta's story, जय श्री हरि for
    a Vishnu story, हर हर महादेव for a Shiva story, जय श्री राम for the rest."""
    if any(w in name for w in SHIV):
        return "हर हर महादेव"
    if any(w in name for w in HARI):
        return "जय श्री हरि"
    return "राधे राधे" if any(w in name for w in KRISHNA) else "जय श्री राम"


def search_words(name):
    """The English words people type for this kind of story (top bhakti titles carry Hindi + English, 20 Dec review)."""
    vrat = name[:-len(VRAT_SUFFIX)] if name.endswith(VRAT_SUFFIX) else ""
    if vrat in EKADASHI:
        return EKADASHI[vrat][0] + " Vrat Katha"
    return {"हर हर महादेव": "Shiv Katha", "जय श्री हरि": "Vishnu Katha", "राधे राधे": "Krishna Katha"}.get(
        comment_word(name), "Ram Katha")


def with_search_words(title, name, limit=70):
    """'<Hindi hook> | Ram Katha' when it fits in what search shows; otherwise the title as it is."""
    title = title.strip()
    extra = search_words(name)
    if extra.lower() in title.lower():
        return title
    both = f"{title} | {extra}"
    return both if len(both) <= limit else title


# Owner (20 Dec): "dusri video se compare karo aur sudhar karo". In the review, Ekadashi vrat kathas were the most
# watched Katha videos (80k–226k views a day), with Hindi + English titles, uploaded before the vrat. Two days before
# each Ekadashi the Katha Short tells that Ekadashi's own story (as Shri Krishna told it to Yudhishthira in the
# Ekadashi mahatmya of the Padma and Bhavishyottara Puranas), in place of the bhakta story of the day.
EKADASHI = {
    "सफला एकादशी": ("Saphala Ekadashi", "राजा महिष्मान का पुत्र लुम्पक, जिसे पौष कृष्ण एकादशी के अनजाने उपवास और जागरण से सुधार और राज्य मिला"),
    "पौष पुत्रदा एकादशी": ("Putrada Ekadashi", "भद्रावती के राजा सुकेतुमान और रानी शैव्या, जिन्हें ऋषियों के कहने पर पुत्रदा एकादशी व्रत से पुत्र मिला"),
    "षटतिला एकादशी": ("Shattila Ekadashi", "वह ब्राह्मणी जिसने व्रत तो किए पर अन्न दान नहीं किया, और तिल के दान का महत्व समझा"),
    "जया एकादशी": ("Jaya Ekadashi", "गंधर्व माल्यवान और पुष्पवती, जिन्हें इंद्र के श्राप से पिशाच योनि मिली और जया एकादशी से मुक्ति"),
    "मोक्षदा एकादशी": ("Mokshada Ekadashi", "राजा वैखानस, जिनके पिता को मोक्षदा एकादशी के पुण्य से नरक से मुक्ति मिली"),
}
VRAT_SOURCE = "पद्म पुराण और भविष्योत्तर पुराण का एकादशी माहात्म्य (श्रीकृष्ण–युधिष्ठिर संवाद)"
VRAT_SUFFIX = " व्रत कथा"


def ekadashi_ahead(day, days=2):
    """The name of an Ekadashi with a known story `days` after this date, or None."""
    import festivals
    target = (date.fromisoformat(day) + timedelta(days=days)).isoformat()
    for e in festivals.year_events(int(target[:4])):
        if e["date"] == target and e["name"] in EKADASHI:
            return e["name"]
    return None


def story(day):
    """(story, source) for a date, in turn, so no story repeats for len(STORIES) days."""
    return STORIES[date.fromisoformat(day).toordinal() % len(STORIES)]


def topic(day):
    vrat = ekadashi_ahead(day)
    return PREFIX + (vrat + VRAT_SUFFIX if vrat else story(day)[0])


def rules_for(topic_text):
    """The prompt addition for a story-Short topic, or "" for any other topic."""
    if not topic_text.startswith(PREFIX):
        return ""
    name = topic_text[len(PREFIX):].strip()
    vrat = name[:-len(VRAT_SUFFIX)] if name.endswith(VRAT_SUFFIX) else ""
    if vrat in EKADASHI:
        english, plot = EKADASHI[vrat]
        return RULES.format(story=f"{name}: {plot}", source=VRAT_SOURCE, comment=comment_word(name)) + (
            f" This is the {vrat}{VRAT_SUFFIX}: say in the first line that this is the कथा of {vrat}, tell only this"
            f" story as the Purana tells it, never promise results (no 'ज़रूर मिलेगा'); title: start with \"{vrat}{VRAT_SUFFIX}\""
            " and a short hook, at most 40 characters in all.")
    source = dict(STORIES).get(name, "भक्त परंपरा")
    return RULES.format(story=name, source=source, comment=comment_word(name))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "topic":
        print(topic(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
