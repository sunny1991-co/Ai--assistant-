"""Daily panchang computed astronomically (Swiss Ephemeris, built-in Moshier, sidereal Lahiri), at Delhi sunrise.
Only computed facts go into the Rashifal; the AI never invents planetary positions."""
from datetime import date, timedelta

SIGNS = "मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
NAKSHATRAS = ("अश्विनी भरणी कृत्तिका रोहिणी मृगशिरा आर्द्रा पुनर्वसु पुष्य आश्लेषा मघा पूर्वाफाल्गुनी उत्तराफाल्गुनी हस्त चित्रा "
              "स्वाति विशाखा अनुराधा ज्येष्ठा मूल पूर्वाषाढ़ा उत्तराषाढ़ा श्रवण धनिष्ठा शतभिषा पूर्वाभाद्रपद उत्तराभाद्रपद रेवती").split()
# Nakshatra swami: the Vimshottari order (Brihat Parashara Hora Shastra) — केतु, शुक्र, सूर्य, चंद्र, मंगल, राहु, गुरु, शनि, बुध,
# repeating from अश्विनी. Devta: the traditional jyotish list (Brihat Samhita order; Vedic Nakshatra Suktam lineage),
# each checked against published tables. उत्तराभाद्रपद could not be confirmed from a source, so it has no devta (None)
# and that day the video names only the swami. Never fill a gap by guessing.
NAK_LORD = ["केतु", "शुक्र", "सूर्य", "चंद्र", "मंगल", "राहु", "गुरु", "शनि", "बुध"] * 3
NAK_DEVTA = ["अश्विनी कुमार", "यम देव", "अग्नि देव", "प्रजापति ब्रह्मा", "सोम देव", "रुद्र", "देवमाता अदिति", "देवगुरु बृहस्पति",
             "नाग देवता", "पितर", "भग देव", "अर्यमा देव", "सविता देव", "विश्वकर्मा", "वायु देव", "इंद्र और अग्नि", "मित्र देव",
             "देवराज इंद्र", "निऋति", "जल देवता", "विश्वेदेव", "भगवान विष्णु", "अष्ट वसु", "वरुण देव", "अज एकपाद", None, "पूषा देव"]
TITHIS = "प्रतिपदा द्वितीया तृतीया चतुर्थी पंचमी षष्ठी सप्तमी अष्टमी नवमी दशमी एकादशी द्वादशी त्रयोदशी चतुर्दशी".split()
MONTHS = "जनवरी फरवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
VAAR = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
PLANETS = ["सूर्य", "चंद्र", "मंगल", "बुध", "गुरु", "शुक्र", "शनि"]
LORD = ["मंगल", "शुक्र", "बुध", "चंद्र", "सूर्य", "बुध", "शुक्र", "मंगल", "गुरु", "शनि", "शनि", "गुरु"]
ORDINAL = ["पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें"]
BHAV = {"शुक्र": "प्रेम और सुकून", "गुरु": "ज्ञान और आशीर्वाद", "बुध": "बुद्धि और संवाद", "मंगल": "साहस और ऊर्जा",
        "शनि": "धैर्य और अनुशासन", "सूर्य": "आत्मविश्वास और तेज"}
PRADOSH = {"सोमवार": "सोम प्रदोष", "मंगलवार": "भौम प्रदोष", "बुधवार": "बुध प्रदोष", "गुरुवार": "गुरु प्रदोष",
           "शुक्रवार": "शुक्र प्रदोष", "शनिवार": "शनि प्रदोष", "रविवार": "रवि प्रदोष"}
