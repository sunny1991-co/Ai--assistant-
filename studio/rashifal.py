"""Daily Hindi Rashifal for the Sanatan gallery: one Short a day (मेष से मीन, सभी 12 राशियाँ + जन्मदिन),
with the real panchang (computed, never invented), a rotating opening, and the pravachan card style."""
from datetime import date, timedelta
import math
import os
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import panchang
import writer

SIGNS = panchang.SIGNS
MONTHS = panchang.MONTHS
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
SYMBOL_FONT = "/usr/share/fonts/truetype/noto/NotoSansSymbols-Bold.ttf"  # ♈–♓ (fonts-noto-core)
SYMBOLS = dict(zip(SIGNS, "♈♉♊♋♌♍♎♏♐♑♒♓"))
PREFIX = "दैनिक राशिफल "
BIRTHDAY = "जन्मदिन"
DO, DONT = "करें", "न करें"
PARTS = (("short", SIGNS, "मेष से मीन", ""),)   # owner: "ek m he karni hai, time 2.5 min" — one Short, all twelve
NUMBER = ("एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस "
          "तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस").split()
HOUSE = ["अपने आप और आत्मविश्वास", "धन और वाणी", "साहस और भाई-बहन", "घर और परिवार", "बुद्धि और रचनात्मकता",
         "कामकाज और दिनचर्या", "साथी और साझेदारी", "बदलाव और धैर्य", "भाग्य और धर्म", "कर्म और करियर",
         "लाभ और मित्र", "खर्च और विश्राम"]
# Upay (owner: "upay lagbhag same hai"): each sign's upay comes from its lord graha's traditional, free, safe list.
# The list turns one step a day, so a sign never gets the same upay within 7 days; two signs that share a lord are
# three steps apart, so all twelve differ on any day. Code picks them; the AI never writes an upay.
UPAY_GRAHA = {
    "सूर्य": ("तांबे के लोटे से सूर्य को अर्घ्य", "गुड़ का दान", "आदित्य हृदय स्तोत्र का पाठ", "पिता का आशीर्वाद",
             "गेहूँ का दान", "ॐ सूर्याय नमः का जप", "सूर्य देव को लाल फूल"),
    "चंद्र": ("शिवलिंग पर दूध मिला जल", "चावल का दान", "माँ का आशीर्वाद", "ॐ सोमाय नमः का जप",
              "रात को चंद्रमा को अर्घ्य", "सफ़ेद वस्त्र का दान", "प्यासे को पानी"),
    "मंगल": ("हनुमान जी को गुड़-चना", "लाल मसूर का दान", "हनुमान चालीसा का पाठ", "हनुमान जी को सिंदूर",
             "ॐ अं अंगारकाय नमः का जप", "बंदरों को गुड़", "छोटे भाई-बहन को उपहार"),
    "बुध": ("गाय को हरा चारा", "हरी मूंग का दान", "गणेश जी को दूर्वा", "ॐ बुं बुधाय नमः का जप",
            "बहन या बुआ का आशीर्वाद", "तुलसी को जल", "पक्षियों को दाना"),
    "गुरु": ("केले के पेड़ में हल्दी-जल", "माथे पर केसर का तिलक", "चने की दाल का दान", "गुरु का आशीर्वाद",
             "ॐ बृं बृहस्पतये नमः का जप", "विष्णु जी को पीले फूल", "ॐ नमो भगवते वासुदेवाय का जप"),
    "शुक्र": ("कन्याओं को सफ़ेद मिठाई", "माँ लक्ष्मी को सफ़ेद फूल", "ॐ शुं शुक्राय नमः का जप", "श्री सूक्त का पाठ",
              "गाय को आटे की लोई", "शाम को घी का दीपक", "मिश्री का दान"),
    "शनि": ("पीपल के नीचे सरसों तेल का दीपक", "ज़रूरतमंद को काले तिल का दान", "ज़रूरतमंद को भोजन",
            "ॐ शं शनैश्चराय नमः का जप", "काले कुत्ते को रोटी", "मज़दूरों की मदद", "चींटियों को आटा"),
}
COLORS = dict(zip(SIGNS, (("#4a0e0e", "#b23a1e"), ("#0e3a2a", "#2e7d5b"), ("#0d2f45", "#1f7a8c"), ("#1b2440", "#4a5f9a"),
                          ("#4a2a00", "#c77800"), ("#13301a", "#3f7f3a"), ("#2a1a4a", "#8e5bb5"), ("#3a0a1a", "#9c2742"),
                          ("#3a2200", "#b8741a"), ("#10202a", "#3e6273"), ("#0a2440", "#2f78b8"), ("#0a3038", "#2a8f8a"))))
COLORS.update(hook=("#3a0d4a", "#c0392b"), panchang=("#1d1a3a", "#7a4b10"), birthday=("#3a1030", "#b0467a"), end=("#2a0d3a", "#6a1b4d"))
FORBIDDEN = ("रत्न", "नग ", "पुखराज", "नीलम", "डर", "भय", "अशुभ", "दुर्घटना", "मृत्यु", "बीमारी", "रोग", "दवा", "इलाज",
             "निवेश", "शेयर", "लॉटरी", "कर्ज़", "कर्ज", "मुकदमा", "पक्का", "गारंटी", "निश्चित")
FORBIDDEN += ("ज़रूर मिलेगा", "जरूर मिलेगा", "निश्चय ही", "बीमार", "ऑपरेशन", "धन वर्षा", "करोड़", "लाखों", "दुर्भाग्य", "संकट")
# Seconds: every part takes the time its voice needs (plus a breath), never less than its floor; the whole Short
# stays at most 179 s, under the 3-minute Shorts limit.
FLOOR = dict(hook=4.0, sign=7.0, birthday=5.0, end=6.0)
VOICE_MAX = dict(hook=7.0, sign=19.0, birthday=7.0, end=15.0)   # longer than this, the rests between words get shorter
LUCKY_MAX = 55.0        # owner (15 Dec): "koi bhi short video 50 second se jyada na ho", then: "50 -55 sec tak koi dikkat nahi"
LUCKY_ORDER = (11, 10, 1, 3, 6, 7)   # moon house from the sign: gain, work, self first
MAX_SECONDS = 179.0     # owner: "बस wapas rakho aur 179 sec kar do" — just under the 3-minute Shorts limit
LONG_MAX = 240.0        # 15 Dec: the full twelve signs as a 16:9 long video (off since 16 Dec, see WIDE)
# owner (16 Dec): "Short wali hta do aur long wali ki time 179 sec. Jo shorts m chale" — one vertical video of all
# twelve signs, at most MAX_SECONDS. Both are kept as switches.
# owner (19 Dec): "Full + 3 lucky rashi Short" — the lucky-signs Short (≤ LUCKY_MAX) is back as a second daily upload.
WIDE = False
LUCKY = True
BREATH = 0.3
SOFT = ("सकता", "सकती", "सकते", "संभव", "संभावना", "योग", "शायद", "मुमकिन")   # possibility, never a promise
TONES = ("उत्साह", "अपनापन", "गंभीरता")       # the voice's mood per sign (bhakti_voice.TONE)
BIRTHDAY_THEMES = ("नए जीवन वर्ष की शुरुआत", "अधूरे सपनों को पूरा करने का संकल्प", "आर्थिक अनुशासन", "करियर में नए लक्ष्य",
                   "प्रेम और पारिवारिक खुशहाली", "आत्मविश्वास", "मानसिक शांति", "भगवान से मंगलकामना")
BIRTHDAY_LINES = ("नया साल नई उम्मीदें लेकर आए।", "अधूरे सपने पूरे करने का संकल्प लीजिए।", "इस साल बचत की अच्छी आदत डालिए।",
                  "करियर में नए लक्ष्य तय कीजिए।", "परिवार में प्रेम और खुशियाँ बढ़ें।", "खुद पर भरोसा रखिए, आगे बढ़िए।",
                  "मन शांत रहे, जीवन मधुर बने।", "ईश्वर आपको सदा सुखी रखें।")
BIRTHDAY_OPEN = "आज आपका जन्मदिन है?"
BIRTHDAY_WISH = "जन्मदिन की हार्दिक शुभकामनाएँ।"
CLOSE_TAIL = "अपनी राशि कमेंट में बताना, कल फिर मिलते हैं!"
# Owner: "har baar alag tarike se bataen" — the same true facts, said a different way each day (by the date, so
# two days running never sound the same). Variant 0 is the original wording.
CLOSE_TAILS = (CLOSE_TAIL, "आपकी राशि कौन-सी है? कमेंट में ज़रूर लिखना, कल फिर मिलेंगे!",
               "नीचे कमेंट में अपनी राशि लिखिए, कल फिर आइएगा!", "अपनी राशि कमेंट करना मत भूलना, कल फिर बात करेंगे!")
GREETINGS = ("दोस्तों,", "नमस्कार दोस्तों!", "प्रणाम दोस्तों!", "राम-राम दोस्तों!")

def turn(day, n, k=0):
    """Which of n ways to say something today (k shifts it, e.g. per sign); yesterday always had another one."""
    if isinstance(day, dict):
        day = day["date"]
    if isinstance(day, str):
        day = date.fromisoformat(day)
    return (day.toordinal() + k) % n

FOOTER = ("सटीक राशि जन्म-कुंडली के चंद्रमा से देखी जाती है", "परंपरा पर आधारित, मनोरंजन हेतु — पंचांग: दिल्ली सूर्योदय, लाहिड़ी")

# The day's real sky for each sign, from panchang.compute (no AI): spoken line, screen strip, balance.
ORD = ("पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें")
NTH = ("1ला", "2रा", "3रा", "4था", "5वाँ", "6ठा", "7वाँ", "8वाँ", "9वाँ", "10वाँ", "11वाँ", "12वाँ")
MOON_GOOD = {1, 3, 6, 7, 10, 11}     # traditional moon transit (gochar) from one's sign: favourable houses
LORD_WEAK = {6, 8, 12}               # a sign lord in a dusthana is weak; elsewhere it supports
DEBILITATED_MOON = "वृश्चिक"

def graha_line(sign, h, with_moon):
    """Spoken: where today's moon and the sign's lord stand, from that sign."""
    mh, lord, lh = h["moon_house"], h["lord"], h["lord_house"]
    if lord == "चंद्र":
        return f"आपका स्वामी चंद्रमा {ORD[mh - 1]} भाव में"
    if mh == lh:
        group = ["चंद्र"] + list(with_moon)
        if len(group) > 2:
            return f"{ORD[mh - 1]} भाव में " + ", ".join(group) + " साथ"
        return f"{ORD[mh - 1]} भाव में चंद्रमा और स्वामी {lord} साथ"
    if mh == 1:
        return f"चंद्रमा आपकी ही राशि में, स्वामी {lord} {ORD[lh - 1]} भाव में"
    if lh == 1:
        return f"स्वामी {lord} अपनी ही राशि में, चंद्रमा {ORD[mh - 1]} भाव में"
    return f"चंद्रमा {ORD[mh - 1]} भाव में, स्वामी {lord} {ORD[lh - 1]} में"

def sky_short(sign, h):
    """The spoken sky, short (owner: one Short of 2.5 min): 'चंद्र आठवें, मंगल पाँचवें'. The screen strip has it in full."""
    mh, lord, lh = h["moon_house"], h["lord"], h["lord_house"]
    if lord == "चंद्र":
        return f"स्वामी चंद्र {ORD[mh - 1]} भाव में"
    if mh == lh:
        return f"चंद्र और {lord} {ORD[mh - 1]} भाव में"
    if mh == 1:
        return f"चंद्र आपकी राशि में, {lord} {ORD[lh - 1]}"
    if lh == 1:
        return f"{lord} अपनी राशि में, चंद्र {ORD[mh - 1]}"
    return f"चंद्र {ORD[mh - 1]}, {lord} {ORD[lh - 1]}"

# 23 Dec v11: "बिना कारण झगड़ा से बचना" — a masculine -आ noun takes its -ए form before से ("झगड़े से")
OBLIQUE = {"झगड़ा": "झगड़े", "धोखा": "धोखे", "पैसा": "पैसे", "ख़र्चा": "ख़र्चे", "खर्चा": "खर्चे", "गुस्सा": "गुस्से",
           "ग़ुस्सा": "ग़ुस्से", "दिखावा": "दिखावे", "नशा": "नशे", "लफड़ा": "लफड़े", "रवैया": "रवैये", "वादा": "वादे",
           "सौदा": "सौदे", "मसला": "मसले", "फ़ैसला": "फ़ैसले", "फैसला": "फैसले", "बखेड़ा": "बखेड़े", "पचड़ा": "पचड़े"}

