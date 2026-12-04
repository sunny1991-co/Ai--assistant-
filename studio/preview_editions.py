"""Original, illustrated short editions with aligned Hindi narration."""
from pathlib import Path
import shutil

EDITIONS = {
    "makeover": ("छोटे पुराने बेडरूम को आधुनिक और आरामदायक बनाना", "वही कमरा, चार छोटे बदलाव", [
        "इस कमरे को ध्यान से देखिए। पुरानी दीवारें हैं, सामान बिखरा है। फिर भी खिड़की से आती रोशनी इसकी सबसे अच्छी चीज़ है।",
        "पहले रास्ता खाली किया। बिस्तर अपनी जगह रहा। भारी पर्दा हटते ही उसी खिड़की से कमरे की पूरी चौड़ाई दिखने लगी।",
        "अब खिड़की वाली दीवार पर हल्का हरा रंग देखिए। बिस्तर की बगल में छोटी सी मेज़ रखने से ज़रूरी चीज़ें हाथ के पास रहेंगी।",
        "आखिर में हल्के पर्दे, मिट्टी के रंग की चादर और नरम रोशनी। अपने कमरे में कुछ खरीदने से पहले देखिए, क्या सिर्फ जगह खाली करने से शुरुआत हो सकती है?"
    ]),
    "sanatan": ("रामायण की संजीवनी बूटी की कथा", "जब हनुमान पर्वत उठा लाए", [
        "रामायण की कथा में एक रात ऐसी आती है जब युद्ध के शोर से भी भारी है शिविर का सन्नाटा। लक्ष्मण अचेत पड़े हैं।",
        "औषधि की तलाश में हनुमान पहाड़ की ओर निकलते हैं। सोचिए, सामने असंख्य वनस्पतियाँ हों और सही बूटी पहचानने का समय कम हो।",
        "कथा कहती है, पहचान को लेकर संदेह हुआ तो हनुमान पर्वत का वह भाग ही उठा लाए। रात के आकाश में यह दृश्य पीढ़ियों की स्मृति में बस गया।",
        "औषधि मिलने पर लक्ष्मण होश में आते हैं। इस प्रसंग में हनुमान का सबसे सुंदर गुण शायद यही है कि संकट में भी वे उपाय खोजना जारी रखते हैं।"
    ]),
}

EDITIONS["vehicle"] = ("पुरानी बाइक का आधुनिक स्टाइल कॉन्सेप्ट", "उसी बाइक का नया रूप", [
    "पहले पूरी बाइक देखिए। पहचान के लिए पहिए, हैंडल और पीछे की बत्ती पर नज़र रखिए। चारों तस्वीरों में यही बाइक अपनी जगह खड़ी है।",
    "अब धूल हटी तो असली रंग नज़र आया। देखिए, टैंक कितना साफ़ लग रहा है। सीट की पुरानी काली गद्दी अभी वैसी ही है।",
    "तीसरे दृश्य में एक ही बदलाव है। सीट पर भूरा कवर चढ़ा है। पिछली तस्वीर से मिलाइए, पहिए और हैंडल अपनी जगह हैं।",
    "अब टैंक पर गहरा हरा रंग देखिए। भूरे कवर के साथ कितना अलग लग रहा है। आपके पास ऐसी बाइक होती, तो आप कौन सा रंग चुनते?"
])
def edition(channel, topic, which):
    if channel == "makeover" and topic == "पुरानी बाइक का आधुनिक स्टाइल कॉन्सेप्ट":
        channel = "vehicle"
    subject, title, lines = EDITIONS[channel]
    if topic != subject or (which != "short" and channel != "makeover"):
        return None
    long = []
    if channel == "makeover" and which != "short":
        stages = Path(__file__).with_name("bedroom_walkthrough.txt").read_text(encoding="utf-8").strip().split("\n\n")
        for index, stage in enumerate(stages):
            long.extend(dict(text=text,image=f"@makeover-{index}",mood="normal") for text in stage.splitlines())
    return dict(title=title, short_title=title, description=subject, sources=[], long=long,
                continuity=subject, short=[dict(text=line,image=f"@{channel}-{i}",mood="normal") for i,line in enumerate(lines)])

def install_images(channel, work):
    directory = work / "img"
    directory.mkdir(exist_ok=True)
    for i in range(4):
        name = f"{channel}-{i}.jpg"
        shutil.copyfile(Path(__file__).with_name("preview_art") / name, directory / name)