# Traditional association of each weekday; simple, free, harmless observances only.
DAY = {
    "रविवार": ("सूर्य देव", "जय सूर्य देव", "सुबह सूर्य देव को जल चढ़ाइए, और ॐ सूर्याय नमः बोलिए"),
    "सोमवार": ("भगवान शिव", "हर हर महादेव", "शिवलिंग पर जल चढ़ाइए, और ॐ नमः शिवाय ग्यारह बार बोलिए"),
    "मंगलवार": ("हनुमान जी", "जय बजरंगबली", "हनुमान चालीसा पढ़िए, और गुड़-चने का भोग लगाइए"),
    "बुधवार": ("गणेश जी", "जय श्री गणेश", "गणेश जी को दूर्वा चढ़ाइए, और ॐ गं गणपतये नमः बोलिए"),
    "गुरुवार": ("भगवान विष्णु", "जय गुरुदेव, जय श्री हरि", "पीले वस्त्र पहनिए, और केले के पेड़ को जल चढ़ाइए"),
    "शुक्रवार": ("माँ लक्ष्मी", "जय माँ लक्ष्मी", "शाम को घी का दीपक जलाइए, और माँ लक्ष्मी को मिश्री का भोग लगाइए"),
    "शनिवार": ("शनि देव", "जय शनिदेव, जय बजरंगबली", "पीपल के नीचे सरसों के तेल का दीपक जलाइए, और किसी ज़रूरतमंद की मदद कीजिए"),
}
PARV = {
    "प्रदोष": ("जय भोलेनाथ", "शाम को प्रदोष काल में शिवलिंग पर जल चढ़ाइए, और एक दीपक जलाइए",
               "और शाम को प्रदोष काल में, भोलेनाथ की पूजा का विशेष महत्व माना जाता है"),
    "एकादशी": ("जय श्री हरि", "भगवान विष्णु का स्मरण कीजिए, और ॐ नमो भगवते वासुदेवाय बोलिए",
                "और आज एकादशी पर, भगवान विष्णु का स्मरण शुभ माना जाता है"),
    "पूर्णिमा": ("जय श्री हरि", "चंद्रमा को जल अर्पित कीजिए, और किसी ज़रूरतमंद को दान दीजिए",
                 "और पूर्णिमा पर, दान और सत्यनारायण कथा का महत्व माना जाता है"),
    "अमावस्या": ("जय पितृ देव", "शाम को पीपल के नीचे दीपक जलाइए, और पितरों का स्मरण कीजिए",
                  "और अमावस्या पर, पितरों का स्मरण और दीपदान शुभ माना जाता है"),
    "चतुर्थी": ("जय श्री गणेश", "गणेश जी को दूर्वा चढ़ाइए, और ॐ गं गणपतये नमः बोलिए",
                "और चतुर्थी पर, गणेश जी की पूजा शुभ मानी जाती है"),
}
NAME_LETTERS = {
    "मेष": "चू, चे, चो, ला, ली, लू, ले, लो, अ", "वृषभ": "इ, उ, ए, ओ, वा, वी, वू, वे, वो",
    "मिथुन": "का, की, कू, घ, ङ, छ, के, को, ह", "कर्क": "ही, हू, हे, हो, डा, डी, डू, डे, डो",
    "सिंह": "मा, मी, मू, मे, मो, टा, टी, टू, टे", "कन्या": "टो, पा, पी, पू, ष, ण, ठ, पे, पो",
    "तुला": "रा, री, रू, रे, रो, ता, ती, तू, ते", "वृश्चिक": "तो, ना, नी, नू, ने, नो, या, यी, यू",
    "धनु": "ये, यो, भा, भी, भू, धा, फा, ढा, भे", "मकर": "भो, जा, जी, खी, खू, खे, खो, गा, गी",
    "कुंभ": "गू, गे, गो, सा, सी, सू, से, सो, दा", "मीन": "दी, दू, थ, झ, ञ, दे, दो, चा, ची",
}
DELHI = (77.21, 28.61, 216)

def _swe():
    import swisseph as swe
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return swe

def _lon(swe, jd, body):
    return swe.calc_ut(jd, body, swe.FLG_SIDEREAL | swe.FLG_MOSEPH)[0][0] % 360