def bache_spoken(bache, verb="बचना"):
    """Casual (owner): "…से बचना", as a friend would say it."""
    if bache.endswith(" से"):
        return f"{bache} {verb}"
    words = bache.split()
    if words and words[-1] in OBLIQUE:
        words[-1] = OBLIQUE[words[-1]]
    elif words and re.search(r"(?:ियाँ|ियां)$", words[-1]):          # ग़लतियाँ → ग़लतियों से
        words[-1] = re.sub(r"(?:ियाँ|ियां)$", "ियों", words[-1])
    elif words and re.search(r"[ेै]ं$", words[-1]) and len(words[-1]) > 3:   # बातें, आदतें → बातों, आदतों से
        words[-1] = words[-1][:-2] + "ों"
    return f"{' '.join(words)} से {verb}"

# The four spoken parts of a sign (graha → ख़ास → बचें → उपाय), four ways; the screen cards stay the same.
SIGN_WAYS = (lambda sign, sky, khas, bache, upay: [f"{sign} वालों, {sky}।", f"{khas},", f"बस {bache_spoken(bache)}।", f"उपाय है {upay}।"],
             lambda sign, sky, khas, bache, upay: [f"{sign} राशि, {sky}।", f"{khas},", f"ध्यान रहे, {bache_spoken(bache, 'बचें')}।", f"उपाय — {upay}।"],
             lambda sign, sky, khas, bache, upay: [f"अब {sign}… {sky}।", f"{khas},", f"लेकिन {bache_spoken(bache)}।", f"आज का उपाय, {upay}।"],
             lambda sign, sky, khas, bache, upay: [f"{sign} वाले दोस्तों, {sky}।", f"{khas},", f"हाँ, {bache_spoken(bache)}।", f"और उपाय है {upay}।"])

def balance(h, moon_sign):
    """(label, moon favourable, lord supportive) by the two traditional rules above."""
    mh, lh = h["moon_house"], h["lord_house"]
    mg, lg = mh in MOON_GOOD, lh not in LORD_WEAK
    if moon_sign == DEBILITATED_MOON and mh == 1:
        return ("मन संभालें, कर्म मज़बूत" if lg else "मन संभालें"), mg, lg
    if mg and lg:
        return "शुभ", mg, lg
    if not mg and not lg:
        return "धैर्य रखें", mg, lg
    if lg and mh in (8, 12):
        return "सावधानी + साथ", mg, lg
    return "मिला-जुला", mg, lg

def strip(h, moon_sign):
    """Screen strip items [(text, good)] and the balance label."""
    label, mg, lg = balance(h, moon_sign)
    moon = f"चंद्र: {NTH[h['moon_house'] - 1]} भाव" + (" (नीच)" if moon_sign == DEBILITATED_MOON and h["moon_house"] == 1 else "")
    items = [(moon, mg)]
    if h["lord"] != "चंद्र":
        items.append((f"{h['lord']}: {NTH[h['lord_house'] - 1]} भाव", lg))
    return items, label

def tone(label):
    # owner: "bolne ka tarika casual rakho" — friendly throughout, never the slow solemn tones
    return "उत्साह" if label == "शुभ" else "अपनापन"

def upay_for(sign, d):
    """Today's upay for a sign: its lord's list, turned one step a day (no repeat within 7 days)."""
    lord = panchang.LORD[SIGNS.index(sign)]
    same = [s for s in SIGNS if panchang.LORD[SIGNS.index(s)] == lord]
    items = UPAY_GRAHA[lord]
    return items[(d.toordinal() + 3 * same.index(sign)) % len(items)]

def _join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " और " + names[-1]

# The day's attention headline (owner: "pratidin change hota rahe"): built only from the real sky, always a question
# about a possibility (never a promise such as "धन वर्षा"); the close of the video answers it.
HEAD_FALLBACK = ("किस राशि को सफलता का सबसे बड़ा योग?", "धन लाभ का योग किन राशियों में?", "किस राशि की किस्मत चमक सकती है?",
                 "किसके लिए आज तरक्की के संकेत?", "किस राशि के लिए आज शुभ संकेत?")
HEAD_CURIOUS = ("क्या आपकी राशि आज की ख़ास लिस्ट में है?", "आपकी राशि के लिए आज का छुपा संकेत क्या है?")
# Weekday questions (owner's lines first, then ours in the same style), two per day, taking turns week by week. On
# screen they always come with the day's nakshatra, so the same weekday never repeats (owner: "nakshatra se badle").
HEAD_VAAR = {"सोमवार": ("मन की शांति और नई शुरुआत में क्या कहती है आपकी राशि?", "शिव जी के दिन किस राशि के लिए शुभ संकेत?"),
             "मंगलवार": ("मेहनत और सफलता की राह में आज क्या ख़ास है?", "हनुमान जी के दिन किसके लिए हिम्मत और जीत के संकेत?"),
             "बुधवार": ("धन, प्रेम और नौकरी में क्या कहती है आपकी राशि?", "गणेश जी के दिन किसके रुके काम बन सकते हैं?"),
             "गुरुवार": ("आज के ग्रह किस ओर संकेत कर रहे हैं?", "गुरुवार को किसके भाग्य में तरक्की के योग?"),
             "शुक्रवार": ("प्रेम, परिवार और समृद्धि में कैसा रहेगा आज?", "लक्ष्मी जी के दिन धन लाभ का योग किस राशि में?"),
             "शनिवार": ("संघर्ष और सफलता के बीच आज किस बात का ध्यान रखें?", "शनि देव के दिन किसे मिल सकती है राहत?"),
             "रविवार": ("नई उम्मीदों के साथ किसका दिन होगा ख़ास?", "सूर्य देव के दिन किसका मान-सम्मान बढ़ सकता है?")}

def vaar_line(p):
    """(on screen, spoken): the day's nakshatra with this week's weekday question."""
    week = date.fromisoformat(p["date"]).toordinal() // 7
    q = HEAD_VAAR[p["vaar"]][week % 2]
    return f"{p['nakshatra']} नक्षत्र का {p['vaar']} — {q}", q

HEAD_ASK = ("किस राशि को लाभ?", "किसकी किस्मत चमक सकती है?", "किस राशि को सफलता का योग?", "धन लाभ का योग किस राशि में?")

def _head_events(p):
    """The day's real-sky events as headline openings (from the computed positions only)."""
    out = []
    together = {}
    for g in panchang.PLANETS:
        if g != "चंद्र":
            together.setdefault(p["signs"][g], []).append(g)
    if p["with_moon"]:
        out.append("चंद्र + " + " + ".join(p["with_moon"]) + " की युति")
    for sign in SIGNS:                                   # two or more grahas in one sign (e.g. बुध और शनि)
        names = together.get(sign, [])
        if len(names) >= 2:
            out.append(f"{_join(names)} एक साथ {sign} में")
    if p["moon_sign"] == "वृषभ":
        out.insert(0, "उच्च का चंद्रमा")
    elif p["moon_sign"] == "कर्क":
        out.insert(0, "चंद्रमा अपने घर में")
    return out

def _head_options(p):
    """[(question on screen, what the voice asks)] in order of preference: the parv, then a real-sky event (they and
    the question's ending turn day by day), then the plain questions."""
    n = date.fromisoformat(p["date"]).toordinal()
    out = [("किस राशि पर ख़ास कृपा?", "किस राशि पर ख़ास कृपा?")] if p["parv"] else []
    events = _head_events(p)
    for k in range(len(events)):
        event = events[(n + k) % len(events)]
        ask = HEAD_ASK[(n + k) % len(HEAD_ASK)]
        out.append((f"{event} — {ask}", event.replace(" + ", ", ") + "… " + ask))   # spoken in full: it opens the video
    plain = [(HEAD_FALLBACK[(n + k) % len(HEAD_FALLBACK)],) * 2 for k in range(len(HEAD_FALLBACK))]
    vaar = [vaar_line(p)]
    # curiosity (owner: "jigyasa badhe", "zyada din pehle"): all true — the count is the close's real list
    curious = [(f"चंद्रमा आज {p['moon_sign']} में — आपकी राशि पर क्या असर?", f"चंद्रमा आज {p['moon_sign']} में… आपकी राशि पर क्या असर?")]
    curious += [(q, q) for q in HEAD_CURIOUS]
    calm = [s for s in SIGNS if balance(p["houses"][s], p["moon_sign"])[0] == "धैर्य रखें"]   # true: that sign's card says so
    if len(calm) == 1:
        curious.append(("आज एक राशि को धैर्य से चलना है — कौन-सी?", "आज एक राशि को धैर्य से चलना है, कौन-सी?"))
    elif 1 < len(calm) <= 4:
        curious.append((f"आज {len(calm)} राशियों को धैर्य से चलना है — क्या आपकी भी?", f"आज {len(calm)} राशियों को धैर्य से चलना है, क्या आपकी भी?"))
    curious = curious[n % len(curious):] + curious[:n % len(curious)]
    best = close_line(p)[1]
    if 1 <= len(best) <= 4:
        q = (f"आज सिर्फ़ {len(best)} राशियों पर चंद्रमा मेहरबान — क्या आपकी राशि इनमें है?" if len(best) > 1
             else "आज सिर्फ़ एक राशि पर चंद्रमा मेहरबान — कहीं वो आपकी तो नहीं?")
        curious.insert(0, (q, q.replace(" — ", ", ")))     # spoken in full: "इनमें" needs the count before it
    if p["parv"]:                            # a parv leads, curiosity next
        return out[:1] + curious + out[1:] + vaar + plain
    slot = (n + 1) % 5                       # 3 days in 5 curiosity leads, then a real yoga, then the weekday line
    if slot <= 2:
        return curious + out + vaar + plain
    if slot == 3 and out:
        return out + curious + vaar + plain
    return vaar + curious + out + plain

def headline(p, previous=True):
    """(line1, question on screen, question spoken). Never the same question two days running."""
    options = _head_options(p)
    pick = options[0]
    if previous:
        yesterday = headline(panchang.compute(date.fromisoformat(p["date"]) - timedelta(days=1)), previous=False)[1]
        pick = next(o for o in options if o[0] != yesterday)
    line1 = f"आज {p['parv_name']}" if p["parv"] else f"आज {p['spoken_date']}, {p['vaar']}"
    return line1, pick[0], pick[1]

def hook_line(p):
    """The opening (owner: nakshatra, tithi and the grahas, not only the moon), from the computed panchang."""
    tithi = f"{p['paksha'].replace(' पक्ष', '')} {p['tithi']}"
    if p["with_moon"]:
        card_sky = "चंद्र + " + " + ".join(p["with_moon"]) + f" — {p['moon_sign']} में"
    else:
        card_sky = f"चंद्रमा {p['moon_sign']} राशि में"
    # owner: "shuruaat mein hi curiosity lao jo log rukein" — the day's question comes first (the same one that is on
    # screen), then a line to keep watching, then the greeting and the sky; the video answers the question.
    nak, q = p["nakshatra"], headline(p)[2]
    # 21 Dec (owner: "puri video dekho"): the opening ran 13 s of a still chart before the first sign; 22 Dec full
    # watch: still 10 s. Now only the question, a keep line and the nakshatra are spoken (about 5 s); the tithi and
    # the grahas stay on the card, which is on screen while it is said.
    facts = FACT_WAYS[turn(p, len(FACT_WAYS))].format(nak=nak)
    if p["parv"]:   # the parv is named first, whatever the way
        facts = f"आज {p['parv_name']}, {nak} नक्षत्र!"
    # 23 Dec full watch: with the keep line it still ran 9 s; the question already makes people wait for their sign.
    # 23 Dec (Groq) full watch: question + nakshatra still held the ॐ card 7 s. Only the question is spoken now (about
    # 4 s); the nakshatra, tithi and grahas are on the card, and the card turns into the graha wheel halfway.
    text = f"{q} आज {p['parv_name']}!" if p["parv"] else q
    return text, (f"{nak} नक्षत्र", f"{tithi} | {card_sky}")

FACT_WAYS = ("आज {nak} नक्षत्र!",
             "आज है {nak} नक्षत्र!",
             "और आज {nak} नक्षत्र!")

def close_line(p):
    """The close names the signs the moon favours most today (both rules good), then the invitation."""
    # 23 Dec full watch: the close named 4 signs while the lucky Short named 3 — both now name lucky_signs(p)
    best = [s for s in SIGNS if s in lucky_signs(p)]
    if not best:
        best = [s for s in SIGNS if balance(p["houses"][s], p["moon_sign"])[1]]
    way = turn(p, 2)
    if len(best) > 4:
        lead = (f"तो आज {len(best)} राशियों पर चंद्रमा मेहरबान है!", f"यानी आज कुल {len(best)} राशियों पर चंद्रमा मेहरबान है!")[way]
    else:
        lead = (f"तो आज चंद्रमा मेहरबान है — {_join(best)} पर!", f"यानी आज चंद्रमा की ख़ास कृपा — {_join(best)} पर!")[way]
    return f"{lead} {close_tail(p)}", best

def close_tail(p):
    """The close's last line. When tomorrow has a real parv, it is a short teaser for tomorrow instead (same length:
    the Short has no spare seconds)."""
    nxt = panchang.compute(date.fromisoformat(p["date"]) + timedelta(days=1))
    if nxt["parv"]:
        return TOMORROW[turn(p, len(TOMORROW))].format(parv=nxt["parv_name"])
    return CLOSE_TAILS[turn(p, len(CLOSE_TAILS))]

TOMORROW = ("अपनी राशि कमेंट करना… और कल {parv} है, ज़रूर सुनना!", "कमेंट में राशि लिखना, कल {parv} है — कल फिर मिलेंगे!")
# A sign on today's "ख़ास लिस्ट" (the close's signs) is marked as it is read, so the opening's question is answered
# along the way and people wait for their own sign. These replace the plain opening words (no extra seconds).
MARKS = ("{sign} वालों, ख़ुशख़बरी! {sky}।", "{sign} वालों, आप आज की ख़ास लिस्ट में! {sky}।", "अब {sign}, आज की ख़ास राशि! {sky}।")

# Two short bridges in the middle of the full Short (before the 5th and the 9th sign), so people stay to the end.
# Each is true for that day: how many ख़ास-लिस्ट signs are still to come, or the birthday message at the end.
# The Pandit voice drops them first if the Short would pass 179 s (drop_bridges); the lucky Short has none.
BRIDGE_AT = (4, 8)
BRIDGE_LEFT = ("अभी {n} ख़ास {r} बाकी {h}…", "रुकिए, अभी {n} ख़ास {r} और आनी {h}…")
BRIDGE_BIRTHDAY = ("आख़िर में जन्मदिन वालों के लिए भी संदेश है…", "और अंत में, जन्मदिन वालों के लिए ख़ास संदेश…")
BRIDGE_STAY = ("अपनी राशि तक बने रहिए…", "आपकी राशि भी आने वाली है…")

def bridge(p, i, best, birthday=True):
    """The bridge spoken before sign number i+1 (0-based i in BRIDGE_AT), or "" — always true for the day."""
    if i not in BRIDGE_AT:
        return ""
    left = [s for s in SIGNS[i:] if s in best]
    way = turn(p, 2, i)
    if left:
        many = len(left) > 1
        return BRIDGE_LEFT[way].format(n=NUMBER[len(left) - 1], r="राशियाँ" if many else "राशि", h="हैं" if many else "है")
    if birthday and i == BRIDGE_AT[-1]:
        return BRIDGE_BIRTHDAY[way]
    return BRIDGE_STAY[way]

def add_bridge(scene, text):
    if text:
        scene["plain_spoken"] = list(scene["spoken"])
        scene["spoken"] = [f"{text} {scene['spoken'][0]}"] + scene["spoken"][1:]
        scene["text"] = " ".join(scene["spoken"])
        scene["bridge"] = text

def drop_bridges(scenes):
    """Back to the plain sign openings (no extra seconds). Returns how many were dropped."""
    n = 0
    for x in scenes:
        if x.get("bridge"):
            x["spoken"] = x.pop("plain_spoken")
            x["text"] = say(" ".join(x["spoken"]))
            x.pop("bridge")
            n += 1
    return n

def drop_sky(scenes):
    """For a day too long for 179 s even after the bridges: each sign opens with just its name; the planets stay on
    the card (owner, 16 Dec: one Short of at most 179 s). Returns how many signs changed."""
    n = 0
    for x in scenes:
        if x.get("kind") != "sign" or x.get("sky_dropped"):
            continue
        opener = f"{x['sign']} वालों,"
        x["spoken"] = [f"{x['bridge']} {opener}" if x.get("bridge") else opener] + x["spoken"][1:]
        if x.get("plain_spoken"):
            x["plain_spoken"] = [opener] + x["plain_spoken"][1:]
        x["text"] = say(" ".join(x["spoken"]))
        x["sky_dropped"] = True
        n += 1
    return n

def say_as(scene):
    """How Pandit ji says this line (bhakti_voice.SAY_AS)."""
    if scene["kind"] != "sign":
        return {"hook": "hook", "birthday": "bless", "end": "close"}[scene["kind"]]
    label = scene["balance"]
    return "good" if label == "शुभ" else "care" if label in ("धैर्य रखें", "सावधानी + साथ") or label.startswith("मन संभालें") else "warm"

# Spoken spellings only (the screen keeps the normal word): the Microsoft voice reads these with an extra vowel
# ("मे-ह-नत") and sounds machine-like; the half letter gives the natural "मेह्नत" (owner: "human ki tarah").
SAY = {"मेहनत": "मेह्नत", "मेहरबान": "मेह्रबान", "सेहत": "सेह्त", "रहमत": "रेह्मत", "बहस": "बेहस", "पहल": "पेहल",
       "कहकर": "कहके", "होकर": "होके"}

def say(text):
    for word, spoken in SAY.items():
        text = re.sub(rf"(?<![\u0900-\u097F]){word}(?![\u0900-\u097F])", spoken, text)
    return text

def _hindi(value, low, high):
    return (isinstance(value, str) and low <= len(value.split()) <= high and any("ऀ" <= ch <= "ॿ" for ch in value)
            and not re.search(r"[A-Za-z0-9]", value) and not any(w in value for w in FORBIDDEN))

KHAS_WORDS, BACHE_WORDS = (3, 9), (1, 6)
_GROQ_DOWN = False
_GEMINI_DOWN = False   # set once Gemini is out for this run, so later calls go straight to the backup
CALLS = []             # [(writer, raw reply)] for this run: saved by the workflow, never asked again

def _keep(who, raw):
    CALLS.append((who, raw))
    path = os.environ.get("RASHIFAL_RAW")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"===== {who} =====\n{raw}\n\n")
        except OSError:
            pass

def _ask(prompt):
    """One AI call: Gemini (one request, no search); if its quota is used up, Cloudflare once; Sarvam last.
    No waiting loops — every call spends the free daily quota."""
    global _GEMINI_DOWN, _GROQ_DOWN
    gq = os.environ.get("GROQ_API_KEY")
    if gq and not _GROQ_DOWN:          # owner (22 Dec): Groq writes; Gemini's limit is kept for watching videos
        try:
            raw, model = writer.groq(prompt, gq)
            _keep(f"Groq {model}", raw)
            print(f"Rashifal written by Groq ({model})", flush=True)
            return _json_rashi(raw)
        except ValueError:
            raise
        except (RuntimeError, OSError) as exc:
            if "per minute" in str(exc) or "TPM" in str(exc):    # 23 Dec v6: a minute's wait, not a weaker writer
                print(f"Groq minute limit; waiting {PROOF_WAIT} s and asking once more", flush=True)
                import time
                time.sleep(PROOF_WAIT)
                try:
                    raw, model = writer.groq(prompt, gq)
                    _keep(f"Groq {model}", raw)
                    print(f"Rashifal written by Groq ({model})", flush=True)
                    return _json_rashi(raw)
                except (RuntimeError, OSError) as again:
                    exc = again
            _GROQ_DOWN = True
            print(f"Groq unavailable ({str(exc)[:80]}); trying Gemini", flush=True)
    key = os.environ.get("GEMINI_API_KEY")
    if key and not _GEMINI_DOWN:
        for attempt in (1, 2):
            try:
                raw, model = writer.gemini_plain(prompt, key)
                _keep(f"Gemini {model}", raw)
                print(f"Rashifal written by Gemini ({model})", flush=True)
                return _json_rashi(raw)
            except ValueError:
                raise
            except (RuntimeError, OSError) as exc:
                busy = " 503" in str(exc) or "503" == str(getattr(exc, "code", ""))
                if attempt == 1 and busy:               # overloaded, not out of quota: one short wait
                    print("Gemini busy (503); one retry in 45 s", flush=True)
                    import time
                    time.sleep(45)
                    continue
                _GEMINI_DOWN = True
                print(f"Gemini unavailable ({str(exc)[:80]}); using the backup writer", flush=True)
                break
    if os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):   # free backup before the paid Sarvam
        try:
            raw, model = writer.cloudflare(prompt, os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"])
            _keep(f"Cloudflare {model}", raw)
            print(f"Rashifal written by Cloudflare Workers AI ({model})", flush=True)
            return _json_rashi(raw)
        except RuntimeError as exc:
            print(f"Cloudflare backup failed ({str(exc)[:120]}); trying Sarvam", flush=True)
    raw, _ = writer.sarvam(prompt, os.environ["SARVAM_API_KEY"])
    _keep("Sarvam", raw)
    return _json_rashi(raw)

PLAIN = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "—", "\u00a0": " ",
                       "\u202f": " ", "\u200b": "", "\u2018": "'", "\u2019": "'", "\u201c": "'", "\u201d": "'"})

def _json_rashi(text):
    """The JSON object holding the readings, even with extra text or ``` fences around it."""
    import json
    text = re.sub(r"<think>.*?</think>|```(?:json)?", "", text or "", flags=re.S)
    text = text.translate(PLAIN)        # 23 Dec v10: gpt-oss wrote "छोटे‑छोटे" (U+2011), missing from the card font
    dec = json.JSONDecoder()
    for variant in (text, re.sub(r",\s*([}\]])", r"\1", text)):
        for m in re.finditer(r"\{", variant):
            try:
                obj, _ = dec.raw_decode(variant, m.start())
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and "rashi" in obj:
                return obj
            if isinstance(obj, dict) and obj and set(obj) <= set(SIGNS):     # a repair reply without the outer "rashi"
                return {"rashi": obj}
    raise ValueError("AI reply had no rashi JSON")

EXAMPLE_FILE = Path(__file__).with_name("assets") / "rashifal-example.json"