def _tithi(swe, jd):
    return int(((_lon(swe, jd, swe.MOON) - _lon(swe, jd, swe.SUN)) % 360) // 12) + 1   # 1..30

def _tithi_name(t):
    if t == 15:
        return "शुक्ल पक्ष", "पूर्णिमा"
    if t == 30:
        return "कृष्ण पक्ष", "अमावस्या"
    return ("शुक्ल पक्ष" if t < 15 else "कृष्ण पक्ष"), TITHIS[(t - 1) % 15]

def sankranti_ranges(year):
    """Sidereal (Lahiri) solar ingress dates → birth-date range per sign, e.g. मेष: '14 अप्रैल – 14 मई'."""
    swe = _swe()
    start = swe.julday(year - 1, 12, 1, 0)
    ingress, prev, jd = {}, None, start
    while jd < swe.julday(year + 1, 2, 1, 0):
        s = int(_lon(swe, jd, swe.SUN) // 30)
        if prev is not None and s != prev and SIGNS[s] not in ingress:
            y, m, d, _ = swe.revjul(jd + 5.5 / 24)
            ingress[SIGNS[s]] = date(int(y), int(m), int(d))
        prev, jd = s, jd + 1 / 24
    out = {}
    for i, sign in enumerate(SIGNS):
        a, b = ingress[sign], ingress[SIGNS[(i + 1) % 12]] - timedelta(days=1)
        out[sign] = f"{a.day} {MONTHS[a.month - 1]} – {b.day} {MONTHS[b.month - 1]}"
    return out

def compute(day):
    """All facts for one date (ISO string or date)."""
    swe = _swe()
    d = date.fromisoformat(day) if isinstance(day, str) else day
    jd0 = swe.julday(d.year, d.month, d.day, -5.5)          # 00:00 IST
    rise = swe.rise_trans(jd0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, DELHI, flags=swe.FLG_MOSEPH)[1][0]
    sset = swe.rise_trans(rise, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, DELHI, flags=swe.FLG_MOSEPH)[1][0]
    bodies = [swe.SUN, swe.MOON, swe.MARS, swe.MERCURY, swe.JUPITER, swe.VENUS, swe.SATURN]
    signs = {p: SIGNS[int(_lon(swe, rise, b) // 30)] for p, b in zip(PLANETS, bodies)}
    moon = _lon(swe, rise, swe.MOON)
    t_rise, t_set = _tithi(swe, rise), _tithi(swe, sset)
    paksha, tithi = _tithi_name(t_rise)
    vaar = VAAR[d.weekday()]
    parv = None
    if t_set in (13, 28):
        parv = "प्रदोष"
    elif t_rise in (11, 26):
        parv = "एकादशी"
    elif t_rise == 15:
        parv = "पूर्णिमा"
    elif t_rise == 30:
        parv = "अमावस्या"
    elif t_rise in (4, 19):
        parv = "चतुर्थी"
    devta, jaykara, upay = DAY[vaar]
    parv_line = ""
    if parv:  # the day's own jaykara always closes the video; a parv adds its own when different
        parv_jay, upay, parv_line = PARV[parv]
        if parv_jay not in jaykara:
            jaykara = f"{parv_jay}! {jaykara}"
    with_moon = [p for p in ("शुक्र", "गुरु", "बुध", "मंगल", "शनि", "सूर्य") if signs[p] == signs["चंद्र"]]
    houses = {}
    for i, s in enumerate(SIGNS):
        lord = LORD[i]
        lord_sign = signs[lord]
        houses[s] = {"moon_house": (SIGNS.index(signs["चंद्र"]) - i) % 12 + 1, "lord": lord,
                     "lord_house": (SIGNS.index(lord_sign) - i) % 12 + 1, "lord_sign": lord_sign}
    return {
        "date": d.isoformat(), "label": f"{d.day} {MONTHS[d.month - 1]} {d.year}", "spoken_date": f"{d.day} {MONTHS[d.month - 1]}",
        "vaar": vaar, "paksha": paksha, "tithi": tithi, "tithi_number": t_rise, "parv": parv,
        "parv_name": PRADOSH[vaar] if parv == "प्रदोष" else parv,
        "nakshatra": NAKSHATRAS[int(moon // (360 / 27))], "nak_lord": NAK_LORD[int(moon // (360 / 27))],
        "nak_devta": NAK_DEVTA[int(moon // (360 / 27))], "moon_sign": signs["चंद्र"], "signs": signs,
        "with_moon": with_moon, "devta": devta, "jaykara": jaykara, "upay": upay, "parv_line": parv_line, "houses": houses,
    }

def house_fact(p, sign):
    h = p["houses"][sign]
    lord = "चंद्रमा" if h["lord"] == "चंद्र" else h["lord"]
    if h["lord"] == "चंद्र":
        return f"स्वामी चंद्रमा आपके {ORDINAL[h['moon_house'] - 1]} भाव में ({p['moon_sign']} राशि)"
    return (f"चंद्रमा आपके {ORDINAL[h['moon_house'] - 1]} भाव में; आपके स्वामी {lord} "
            f"{ORDINAL[h['lord_house'] - 1]} भाव में ({h['lord_sign']} राशि)")

def planet_groups(p, limit=3):
    """e.g. ['मंगल और गुरु सिंह राशि में', 'शनि मीन राशि में'] (Moon excluded)."""
    groups = {}
    for planet in ("सूर्य", "मंगल", "बुध", "गुरु", "शुक्र", "शनि"):
        groups.setdefault(p["signs"][planet], []).append(planet)
    out = [(" और ".join(v)) + f" {k} राशि में" for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1]))]
    return out[:limit]