def example():
    """The owner-approved style example (a full day written by hand), attached to every writer prompt."""
    import json
    try:
        return json.loads(EXAMPLE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

def _words(x):
    return set(re.sub(r"[^ऀ-ॿ ]", " ", x).split())

def _reading(v):
    return f"{str(v.get('khas', '')).strip().rstrip('।.')}। {str(v.get('bache', '')).strip().rstrip('।.')}"

def _sign_problem(v):
    """Why one sign's khas/bache fails the rules (None if it passes)."""
    if not isinstance(v, dict):
        return "कोई object नहीं"
    for field, (low, high) in (("khas", KHAS_WORDS), ("bache", BACHE_WORDS)):
        text = str(v.get(field, ""))
        if not _hindi(v.get(field), low, high):
            banned = [w for w in FORBIDDEN if w in text]
            if banned:
                return f"{field} में मना शब्द है ({', '.join(banned)}); इसे हटाकर लिखिए"
            if re.search(r"[A-Za-z0-9]", text):
                return f"{field} में अंग्रेज़ी अक्षर या अंक है; केवल हिंदी शब्द"
            return f"{field} में {len(text.split())} शब्द हैं; चाहिए {low}–{high} हिंदी शब्द"
    hard = [w for w in HARD_WORDS if w in f"{v.get('khas', '')} {v.get('bache', '')}"]
    if hard:     # 23 Dec v12: "विवेचनशील", "असंगतता", "आडंबर" — bookish words a viewer does not catch at speaking speed
        return f"कठिन किताबी शब्द ({', '.join(hard)}); बोलचाल के आम शब्द लिखिए जो हर दर्शक तुरंत समझे"
    why = _bache_problem(str(v.get("bache", "")))
    if why:
        return why
    return None

# 23 Dec (Groq) review: "बचें: समय का सदुपयोग", "बचें: संतुलन बनाए रखें", spoken "ऋण से दूर रहें से बचना".
# बचें is read as "बस … से बचना", so it must name a thing to stay away from, with no verb and nothing good.
BACHE_VERBS = {"रखें", "करें", "रहें", "दें", "लें", "बचें", "बचना", "रखना", "करना", "रहना", "रखो", "करो", "रहो",
               "बनाएं", "बनाएँ", "बनाए", "जाएं", "जाएँ", "दूर", "न", "ना", "मत", "बढ़", "बढ़ें", "चलें", "सोचें", "कोशिश"}
# 23 Dec v4 review (Gemini): "धीरे बढ़ से बचें", "विवादों में उलझना से बचें" — a bare verb or a "-ना" verb before "से"
# is wrong Hindi ("उलझने से" is right); a one-word "बचें" was the worst offender.
BACHE_NOUN_NA = {"घटना", "रचना", "सूचना", "योजना", "तुलना", "आलोचना", "वंचना", "कल्पना", "भावना", "प्रार्थना", "चेतना", "संभावना"}
BACHE_GOOD = ("सदुपयोग", "धैर्य", "सकारात्मक", "सावधानी")     # whole words that are good advice, never a thing to avoid

HARD_WORDS = ("विवेचन", "असंगत", "आत्मनिरीक्षण", "सृजनात्मक", "आडंबर", "पदस्थापना", "विश्लेषण", "अनुकूलता", "प्रतिकूल",
              "संवेदनशीलता", "उथलपुथल", "परिपक्व", "अवलोकन", "दृष्टिकोण", "परिश्रमशील")

def _bache_problem(text):
    words = [w.strip("।.,!") for w in text.split()]
    verbs = [w for w in words if w in BACHE_VERBS]
    good = [w for w in BACHE_GOOD if w in words] if words and words[-1] != "से" else []   # "धैर्य की कमी से" is fine
    last = words[-2] if len(words) > 1 and words[-1] == "से" else (words[-1] if words else "")
    if last in {"के", "की", "का", "में", "पर", "को", "बिना", "और"}:     # 23 Dec v5: "बिना संवाद के से बचना"
        return (f"bache ('{text}') '{last}' पर अधूरा छूटा है; '… से बचना' में यह ग़लत हिंदी बनती है "
                "— पूरी चीज़ का नाम लिखिए (जैसे 'बिना सोचे फ़ैसले', 'अनबन')")
    if last.endswith("ना") and last not in BACHE_NOUN_NA:
        return (f"bache ('{text}') '{last}' पर ख़त्म है; '… से बचना' में यह ग़लत हिंदी बनती है "
                f"— '{last[:-2]}ने' जैसा रूप या संज्ञा लिखिए (जैसे 'विवादों में उलझने', 'जल्दबाज़ी')")
    if verbs or good:
        return (f"bache ('{text}') में {'क्रिया/निषेध (' + ', '.join(verbs) + ')' if verbs else 'अच्छी बात (' + ', '.join(good) + ')'}; "
                "bache सिर्फ़ उस चीज़ का नाम हो जिससे बचना है, बिना क्रिया के — जैसे 'जल्दबाज़ी', 'कड़वी बातें', 'उधार का लेन-देन'")
    return None

def _check(data, previous=None):
    """Twelve readings (owner's order: graha → ख़ास → बचें → उपाय). The AI writes only ख़ास (a soft possibility)
    and बचें (what to stay away from); the sky, the upay, the hook and the close come from code."""
    values = data.get("rashi")
    if not isinstance(values, dict) or set(values) != set(SIGNS):
        raise ValueError("Daily horoscope must include each of the twelve signs")
    for sign in SIGNS:
        why = _sign_problem(values[sign])
        if why:
            raise ValueError(f"{sign}: {why}")
        if previous and sign in previous:
            for text in (previous[sign] if isinstance(previous[sign], list) else [previous[sign]]):
                old = _words(text)
                if old and len(_words(_reading(values[sign])) & old) / max(len(old), 1) >= .6:
                    raise ValueError(f"{sign}: too close to yesterday's reading or the style example")
    if len({values[x]["khas"].strip() for x in SIGNS}) < 12 or len({values[x]["bache"].strip() for x in SIGNS}) < 10:
        raise ValueError("Every sign needs its own reading")
    if sum(any(m in values[x]["khas"] for m in SOFT) for x in SIGNS) < 9:
        raise ValueError("Readings sound like promises: use soft words like 'सकता है' or 'संभव' in most of them")
    birthday = data.get("birthday")
    old = (previous or {}).get(BIRTHDAY) or []
    old = old if isinstance(old, list) else [old]
    if not _hindi(birthday, 4, 8) or any(_words(birthday) == _words(o) for o in old):
        birthday = None
    return values, birthday

def whole_khas(text):
    """23 Dec v4: "लाभ का अवसर मिल सकता" was spoken without its "है" — finish a sentence the writer cut short."""
    text = text.strip().rstrip("।.")
    for wrong, right in SPELL.items():
        text = re.sub(rf"(?<![\u0900-\u097F]){wrong}(?![\u0900-\u097F])", right, text)
    return text + " है" if re.search(r"(?:सकता|सकती|सकते|रहा|रही|रहे|संभव|संभावना)$", text) else text

SPELL = {"धर्मिक": "धार्मिक", "परिवारिक": "पारिवारिक", "आर्थीक": "आर्थिक"}   # 23 Dec: words the writer misspelt

def _end(x):
    return x.strip().rstrip("।.!?") + "।"

def nak_fact(p):
    """Spoken 'did you know' about today's nakshatra, from the fixed tables in panchang.py (no AI)."""
    devta = p.get("nak_devta")
    if devta:
        return f"{p['nakshatra']} नक्षत्र के देवता {devta} हैं, और स्वामी ग्रह {p['nak_lord']}।"
    return f"{p['nakshatra']} नक्षत्र के स्वामी ग्रह {p['nak_lord']} हैं।"

def nak_row(p):
    return (f"देवता: {p['nak_devta']} | " if p.get("nak_devta") else "") + f"स्वामी: {p['nak_lord']}"

def previous_readings():
    """Yesterday's readings {sign: text}, downloaded by the workflow (RASHIFAL_PREVIOUS); empty when there are none."""
    import json
    path = os.environ.get("RASHIFAL_PREVIOUS")
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}
    if isinstance(data.get("readings"), dict):
        return {k: v for k, v in data["readings"].items() if (k in SIGNS or k == BIRTHDAY) and isinstance(v, str)}
    return {s["sign"]: s["text"] for s in data.get("short", []) if isinstance(s, dict) and s.get("kind") == "sign" and s.get("sign") in SIGNS}

def plan(day, previous=None):
    """previous: yesterday's readings {sign: text}, so today's never repeat them."""
    p, d, theme, prompt = writer_prompt(day, previous)
    ranges = panchang.sankranti_ranges(d.year)
    return _plan(p, d, theme, prompt, ranges, previous)

def writer_prompt(day, previous=None):
    """The panchang and the exact instructions the AI writer gets for a day."""
    p = panchang.compute(day)
    d = date.fromisoformat(p["date"])
    facts = "\n".join(f"- {s}: चंद्रमा {p['houses'][s]['moon_house']}वें भाव ({HOUSE[p['houses'][s]['moon_house'] - 1]}); "
                      f"स्वामी {p['houses'][s]['lord']} {p['houses'][s]['lord_house']}वें भाव "
                      f"({HOUSE[p['houses'][s]['lord_house'] - 1]}); संतुलन: {balance(p['houses'][s], p['moon_sign'])[0]}" for s in SIGNS)
    theme = BIRTHDAY_THEMES[d.toordinal() % len(BIRTHDAY_THEMES)]
    prompt = (f"आज {p['label']}, {p['vaar']} का दैनिक राशिफल, सरल मधुर हिंदी में। "
              f"पंचांग (गणना से, बदलिए मत): {p['paksha']} {p['tithi']}, {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में"
              + (f" ({' और '.join(p['with_moon'])} के साथ)" if p["with_moon"] else "") + "। "
              f"हर राशि की असली भाव-स्थिति (ग्रह-स्थिति और उपाय हम ख़ुद बोलेंगे; आप केवल नीचे के दो हिस्से लिखिए):\n{facts}\n"
              "दर्शक जानना चाहते हैं: पैसा, नौकरी-तरक्की, व्यापार, प्रेम, विवाह, परिवार, रुके काम, सेहत का ध्यान, नए अवसर, मन की शांति। "
              "केवल JSON लौटाइए: {\"rashi\": {राशि: {\"khas\": ..., \"bache\": ...}}, \"birthday\": ...}। "
              "rashi में ठीक ये बारह हिंदी कुंजियाँ: " + ", ".join(SIGNS) + "। "
              "khas = आज क्या ख़ास हो सकता है, उसी राशि के भाव पर आधारित, 4–8 शब्द, एक ठोस, अपनापन भरी बात "
              "(जैसे 'कोई पुराना दोस्त किस्मत की चाबी बन सकता है'), संभावना की भाषा ('सकता है', 'संभव', 'योग') — पक्का वादा नहीं; "
              "bache = आज किस बुरी आदत या जोखिम से बचें, 2–5 शब्द, बिना क्रिया के (जैसे 'अचानक फ़ैसलों से', 'विवादों में उलझने', 'कड़वी बातें'); वाक्य '… से बचना' बनकर शुद्ध हिंदी लगे; "
              "हर राशि की बात अलग, कोई दो एक जैसी नहीं; राशि का नाम, अंक या अंग्रेज़ी मत लिखिए। "
              f"birthday = आज जिनका जन्मदिन है उनके लिए 4–7 शब्दों का प्रेमपूर्ण शुभ संदेश, विषय: {theme}; कोई भविष्यवाणी नहीं। "
              "मना है: डर, अशुभ, बीमारी की भविष्यवाणी, रत्न, दवा-इलाज, निवेश या कानूनी सलाह, पैसे या नतीजे का पक्का वादा।"
              + ("\nकल के ये संदेश दोहराइए मत:\n" + "\n".join(f"- {k}: {v}" for k, v in previous.items()) if previous else ""))
    ex = example()
    if ex:
        import json
        sample = {"rashi": {k: {f: v[f] for f in ("khas", "bache")} for k, v in ex["rashi"].items()}, "birthday": ex["birthday"]}
        prompt += ("\n\nनीचे एक पूरा नमूना है (किसी और दिन का)। इसकी शैली अपनाइए: छोटी, ठोस, अपनापन भरी बातें, संभावना की भाषा। "
                   "इसके वाक्य या वाक्यांश मत दोहराइए — आज की असली भाव-स्थिति के अनुसार बिल्कुल नया लिखिए।\n"
                   + json.dumps(sample, ensure_ascii=False))
    return p, d, theme, prompt

def _against(day, previous):
    """Yesterday's readings plus the style example's (unless today is the example's own day): never copied."""
    ex = example()
    out = {k: [v] for k, v in (previous or {}).items()}
    if ex and ex.get("date") != day:
        for sign, v in ex["rashi"].items():
            out.setdefault(sign, []).append(_reading(v))
    return out

def fit_slots(lines, seconds, fps=30, max_seconds=None):
    """Each part gets the time its voice needs plus a breath (never under its floor), in whole frames. If the whole
    would pass MAX_SECONDS, only the signs are shortened in proportion (the voice speeds up at most 8 %).
    Changes line["slot"] in place and returns the slots."""
    MAX_SECONDS = max_seconds or globals()["MAX_SECONDS"]
    need = [max(l.get("floor", FLOOR[l["kind"]]), s + BREATH) for l, s in zip(lines, seconds)]   # a line may carry its own floor
    signs = [i for i, l in enumerate(lines) if l["kind"] == "sign"]
    if sum(need) > MAX_SECONDS:            # too long: only the signs give time, in proportion
        rest = sum(n for i, n in enumerate(need) if i not in signs)
        room = MAX_SECONDS - rest
        total = sum(need[i] for i in signs)
        for i in signs:
            need[i] *= room / total
    frames = [math.ceil(n * fps - 1e-6) for n in need]   # never shorter than the voice needs
    if sum(need) > MAX_SECONDS - 1e-6:
        frames[signs[-1]] += round(MAX_SECONDS * fps) - sum(frames)     # exactly MAX_SECONDS in whole frames
    for l, f in zip(lines, frames):
        l["slot"] = f / fps
    over = [(i, s) for i, (l, s) in enumerate(zip(lines, seconds)) if s / (l["slot"] - 0.15) > 1.08]
    if over:
        raise ValueError(f"Rashifal voice is {sum(seconds):.0f}s, too long for {MAX_SECONDS:.0f}s: "
                         + ", ".join(f"line {i} {s:.1f}s" for i, s in over))
    return [l["slot"] for l in lines]

def _bad_signs(data, against=None):
    """Each sign's own problem, plus copies of yesterday or the example, plus promise-like wording beyond 3 signs."""
    values = data.get("rashi") if isinstance(data.get("rashi"), dict) else {}
    bad = {s: why for s in SIGNS if (why := _sign_problem(values.get(s)))}
    for s in SIGNS:
        v = values.get(s)
        close = [t for t in (against or {}).get(s, []) if isinstance(v, dict)
                 and _words(t) and len(_words(_reading(v)) & _words(t)) / len(_words(t)) >= .6]
        if s not in bad and close:     # 23 Dec v13: the writer was never shown what not to repeat, and wrote it again
            bad[s] = f"कल के या नमूने के वाक्य से बहुत मिलता है; बिल्कुल नए शब्द लिखिए, इससे अलग: '{close[0][:90]}'"
    soft_total = sum(1 for s in SIGNS if isinstance(values.get(s), dict) and any(m in str(values[s].get("khas", "")) for m in SOFT))
    hard = [s for s in SIGNS if s not in bad and isinstance(values.get(s), dict) and not any(m in str(values[s].get("khas", "")) for m in SOFT)]
    for s in hard[:max(0, 9 - soft_total)]:
        bad[s] = "पक्के वादे जैसी भाषा; 'सकता है', 'संभव है' या 'योग' जैसे संभावना के शब्द लिखिए"
    return bad

PROOF_WAIT = 61    # seconds: Groq's free per-minute token limit starts afresh before each editor's read

def _proofread(data, sleep=None):
    """23 Dec v4 (Gemini scored 4/10 for "धीरे बढ़ से बचें", "बिना जरूरत के बाधा से बचना"): before anything is
    voiced, the writer reads each sign's two spoken sentences as a Hindi editor would. Returns {sign: why} for the
    ones that are wrong Hindi or make no sense. No Groq key: {} (nothing to ask). Groq there but no readable answer
    after two tries: None — the caller stops, since an unread script is never voiced (23 Dec v5 slipped through)."""
    values = data.get("rashi") if isinstance(data.get("rashi"), dict) else {}
    lines = {s: f"{whole_khas(str(v.get('khas', '')))}। बस {bache_spoken(str(v.get('bache', '')).strip().rstrip('।.'))}।"
             for s, v in values.items() if s in SIGNS and isinstance(v, dict)}
    if not lines:
        return {}
    ask = ("आप हिंदी के संपादक हैं। नीचे हर राशि के दो बोले जाने वाले वाक्य हैं। हर एक को जाँचिए: "
           "(1) व्याकरण और वर्तनी शुद्ध, बोलचाल में स्वाभाविक? (2) अर्थ साफ़ है — पहला वाक्य एक अच्छी संभावना बताए, "
           "और 'बचना' वाली चीज़ सचमुच कोई बुरी आदत या जोखिम हो (बचत, धैर्य, मेहनत जैसी अच्छी चीज़ नहीं)? "
           "ध्यान दें: 'बस … से बचना' बोलचाल का सही और जानबूझकर रखा गया रूप है (दोस्त से बात जैसा) — इस पर न टोकें; "
           "पहला वाक्य '… संभव है' जैसा छोटा वाक्य हो सकता है। "
           "ख़ास में किसी बुरी चीज़ से अच्छा फल न बताया जाए (जैसे 'अस्थिर मन से अवसर खुल सकते हैं' — ग़लत अर्थ)। "
           "कठिन या दफ़्तरी शब्द (जैसे 'पदस्थापना') ग़लती माने जाएँ — गाँव-शहर का हर दर्शक तुरंत समझे, ऐसे आम शब्द चाहिए। "
           "छोटी-मोटी शैली पर नहीं, सिर्फ़ असली ग़लती पर टोकिए: ग़लत विभक्ति (जैसे 'के से'), ग़लत वर्तनी, बेमतलब बात। "
           "ठीक हो तो \"ठीक\"; ग़लत हो तो उसी अर्थ का सुधरा रूप {\"khas\": ..., \"bache\": ...} दीजिए — khas 4–8 शब्द, "
           "संभावना की भाषा ('सकता है', 'संभव है'); bache 2–5 शब्द, बुरी आदत या जोखिम का नाम, बिना क्रिया के। "
           "केवल JSON: {\"rashi\": {राशि: \"ठीक\" या {\"khas\": ..., \"bache\": ...}}}।\n"
           + "\n".join(f"- {k}: {t}" for k, t in lines.items()))
    key = os.environ.get("GROQ_API_KEY")
    if not key:                    # the editor is the free Groq model only; never the paid Sarvam
        print("Proofread skipped (no Groq key)", flush=True)
        return {}
    if _GROQ_DOWN:                 # 23 Dec v6: a key that stopped answering is "unread", never "fine"
        print("Proofread impossible (Groq stopped answering)", flush=True)
        return None
    if sleep is None:
        import time
        sleep = time.sleep
    answer = None
    for attempt in (1, 2):
        sleep(PROOF_WAIT)
        try:
            raw, model = writer.groq(ask, key)
            _keep(f"Groq {model} (proofread)", raw)
            answer = _json_rashi(raw).get("rashi") or {}
            break
        except (ValueError, RuntimeError, OSError) as exc:
            print(f"Proofread failed ({str(exc)[:120]})", flush=True)
    if answer is None:
        return None
    bad = {k: (v if isinstance(v, dict) else f"संपादक: {str(v).strip()[:160]}") for k, v in answer.items()
           if k in lines and (isinstance(v, dict) or (isinstance(v, str) and v.strip() and not v.strip().startswith("ठीक")))}
    if bad:
        print("Proofread flagged " + "; ".join(f"{k}: {v}" for k, v in bad.items()), flush=True)
    return bad

def _edit(data, against=None, rounds=2):
    """23 Dec v7: the editor gives its own corrected lines, not only a complaint ("अति उत्साह" → "अतिउत्साह" had stopped
    the run). A correction that passes the rules is taken as it is (the editor wrote it); a bare complaint, or a
    correction that breaks a rule, goes to one rewrite. Unread (None) stops the run, and so does a rewrite the
    editor never got to read (owner, 22 Dec: "koi bhi galti bardasht nahin")."""
    unread_rewrite = {}
    for _ in range(rounds):
        answer = _proofread(data)
        if answer is None:     # 23 Dec v9: stopping left nothing to watch; the reviewer reads every line before public
            print("EDITOR-UNREAD: Groq gave no answer; every line must be read by hand before public", flush=True)
            return data
        unread_rewrite = {}
        for k, v in answer.items():
            if isinstance(v, dict) and not _sign_problem(v):
                data["rashi"][k] = {"khas": str(v["khas"]).strip(), "bache": str(v["bache"]).strip()}
                print(f"Editor corrected {k}: {data['rashi'][k]}", flush=True)
            else:
                unread_rewrite[k] = v if isinstance(v, str) else f"संपादक का सुधार नियम तोड़ता है: {_sign_problem(v)}"
        if unread_rewrite:
            data = _repair(data, against, extra=unread_rewrite)
        else:
            return data
    if unread_rewrite:
        print("EDITOR-FLAGGED (read these by hand before public): "
              + "; ".join(f"{k}: {v}" for k, v in unread_rewrite.items()), flush=True)
    return data

def _repair(data, against=None, tries=1, extra=None):
    """Ask the writer to rewrite only the signs that break a rule (three options each), and merge them in.
    ``extra`` adds signs the proofread flagged; their new options must pass the rules too."""
    for _ in range(tries):
        bad = {**(extra or {}), **_bad_signs(data, against)}
        if not bad or not isinstance(data.get("rashi"), dict) or not data["rashi"]:
            return data
        print("Rewriting " + "; ".join(f"{k}: {why}" for k, why in bad.items()), flush=True)
        ask = ("इन राशियों के khas और bache दोबारा लिखिए (बाक़ी सब वैसा ही रहेगा): khas 4–8 शब्द, संभावना की भाषा "
               "('सकता है', 'संभव है'), पूरा वाक्य; bache 2–5 शब्द, किसी बुरी आदत या जोखिम का नाम, बिना क्रिया के ('… से बचना' बनकर शुद्ध हिंदी); कोई अंक, अंग्रेज़ी, डर या पक्का वादा नहीं। "
               "हर राशि के लिए तीन विकल्प। केवल JSON: {\"rashi\": {राशि: [{\"khas\": ..., \"bache\": ...}, ...]}}।\n"
               + "\n".join(f"- {k} (समस्या: {why}): {_reading(data['rashi'].get(k) or {})}" for k, why in bad.items()))
        try:
            fixed = _ask(ask).get("rashi") or {}
        except (ValueError, RuntimeError) as exc:      # a failed repair leaves the sign as it is; _check decides
            print(f"Repair failed ({str(exc)[:120]})", flush=True)
            continue
        for k, options in fixed.items():
            if k not in bad:
                continue
            options = options if isinstance(options, list) else [options]
            options = [o for o in options if isinstance(o, dict)]
            options.sort(key=lambda o: not any(m in str(o.get("khas", "")) for m in SOFT))   # soft wording first
            for o in options:
                if not _sign_problem(o):
                    data["rashi"][k] = {"khas": o["khas"], "bache": o["bache"]}
                    break
    return data

def _plan(p, d, theme, prompt, ranges, previous):
    against = _against(p["date"], previous)
    own = example()
    if own and own.get("date") == p["date"]:   # the hand-written script for this day: no AI call at all
        print("Rashifal script: hand-written example (no AI call)", flush=True)
        import copy
        source = "hand-written"
        values, birthday = _check(copy.deepcopy(own), against)
        upay = {s: own["rashi"][s].get("upay") or upay_for(s, d) for s in SIGNS}
    else:
        try:
            data = _ask(prompt)
        except ValueError:           # a reply without JSON: ask once more, it is the only way forward
            data = _ask(prompt + "\nकेवल JSON लौटाइए, कोई और पाठ नहीं।")
        source = ", ".join(dict.fromkeys(w for w, _ in CALLS)) or "ai"
        data = _repair(data, against)                       # the rules first, then a Hindi editor's read
        data = _edit(data, against)
        data = _repair(data, against, tries=3)        # what the editor's lines may have broken (copies, length)
        values, birthday = _check(data, against)
        upay = {s: upay_for(s, d) for s in SIGNS}
    hook, card = hook_line(p)
    close, best = close_line(p)
    birthday = birthday or BIRTHDAY_LINES[d.toordinal() % len(BIRTHDAY_LINES)]
    signs = {}
    for sign in SIGNS:
        v, h = values[sign], p["houses"][sign]
        sky = graha_line(sign, h, p["with_moon"])
        items, label = strip(h, p["moon_sign"])
        khas, bache = whole_khas(v["khas"].translate(PLAIN)), v["bache"].translate(PLAIN).strip().rstrip("।.")
        # owner: casual, like talking to a friend — "मेष वालों, … बस … से बचना। उपाय है …" (one flowing sentence: "उपाय?" sounded abrupt) (a comma, not "!", keeps it in 179 s)
        parts = SIGN_WAYS[turn(d, len(SIGN_WAYS), SIGNS.index(sign))](sign, sky_short(sign, h), khas, bache, upay[sign])
        if sign in best:
            parts[0] = MARKS[turn(d, len(MARKS), SIGNS.index(sign))].format(sign=sign, sky=sky_short(sign, h))
        signs[sign] = dict(kind="sign", sign=sign, sky=sky, strip=items, balance=label, khas=khas, bache=bache, upay=upay[sign],
                           bhav=tone(label), nak=p["nakshatra"], letters=panchang.NAME_LETTERS[sign], dates=ranges[sign],
                           graha=panchang.LORD[SIGNS.index(sign)], spoken=parts, text=" ".join(parts), slot=FLOOR["sign"])
    tail = close_tail(p)
    lead = close.split(tail)[0].strip()
    basis = ("संतुलन का आधार: चंद्र गोचर (1, 3, 6, 7, 10, 11वाँ भाव शुभ) और राशि-स्वामी की स्थिति (6, 8, 12वाँ भाव कमज़ोर)। "
             "उपाय परंपरा में प्रचलित, सरल और स्वैच्छिक हैं।\n\n" + english_line(p["date"]))
    head = (f"{p['label']}, {p['vaar']} — {p['paksha']} {p['tithi']}" + (f" ({p['parv_name']})" if p["parv"] else "") +
            f", {p['nakshatra']} नक्षत्र, चंद्रमा {p['moon_sign']} राशि में"
            + (f" ({', '.join(p['with_moon'])} के साथ)" if p["with_moon"] else "") + "।\n" + "क्या आप जानते हैं? " + nak_fact(p))
    day_head = headline(p)
    out = dict(continuity=p["label"], writer=source, headline=list(day_head[:2]), sources=[], long=[],
               disclosure="परंपरा और पंचांग पर आधारित, मनोरंजन हेतु; सटीक फल जन्म-कुंडली से देखा जाता है।",
               panchang={k: p[k] for k in ("date", "label", "vaar", "paksha", "tithi", "parv", "nakshatra", "moon_sign", "with_moon")},
               parts=[], readings={**{x: _reading(values[x]) for x in SIGNS}, BIRTHDAY: birthday},
               pinned_comment="🙏 आपकी राशि कौन-सी है? कमेंट में लिखिए — और बताइए आज का दिन कैसा रहा।")
    for n, (key, part_signs, span, other) in enumerate(PARTS, 1):
        # owner: two Shorts, six signs each, so every sign is spoken in full (graha → ख़ास → बचें → उपाय)
        many = len(PARTS) > 1
        scenes = [dict(kind="hook", title=card[0], sub=f"भाग {n}: {span}" if many else card[1], head=list(day_head[:2]),
                       text=f"{hook} भाग {NUMBER[n - 1]}: {span}।" if many else hook, bhav="उत्साह", slot=FLOOR["hook"])]
        scenes += [dict(signs[s]) for s in part_signs]
        if part_signs == SIGNS:                      # the full Short: two bridges keep people listening
            for i in BRIDGE_AT:
                add_bridge(scenes[1 + i], bridge(p, i, best, birthday=n == len(PARTS)))
        if n == len(PARTS):
            scenes.append(dict(kind="birthday", title=BIRTHDAY_OPEN, sub=BIRTHDAY_WISH, line=_end(birthday), theme=theme, bhav="प्रेम",
                               text=f"जन्मदिन की हार्दिक शुभकामनाएँ! {_end(birthday)}", short_text="जन्मदिन की हार्दिक शुभकामनाएँ!",
                               slot=FLOOR["birthday"]))
        scenes.append(dict(kind="end", bhav="अपनापन", title="आपका दिन मंगलमय हो",
                           rows=[f"आज ख़ास: {_join(best)}" if len(best) <= 4 else f"{p['nakshatra']} नक्षत्र — " + nak_row(p)]
                                + ([f"{other} — भाग {2 if n == 1 else 1} में"] if many else []) + ["अपनी राशि कमेंट करें", p["jaykara"] + "!"],
                           text=f"{lead} {other}, भाग {NUMBER[1 if n == 1 else 0]} में। {tail}" if many else close, slot=FLOOR["end"]))
        for i, x in enumerate(scenes):
            x.update(image=f"@{key}-{i}", mood="normal", text=say(x["text"]), say_as=say_as(x))
            if x["kind"] in ("sign", "end", "hook"):   # owner (22 Dec): no picture over 8 s; 23 Dec: the opening changes too
                x.update(image2=f"@{key}-{i}-two", switches=switch_shares(x))
            if x.get("short_text"):
                x["short_text"] = say(x["short_text"])
        title = (f"आज का राशिफल {p['label']} भाग {n} ({span}) | {p['nakshatra']} नक्षत्र" if many else
                 f"{day_head[1]} | आज का राशिफल {p['label']} | Aaj Ka Rashifal")
        desc = (head + "\n\n" + "\n".join(f"{SYMBOLS[s['sign']]} {s['sign']} ({s['balance']}): {s['sky']}। ख़ास: {s['khas']}। "
                                           f"बचें: {s['bache']}। उपाय: {s['upay']}।" for s in scenes if s["kind"] == "sign")
                + (f"\n\n🎂 जन्मदिन विशेष: {BIRTHDAY_WISH} {_end(birthday)}" if n == len(PARTS) else "")
                + (f"\n\n{other} का राशिफल: भाग {2 if n == 1 else 1} देखें।" if many else "") + "\n\n" + basis)
        out[key] = scenes
        out["parts"].append(dict(file=f"{key}.mp4", key=key, title=_cut(title), short_title=_cut(title), signs=list(part_signs),
                                 description=desc))
    if LUCKY:
        lucky_part(out, p, signs, head, basis)
    for n, sign in enumerate(rashi_signs(p), 1):
        rashi_part(out, p, signs, sign, n, basis)
    first = out["parts"][0]
    out.update(title=first["title"], short_title=first["title"], description=first["description"])
    return out

def lucky_signs(p):
    """The signs where both traditional rules are good today ("शुभ", the same rule as the close), best moon house
    first, at most three. Never padded: on a day with fewer, the Short says the true number."""
    best = [s for s in SIGNS if balance(p["houses"][s], p["moon_sign"])[0] == "शुभ"]
    best.sort(key=lambda s: LUCKY_ORDER.index(p["houses"][s]["moon_house"]))
    return best[:3]

# 22 Dec full watch: the lucky Short opened on 9 s of a still chart; now a question of about 3 s, then the first sign
# (the moon's sign stays on the card).
# 23 Dec full watch: still 6 s on one card — now about 3 s; the question stays on screen, not spoken.
LUCKY_WAYS = ("{what} कौन-सी?",
              "आज किन {count} पर ख़ास कृपा?",
              "{what}!")
# Owner (20 Dec): end on a comment call ("कमेंट में जय श्री राम / राधे राधे"), not "सब्सक्राइब करें".
# owner (22 Dec) + review: the lucky Short's call screen was 8 s (28–36 s); one short line keeps it near 3.5 s
# 23 Dec full watch: the call still held 6 s (a 5.5 s line) — now one short line; the screen carries the rest.
LUCKY_END = ("कमेंट करें, {jay}!",
             "कमेंट में लिखें, {jay}!",
             "कमेंट कीजिए — {jay}!")
LUCKY_END_SLOT = 3.5

def comment_jay(p):
    """The one jaykara viewers are asked to comment: the parv's, else the day's main one (e.g. "जय श्री हरि")."""
    return p["jaykara"].split("!")[0].split(",")[-1].strip()

def brief(scene):
    """A sign for the ≤55 s lucky Short: the sign's name, the good news and the upay. The planets stay on the card; they and
    the "बचें" part are spoken in the full video (15 Dec: with the planets spoken it was 55 s even at the fastest pace)."""
    _, khas, _, upay = scene["spoken"]
    spoken = [f"{scene['sign']} वालों,", khas.rstrip(" ,") + "।", upay]
    return dict(scene, spoken=spoken, text=" ".join(spoken), brief=True)

def _cut(title, limit=95):
    """At most `limit` characters, never ending inside a word (21 Dec: "… | भरणी नक्षत" went up cut mid-word)."""
    if len(title) <= limit:
        return title
    return title[:limit].rsplit(" ", 1)[0].rstrip(" |,—-")


def english_line(day):
    """What people also type in English (top Rashifal titles carry both, 20 Dec review)."""
    d = date.fromisoformat(day)
    return f"Aaj Ka Rashifal {d.day} {d.strftime('%B')} {d.year} | Today Horoscope in Hindi | Mesh se Meen Rashi"


def lucky_part(out, p, signs, head, basis):
    """Owner: a short daily Short, "आज की 3 भाग्यशाली राशियाँ", that sends viewers to the full video.
    No Short on a day without a "शुभ" sign."""
    best = [s for s in SIGNS if s in lucky_signs(p)]
    if not best:
        return
    n = len(best)
    what = f"आज की {NUMBER[n - 1]} भाग्यशाली राशियाँ" if n > 1 else "आज की भाग्यशाली राशि"
    shown = f"आज की {n} भाग्यशाली राशियाँ" if n > 1 else "आज की भाग्यशाली राशि"
    question = "क्या आपकी राशि इनमें है?" if n > 1 else "क्या यह आपकी राशि है?"
    line1 = headline(p, previous=False)[0]
    scenes = [dict(kind="hook", title=shown, sub=f"{p['nakshatra']} नक्षत्र", head=[line1, f"{shown} — {question}"], bhav="उत्साह", slot=FLOOR["hook"],
                   text=LUCKY_WAYS[turn(p, len(LUCKY_WAYS))].format(what=what, moon=p["moon_sign"], q=question,
                                                                     count=f"{NUMBER[n - 1]} राशियों" if n > 1 else "एक राशि"))]
    scenes += [brief(signs[s]) for s in best]
    scenes.append(dict(kind="end", bhav="अपनापन", title="बाकी राशियों का हाल?",
                       rows=["आज की पूरी वीडियो में", "कमेंट में लिखें:", comment_jay(p) + "!"], slot=LUCKY_END_SLOT, floor=LUCKY_END_SLOT,
                       text=LUCKY_END[turn(p, len(LUCKY_END))].format(jay=comment_jay(p))))
    for i, x in enumerate(scenes):
        x.update(image=f"@lucky-{i}", mood="normal", text=say(x["text"]), say_as=say_as(x))
        if x["kind"] in ("hook", "sign"):   # 23 Dec: the opening turns into the wheel; v12: each sign 8 s on one picture → its graha too
            x.update(image2=f"@lucky-{i}-two", switches=switch_shares(x))
    title = f"{shown} | आज का राशिफल {p['label']} | Aaj Ka Rashifal"
    desc = (head + "\n\n" + "\n".join(f"{SYMBOLS[s['sign']]} {s['sign']}: {s['sky']}। ख़ास: {s['khas']}। उपाय: {s['upay']}।"
                                       for s in scenes if s["kind"] == "sign")
            + "\n\nबाकी राशियों का पूरा हाल: आज की पूरी वीडियो देखें।\n\n" + basis)
    out["lucky"] = scenes
    out["parts"].append(dict(file="lucky.mp4", key="lucky", lucky=True, title=_cut(title), short_title=_cut(title), signs=best,
                             description=desc, headline=[line1, f"{shown} — {question}"]))

RASHI_MAX = 30.0      # 23 Dec channel review: one-sign 15–25 s Shorts win on small channels (Khushi Motwani, Shakti Shanti)
CAUTION = ("धैर्य रखें", "सावधानी + साथ", "मन संभालें")

def rashi_signs(p):
    """Two signs a day for one-sign Shorts: one with a "शुभ" day and one that should be careful (the "सावधान" titles
    pull viewers), turned with the date so every sign comes up within days and yesterday's pair is not repeated."""
    labels = {s: balance(p["houses"][s], p["moon_sign"])[0] for s in SIGNS}
    good = [s for s in SIGNS if labels[s] == "शुभ"] or list(SIGNS)
    careful = [s for s in SIGNS if labels[s].startswith(CAUTION)] or [s for s in SIGNS if labels[s] != "शुभ"] or list(SIGNS)
    first = good[turn(p, len(good))]
    rest = [s for s in careful if s != first] or [s for s in SIGNS if s != first]
    return [first, rest[turn(p, len(rest), 5)]]

def rashi_part(out, p, signs, sign, n, basis):
    """One sign's ≤30 s Short: the question with the sign and the date (about 3 s), the whole reading (planets, ख़ास,
    बचें, उपाय) with its picture changing, and a 3.5 s comment call."""
    key = f"rashi{n}"
    good = balance(p["houses"][sign], p["moon_sign"])[0] == "शुभ"
    question = f"{p['spoken_date']} कैसा रहेगा?" if good else f"{p['spoken_date']} को किस बात से बचें?"
    line1 = headline(p, previous=False)[0]
    scenes = [dict(kind="hook", title=f"{sign} राशि", sub=p["label"], head=[line1, f"{sign} राशि — {question}"], bhav="उत्साह",
                   slot=FLOOR["hook"], text=f"{sign} राशि वालों, {question}")]
    card = dict(signs[sign])        # the hook already named the sign: the reading starts with its planets
    spoken = list(card.get("plain_spoken") or card["spoken"])
    at = spoken[0].find("चंद्र")
    spoken[0] = spoken[0][at:] if at > 0 else spoken[0]
    card.update(spoken=spoken, text=" ".join(spoken), bridge=None)
    scenes.append(card)
    scenes.append(dict(kind="end", bhav="अपनापन", title="बाकी राशियों का हाल?", rows=["आज की पूरी वीडियो में", "कमेंट में लिखें:",
                       comment_jay(p) + "!"], slot=LUCKY_END_SLOT, floor=LUCKY_END_SLOT,
                       text=LUCKY_END[turn(p, len(LUCKY_END), n)].format(jay=comment_jay(p))))
    for i, x in enumerate(scenes):
        x.update(image=f"@{key}-{i}", mood="normal", text=say(x["text"]), say_as=say_as(x))
        if x["kind"] in ("hook", "sign"):
            x.update(image2=f"@{key}-{i}-two", switches=switch_shares(x))
    v = signs[sign]
    title = (f"{sign} राशि वालों, {p['spoken_date']} कैसा रहेगा? 🙏 | आज का राशिफल" if good else
             f"{sign} राशि वालों, {p['spoken_date']} को किस बात से बचें? | आज का राशिफल")
    desc = (f"{SYMBOLS[sign]} {sign} राशि — {p['label']}\n{v['sky']}।\nख़ास: {v['khas']}।\nबचें: {v['bache']}।\nउपाय: {v['upay']}।"
            "\n\nबाकी राशियों का पूरा हाल: आज की पूरी वीडियो देखें।\n\n" + basis)
    out[key] = scenes
    out["parts"].append(dict(file=f"{key}.mp4", key=key, lucky=True, rashi=True, title=_cut(title), short_title=_cut(title),
                             signs=[sign], description=desc, headline=[line1, f"{sign} राशि — {question}"]))

# ---------- cards (1080×1920, pravachan style) ----------
def _font(n):
    return ImageFont.truetype(FONT, n)

def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def missing_glyphs(text):
    """Characters the card font cannot draw (would render as boxes)."""
    cmap = _cmap()
    return sorted({ch for ch in text if not ch.isspace() and ord(ch) not in cmap and ch not in "‌‍"})

_CMAP = None
def _cmap():
    global _CMAP
    if _CMAP is None:
        from fontTools.ttLib import TTFont
        _CMAP = set(TTFont(FONT).getBestCmap())
    return _CMAP

# The solar system behind every card (owner: "saurmandal piche saaf dikhe"): sun, tilted orbits, shaded planets.
PLANETS = (("#b5b5b5", 13), ("#e8c58a", 18), ("#4f8fd8", 19), ("#d0523a", 15), ("#d9a066", 40), ("#e3c98c", 32), ("#7fd0e0", 24))
SUN_AT = {"sign": (540, 560), "hook": (540, 400), "panchang": (540, 400), "birthday": (540, 400), "end": (540, 400)}

def _sphere(size, color, light=(.35, .3)):
    import numpy as np
    yy, xx = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1
    r = np.sqrt(xx ** 2 + yy ** 2)
    shade = np.clip(1.15 - np.sqrt((xx + light[0]) ** 2 + (yy + light[1]) ** 2) * .75, .18, 1.15)[..., None]
    rgb = np.clip(np.array(_hex(color)) * shade, 0, 255)
    alpha = (np.clip((1 - r) * size / 2, 0, 1) * 255)[..., None]
    return Image.fromarray(np.concatenate([rgb, alpha], -1).astype("uint8"), "RGBA")

def _base(c1, c2, seed, kind="sign"):
    import numpy as np
    cx, cy = SUN_AT.get(kind, (540, 560))
    yy, xx = np.mgrid[0:1920, 0:1080]
    r = np.sqrt(((xx - cx) / 950) ** 2 + ((yy - cy) / 1250) ** 2).clip(0, 1)[..., None]
    space = np.array(_hex("#05071a"))
    glow = np.array(_hex(c2)) * .85 + np.array(_hex(c1)) * .15
    im = Image.fromarray((glow * (1 - r) ** 1.6 + space * (1 - (1 - r) ** 1.6)).astype("uint8")).convert("RGBA")
    rng = np.random.default_rng(seed)
    stars = Image.new("RGBA", im.size)
    g = ImageDraw.Draw(stars)
    for _ in range(260):
        x, y, s = rng.uniform(0, 1080), rng.uniform(0, 1920), rng.choice((1, 1, 1.5, 2, 3))
        g.ellipse((x - s, y - s, x + s, y + s), fill=(255, 245, 225, int(rng.uniform(90, 230))))
    im.alpha_composite(stars.filter(ImageFilter.GaussianBlur(.6)))
    # orbits, drawn at 2× for smooth lines; planets fixed so every card shows the same sky
    k = 2
    orbits = Image.new("RGBA", (1080 * k, 1920 * k))
    o = ImageDraw.Draw(orbits)
    radii = (215, 275, 345, 420, 520, 640, 760)
    for rad in radii:
        rx, ry = rad * k, rad * .42 * k
        o.ellipse((cx * k - rx, cy * k - ry, cx * k + rx, cy * k + ry), outline=(255, 222, 160, 120), width=3 * k)
    im.alpha_composite(orbits.resize(im.size, Image.LANCZOS))
    sun = Image.new("RGBA", im.size)
    sd = ImageDraw.Draw(sun)
    for rad, a in ((260, 40), (200, 60), (150, 90), (115, 140)):
        sd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(255, 190, 70, a))
    im.alpha_composite(sun.filter(ImageFilter.GaussianBlur(40)))
    if kind != "sign":   # the sign card puts its medallion in the sun's place
        im.alpha_composite(_sphere(150, "#ffcf5a", (0, 0)), (cx - 75, cy - 75))
    angles = (200, 320, 35, 250, 140, 225, 60)
    for (color, size), rad, ang in zip(PLANETS, radii, angles):
        t = math.radians(ang)
        x, y = cx + rad * math.cos(t), cy + rad * .42 * math.sin(t)
        halo = Image.new("RGBA", im.size)
        ImageDraw.Draw(halo).ellipse((x - size * 1.8, y - size * 1.8, x + size * 1.8, y + size * 1.8), fill=_hex(color) + (70,))
        im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(12)))
        if color == "#e3c98c":   # शनि's ring
            ring = Image.new("RGBA", (int(size * 5.2), int(size * 2)))
            ImageDraw.Draw(ring).ellipse((0, 0, ring.width - 1, ring.height - 1), outline=(240, 220, 170, 210), width=5)
            im.alpha_composite(ring, (int(x - ring.width / 2), int(y - ring.height / 2)))
        im.alpha_composite(_sphere(size * 2, color), (int(x - size), int(y - size)))
    return im.convert("RGB")

def _medallion(im, symbol, cx, cy, rad=185, size=250, font=SYMBOL_FONT):
    """The sign's symbol (or ॐ, with font=FONT), large, in a glowing golden disc at the centre of the solar system."""
    glow = Image.new("RGBA", im.size)
    ImageDraw.Draw(glow).ellipse((cx - rad - 40, cy - rad - 40, cx + rad + 40, cy + rad + 40), fill=(255, 200, 90, 150))
    im.paste(glow.filter(ImageFilter.GaussianBlur(35)), (0, 0), glow.filter(ImageFilter.GaussianBlur(35)))
    disc = _sphere(rad * 2, "#f6b93b", (.25, .3))
    im.paste(disc, (cx - rad, cy - rad), disc)
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(255, 245, 210, 255), width=6)
    d.ellipse((cx - rad + 18, cy - rad + 18, cx + rad - 18, cy + rad - 18), outline=(120, 50, 0, 200), width=3)
    d.text((cx, cy + 8 * size / 250), symbol, font=ImageFont.truetype(font, size), fill="#5a1a00", anchor="mm",
           stroke_width=4, stroke_fill="#fff1c9")

def _text(d, xy, s, size, fill="white", stroke=0):
    s = s.translate(PLAIN)
    bad = missing_glyphs(s)
    if bad:
        raise ValueError(f"Card font lacks {bad!r} in {s!r}")
    d.text(xy, s, font=_font(size), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill="#00000099")

def _wrap(d, s, size, width):
    out, line = [], ""
    for w in s.split():
        if line and d.textlength(line + " " + w, font=_font(size)) > width:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    return out + ([line] if line else [])

def _fit(d, s, size, width, max_rows, low=34):
    rows = _wrap(d, s, size, width)
    while len(rows) > max_rows and size > low:
        size -= 4
        rows = _wrap(d, s, size, width)
    return rows, size

def _header(d, label, vaar):
    _text(d, (540, 200), "आज का राशिफल", 56, "#ffe3a3", 3)
    _text(d, (540, 268), f"{label} — {vaar}", 38, "#fff3d6", 2)

def _footer(d, both=True):
    lines = FOOTER if both else FOOTER[1:]
    for k, line in enumerate(lines):
        _text(d, (540, 1700 - 50 * (len(lines) - 1 - k)), line, 28, "#f3e6cc")

def _box_rows(d, rows, top, size=44):
    items = [_fit(d, row, size, 820, 2) for row in rows]
    step, gap = size + 22, 46
    height = 80 + sum(step * len(lines) for lines, _ in items) + gap * (len(items) - 1)
    d.rounded_rectangle((90, top, 990, top + height), 40, fill=(10, 8, 30, 175))
    y = top + 40 + step / 2
    for lines, s in items:
        for l in lines:
            _text(d, (540, y), l, s, "white")
            y += step
        y += gap

CX = 500   # text centre: everything stays in x 60–940, clear of the Shorts like/comment column

def _ctext(d, y, s, size, fill="white", stroke=2):
    _text(d, (CX, y), s, size, fill, stroke)

def date_row(label, vaar, nak=None):
    return f"{vaar} | {label}" + (f" | {nak} नक्षत्र" if nak else "")

GOOD, CARE = "#7ee08a", "#ffb74d"
BACHE_PX, UPAY_PX = (50, 36), (48, 34)     # (size, smallest when a long line must shrink)

def sign_overlay_parts(scene, label, vaar):
    """The sign's text in the order the voice reaches it (owner: graha → ख़ास → बचें → उपाय) — each an RGBA layer:
    base (shade, gold symbol, date | day | nakshatra, big sign name), the day's sky strip with its balance, ख़ास,
    बचें, उपाय. Everything stays in the Shorts safe zone (x 60–940, y 160–1545)."""
    base = Image.new("RGBA", (1080, 1920))
    shade = Image.new("RGBA", (1080, 1920))
    ImageDraw.Draw(shade).rectangle((0, 1100, 1080, 1920), fill=(4, 4, 20, 115))   # lighter: the chakra shows behind the text
    base.alpha_composite(shade.filter(ImageFilter.GaussianBlur(40)))
    _medallion(base, SYMBOLS[scene["sign"]], 190, 420, rad=105, size=150)
    d = ImageDraw.Draw(base, "RGBA")
    row, size = _fit(d, date_row(label, vaar, scene.get("nak")), 40, 860, 1, 28)
    _ctext(d, 190, row[0], size, "#ffe3a3", 3)
    _ctext(d, 1090, scene["sign"] + " राशि", 104, "white", 6)
    sky = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(sky, "RGBA")
    d.rounded_rectangle((60, 1155, 940, 1280), 30, fill=(12, 10, 40, 215), outline=(255, 205, 110, 200), width=2)
    items = [(t, GOOD if ok else CARE) for t, ok in scene["strip"]]
    f = _font(36)
    widths = [d.textlength(t, font=f) for t, _ in items]
    x = CX - (sum(widths) + 44 * len(items) + 30 * (len(items) - 1)) / 2
    for (t, col), w in zip(items, widths):
        d.ellipse((x, 1182, x + 28, 1210), fill=col, outline="white", width=2)
        _text(d, (x + 44 + w / 2, 1196), t, 36, "white", 2)
        x += 44 + w + 30
    _ctext(d, 1247, "संतुलन: " + scene["balance"], 38, "#ffe3a3", 2)
    khas = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(khas, "RGBA")
    d.rounded_rectangle((60, 1296, 940, 1404), 30, fill=(20, 8, 40, 210), outline=(126, 224, 138, 220), width=3)
    rows, size = _fit(d, "ख़ास: " + scene["khas"], 46, 830, 2, 34)
    for k, l in enumerate(rows):
        _ctext(d, 1350 + (k - (len(rows) - 1) / 2) * (size + 10), l, size, "#f2fff0", 2)
    bache = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(bache, "RGBA")
    # 23 Dec full watch: 40/38 px बचें/उपाय were hard to read on a phone
    b, bs = _fit(d, "बचें: " + scene["bache"], BACHE_PX[0], 860, 1, BACHE_PX[1])
    _ctext(d, 1446, b[0], bs, CARE, 2)
    upay = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(upay, "RGBA")
    up, us = _fit(d, "उपाय: " + scene["upay"], UPAY_PX[0], 860, 1, UPAY_PX[1])
    _ctext(d, 1506, up[0], us, "#ffe3a3", 2)
    return [("base", base), ("sky", sky), ("khas", khas), ("bache", bache), ("upay", upay)]

PICTURE_CHARS = 80   # about 7 s of voice: a sign longer than this changes picture again (a bridge makes it longer)

def switch_shares(scene):
    """Where the sign changes picture, as shares of its spoken text: equal pieces of at most about 7 s, at least two
    (owner, 22 Dec: one picture held 10–16 s). The pictures alternate: the sign's artwork, its graha, the artwork..."""
    n = max(2, math.ceil(len(scene["text"]) / PICTURE_CHARS))
    return [round(k / n, 3) for k in range(1, n)]

def reveal_times(scene, spoken):
    """When each layer appears: at the start of the spoken part it belongs to (by its share of the text)."""
    lengths = [len(x) for x in scene["spoken"]]
    starts = [sum(lengths[:k]) / sum(lengths) * spoken for k in range(len(lengths))]
    return [0.0, min(1.0, .35 * starts[1])] + starts[1:]

def sign_overlay(scene, label, vaar):
    im = Image.new("RGBA", (1080, 1920))
    for _, layer in sign_overlay_parts(scene, label, vaar):
        im.alpha_composite(layer)
    return im

def birthday_parts(scene, label, vaar):
    """Birthday special text (module 25): the big question, then the wish, then today's message."""
    title = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(title, "RGBA")
    _ctext(d, 190, date_row(label, vaar), 40, "#ffe3a3", 3)
    rows, size = _fit(d, scene["title"], 88, 860, 1, 60)
    for k, l in enumerate(rows):
        _ctext(d, 340 + k * (size + 18), l, size, "#ffe9a8", 6)
    wish = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(wish, "RGBA")
    rows, size = _fit(d, scene["sub"], 62, 860, 2, 44)
    for k, l in enumerate(rows):
        _ctext(d, 1210 + k * (size + 14), l, size, "white", 5)
    msg = Image.new("RGBA", (1080, 1920))
    d = ImageDraw.Draw(msg, "RGBA")
    d.rounded_rectangle((60, 1330, 940, 1480), 34, fill=(60, 10, 40, 210), outline=(255, 205, 110, 230), width=3)
    rows, size = _fit(d, scene["line"], 50, 820, 2, 36)
    for k, l in enumerate(rows):
        _ctext(d, 1405 + (k - (len(rows) - 1) / 2) * (size + 12), l, size, "#fff6dc", 2)
    return [("title", title), ("wish", wish), ("message", msg)]

def _cover_band(path, label, vaar, lines, top=1250):
    """Hook and close: the owner's cover, a little smaller so nothing of it is hidden, and below it a gold-bordered
    band with the lines of text and the date (all inside the Shorts safe zone)."""
    from PIL import ImageOps, ImageEnhance
    with Image.open(COVER) as src:
        art = src.convert("RGB")
    im = ImageEnhance.Brightness(ImageOps.fit(art, (1080, 1920)).filter(ImageFilter.GaussianBlur(28))).enhance(.4)
    small = art.resize((880, round(art.height * 880 / art.width)), Image.LANCZOS)
    im.paste(small, ((1080 - 880) // 2, top - small.height - 20))
    d = ImageDraw.Draw(im, "RGBA")
    lines = lines + [(f"{label} — {vaar}", 36, "#ffd98a")]
    fitted = [_fit(d, text, size, 820, 2, 32) + (fill,) for text, size, fill in lines]
    h = 50 + sum((s + 14) * len(r) for r, s, _ in fitted) + 16 * (len(fitted) - 1)
    d.rounded_rectangle((60, top, 940, top + h), 40, fill=(70, 10, 20, 240), outline=(255, 205, 110, 255), width=5)
    y = top + 25
    for rows, size, fill in fitted:
        for l in rows:
            _ctext(d, y + (size + 14) / 2, l, size, fill, 3)
            y += size + 14
        y += 16
    im.save(path, quality=93)
    return path

def _head_rows(d, question, size, width, low):
    """The headline in at most two rows: the sky event on one, the question on the other (split at "—")."""
    if " — " in question:
        head, ask = question.split(" — ", 1)
        size = max(low + 8, size - 8) if len(question) > 60 else size     # long lines: a little smaller, then wrap
        while size > low and max(d.textlength(head, font=_font(size)), d.textlength(ask, font=_font(size))) > width:
            size -= 4                                     # two rows at most: they never reach the scene below
        return [head] + _wrap(d, ask, size, width), size
    return _fit(d, question, size, width, 2, low)

def wheel_parts(scene, label, vaar):
    """Hook and close text over the turning wheel (owner: less deity imagery, only a small ॐ):
    [(layer, start as a share of the spoken time)], all inside the Shorts safe zone (x 60–940, y 160–1545)."""
    def layer():
        im = Image.new("RGBA", (1080, 1920))
        return im, ImageDraw.Draw(im, "RGBA")
    top, d = layer()
    shade = Image.new("RGBA", (1080, 1920))
    ImageDraw.Draw(shade).rectangle((0, 1190, 1080, 1600), fill=(4, 4, 24, 105))
    top.alpha_composite(shade.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(top, "RGBA")
    if scene.get("head"):          # owner: the day's own question, big, on the first frame people see
        line1, question = scene["head"]
        day = line1.replace("आज ", "", 1) + ("" if vaar in line1 else f", {vaar}")
        _ctext(d, 190, f"ॐ  आज का राशिफल | {day}", 36, "#ffcf6e", 3)
        rows, size = _head_rows(d, question, 70, 840, 44)
        for k, l in enumerate(rows):
            _ctext(d, 262 + k * (size + 12) + (0 if len(rows) > 1 else 20), l, size, "#fff27a", 7)
    else:
        _ctext(d, 200, "ॐ", 58, "#ffcf6e", 3)
        _ctext(d, 274, "आज का राशिफल", 66, "#ffe3a3", 5)
        _ctext(d, 344, f"{vaar} | {label}", 38, "#fff3d6", 3)
    out = [(top, 0.0)]
    title, d = layer()
    if scene["kind"] == "hook":
        rows, size = _fit(d, scene["title"], 92, 860, 1, 60)
        _ctext(d, 1265, rows[0], size, "#ffe3a3", 6)
        sub, d2 = layer()
        rows, size = _fit(d2, scene["sub"], 46, 840, 2, 34)
        y = 1385
        d2.rounded_rectangle((70, y - 40, 930, y - 40 + 80 + (size + 14) * (len(rows) - 1) + 10), 36,
                             fill=(70, 10, 40, 200), outline=(255, 205, 110, 230), width=4)
        for k, l in enumerate(rows):
            _ctext(d2, y + k * (size + 14), l, size, "white", 3)
        return out + [(title, .15), (sub, .4)]
    rows, size = _fit(d, scene["title"], 68, 860, 1, 48)
    _ctext(d, 1250, rows[0], size, "#ffe3a3", 5)
    body, d2 = layer()
    for k, r in enumerate(scene["rows"][:4]):
        rr, sz = _fit(d2, r, 42, 840, 1, 30)
        _ctext(d2, 1345 + k * 58, rr[0], sz, "#ffd98a" if k == len(scene["rows"]) - 1 else "white", 3)
    return out + [(title, .05), (body, .3)]

def wheel_still(scene, label, vaar, t=0.0):
    import rashifal_3d
    im = rashifal_3d.day_frame(t, index=0 if scene["kind"] == "hook" else 1)
    for l, _ in wheel_parts(scene, label, vaar):
        im.alpha_composite(l)
    return im.convert("RGB")

def draw_hook(path, label, vaar, title, sub):
    return _cover_band(path, label, vaar, [(title, 72, "#ffe3a3"), (sub, 40, "white")])

def draw_end(path, label, vaar, title, rows):
    return _cover_band(path, label, vaar, [(title, 64, "#ffe3a3")] + [(r, 40, "white") for r in rows])

def sign_layers(scene, label, vaar, seed=0):
    import rashifal_3d
    bg = rashifal_3d.background(*COLORS[scene["sign"]], scene["graha"], seed)
    return bg, sign_overlay(scene, label, vaar)

def draw_card(scene, path, label, vaar, seed=0):
    kind = scene["kind"]
    if kind == "sign":   # still of the 3D scene (first frame); the video turns the planet
        import rashifal_3d
        bg, overlay = sign_layers(scene, label, vaar, seed)
        planet = rashifal_3d.Planet(scene["graha"], radius=rashifal_3d.radius(scene["graha"]), seed=seed)
        rashifal_3d.compose(bg, planet, overlay, 0, rashifal_3d.rings(planet)).save(path, quality=93)
        return
    if kind in ("hook", "end"):   # still of the turning wheel (the video moves it)
        wheel_still(scene, label, vaar).save(path, quality=93)
        return
    if kind == "birthday":
        import rashifal_3d
        im = rashifal_3d.birthday_frame(0)
        for _, layer in birthday_parts(scene, label, vaar):
            im.alpha_composite(layer)
        im.convert("RGB").save(path, quality=93)
        return
    im = _base(*COLORS[kind], seed, kind)
    d = ImageDraw.Draw(im, "RGBA")
    _header(d, label, vaar)
    if kind == "hook":
        rows, size = _fit(d, scene["title"], 92, 600, 2, 60)
        for k, l in enumerate(rows):
            _text(d, (540, 640 + (k - (len(rows) - 1) / 2) * (size + 20)), l, size, "#ffe3a3", 4)
        rows, size = _fit(d, scene["sub"], 46, 860, 2)
        for k, l in enumerate(rows):
            _text(d, (540, 940 + k * (size + 14)), l, size, "white", 2)
        rows, size = _fit(d, scene["sub2"], 44, 820, 2)
        top = 1240
        d.rounded_rectangle((90, top, 990, top + 60 + (size + 18) * len(rows)), 34, fill=(10, 8, 30, 175))
        for k, l in enumerate(rows):
            _text(d, (540, top + 30 + (size + 18) * (k + .5)), l, size, "#ffe3a3")
        _footer(d, both=False)
    elif kind in ("panchang", "end"):
        rows, size = _fit(d, scene["title"], 76, 900, 1, 56)
        _text(d, (540, 560), rows[0], size, "#ffe3a3", 3)
        _box_rows(d, scene["rows"], 720)
        _footer(d, both=False)
    elif kind == "birthday":
        _text(d, (540, 560), "जन्मदिन विशेष", 84, "#ffe3a3", 3)
        _text(d, (540, 690), "जिनका आज जन्मदिन है, ढेरों शुभकामनाएँ", 40, "white", 2)
        top = 820
        for heading, items in (("क्या करें", scene["do"]), ("क्या न करें", scene["dont"])):
            rows = []
            for k, item in enumerate(items, 1):
                wrapped, _ = _fit(d, item, 40, 780, 2, 40)
                rows += [(f"{k}. " if j == 0 else "") + w for j, w in enumerate(wrapped)]
            h = 110 + 58 * len(rows)
            d.rounded_rectangle((90, top, 990, top + h), 36, fill=(10, 8, 30, 175))
            _text(d, (540, top + 50), heading, 46, "#ffe3a3")
            for k, row in enumerate(rows):
                _text(d, (540, top + 120 + 58 * k), row, 40, "white")
            top += h + 40
        _footer(d, both=False)
    else:
        raise ValueError("Unknown card kind " + kind)
    im.save(path, quality=93)

def draw_cards(work, p, key):
    dest = Path(work) / "img"
    dest.mkdir(exist_ok=True)
    info = p["panchang"]
    for i, scene in enumerate(p[key]):
        draw_card(scene, dest / (scene["image"][1:] + ".jpg"), info["label"], info["vaar"],
                  seed=i + {"short": 0, "lucky": 80}.get(key, 50))

COVER = Path(__file__).with_name("assets") / "rashifal-cover.jpg"   # the owner's cover picture, used as it is

# Thumbnail colours and layout change with the date too (owner: "thumbnail har baar alag"); style 0 is the original.
THUMB_STYLES = (dict(band=(150, 20, 10), title="#ffe08a", ask="#fff27a", layout="ask-top"),
                dict(band=(20, 70, 120), title="#fff27a", ask="#ffe9a8", layout="title-top"),
                dict(band=(110, 20, 80), title="#ffd27a", ask="#ffffff", layout="ask-bottom"),
                dict(band=(25, 90, 50), title="#ffe9a8", ask="#fff27a", layout="title-top"),
                dict(band=(140, 60, 0), title="#fff3c4", ask="#fff27a", layout="ask-bottom"))

def draw_thumbnail(path, label, vaar, badge="सभी 12 राशियाँ", head=None, day=None):
    """Thumbnail (owner: less deity imagery): the glowing zodiac wheel and sun, a small ॐ, big title, date and badge.
    With the date, the wheel's colours and turn, the band colours and where the question sits change each day."""
    import rashifal_3d
    if day is not None:
        rashifal_3d.set_day(day)
    n = rashifal_3d.DAY["n"]
    st = THUMB_STYLES[n % len(THUMB_STYLES)]
    band, edge = st["band"] + (240,), (255, 215, 120, 255)
    im = rashifal_3d.day_frame(2.0 + (n % 7) * 1.5)
    d = ImageDraw.Draw(im, "RGBA")
    line1, question = head or (f"आज {label.rsplit(' ', 1)[0]}", "आज किसका दिन ख़ास?")

    def shade(top, bottom, alpha=120):
        sh = Image.new("RGBA", im.size)
        ImageDraw.Draw(sh).rectangle((0, top, 1080, bottom), fill=(4, 4, 24, alpha))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(40)))
        return ImageDraw.Draw(im, "RGBA")

    def ask(top, size=104):              # 19 Dec side-by-side: the question bigger (was 84)
        rows, sz = _head_rows(d, question, size, 1000, 52)       # the day's question, big and bright (owner: "aakarshit")
        for k, l in enumerate(rows):
            _text(d, (540, top + k * (sz + 14) + (0 if len(rows) > 1 else 30)), l, sz, st["ask"], 8)

    def pill(y, text):
        d.rounded_rectangle((230, y - 50, 850, y + 50), 50, fill=band, outline=edge, width=6)
        _text(d, (540, y), text, 60 if len(text) < 18 else 48, "#ffe9a8", 3)

    def date_box(y):
        d.rounded_rectangle((130, y - 60, 950, y + 60), 36, fill=band, outline=(255, 205, 110, 255), width=5)
        _text(d, (540, y), f"{label} — {vaar}", 54, "#ffe3a3", 2)

    if st["layout"] == "ask-top":            # the original: question on top, title and date below
        pill(100, line1)
        ask(225)
        d = shade(1200, 1700)
        _text(d, (540, 1320), "आज का राशिफल", 124, st["title"], 9)
        date_box(1490)
        _text(d, (540, 1610), badge, 50, "#ffe9a8", 4)
    elif st["layout"] == "title-top":        # title and date on top, the question big below the wheel
        d = shade(80, 420, 110)
        _text(d, (540, 190), "आज का राशिफल", 118, st["title"], 9)
        date_box(330)
        d = shade(1180, 1720)
        pill(1250, line1)
        ask(1370, 76)
        _text(d, (540, 1640), badge, 50, "#ffe9a8", 4)
    else:                                    # date on top, title and question together below
        date_box(110)
        _text(d, (540, 235), badge, 50, "#ffe9a8", 4)
        d = shade(1150, 1720)
        _text(d, (540, 1215), "आज का राशिफल", 110, st["title"], 9)
        pill(1330, line1)
        ask(1450, 76)
    im = im.convert("RGB")
    im.save(path, quality=93)
    return path

def draw_cover(path, label, vaar):
    """Opening frame (the 2 s ॐ) and thumbnail: the owner's cover picture, whole and uncropped, over a blurred
    fill of itself, with the day's date in a strip below."""
    from PIL import ImageOps, ImageEnhance
    with Image.open(COVER) as src:
        art = src.convert("RGB")
    im = ImageOps.fit(art, (1080, 1920)).filter(ImageFilter.GaussianBlur(28))
    im = ImageEnhance.Brightness(im).enhance(.45)
    art = art.resize((1080, round(art.height * 1080 / art.width)), Image.LANCZOS)
    top = 150
    im.paste(art, (0, top))
    d = ImageDraw.Draw(im, "RGBA")
    y = top + art.height + 55
    d.rounded_rectangle((110, y, 970, y + 130), 36, fill=(110, 14, 20, 235), outline=(255, 205, 110, 255), width=5)
    _text(d, (540, y + 63), f"{label} — {vaar}", 56, "#ffe3a3", 2)
    im.save(path, quality=93)
    return path
