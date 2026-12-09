"""Festival / vrat / jayanti / sankranti / grahan calendar, computed from the
panchang (Swiss Ephemeris, sidereal Lahiri, Delhi) - no web lookup, no guessing.

Every event carries a status:
  VERIFIED  the date matches an official list in data/festival_reference_YYYY.json
  CHECK     an official list gives a DIFFERENT date (both are shown; no auto video)
  COMPUTED  no official list covers it (monthly vrats, most jayantis)
Big festivals get an automatic video only when VERIFIED; monthly vrats use the
same computation the daily rashifal already uses (status COMPUTED, auto video).

Lunar months are amanta (new moon to new moon) internally; the spoken name of a
Krishna-paksha date uses the North-Indian purnimanta month (amanta + 1).
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
import json
from pathlib import Path

import panchang
from panchang import DELHI, MONTHS, SIGNS, VAAR, _lon, _swe

MASA = "चैत्र वैशाख ज्येष्ठ आषाढ़ श्रावण भाद्रपद आश्विन कार्तिक मार्गशीर्ष पौष माघ फाल्गुन".split()
DATA = Path(__file__).with_name("data")
SYNODIC_DEG_PER_DAY = 12.19

# Ekadashi names by amanta month (index into MASA) and paksha.
EKADASHI = {
    (0, "S"): "कामदा", (0, "K"): "वरूथिनी", (1, "S"): "मोहिनी", (1, "K"): "अपरा",
    (2, "S"): "निर्जला", (2, "K"): "योगिनी", (3, "S"): "देवशयनी", (3, "K"): "कामिका",
    (4, "S"): "श्रावण पुत्रदा", (4, "K"): "अजा", (5, "S"): "परिवर्तिनी", (5, "K"): "इंदिरा",
    (6, "S"): "पापांकुशा", (6, "K"): "रमा", (7, "S"): "देवउठनी", (7, "K"): "उत्पन्ना",
    (8, "S"): "मोक्षदा", (8, "K"): "सफला", (9, "S"): "पौष पुत्रदा", (9, "K"): "षटतिला",
    (10, "S"): "जया", (10, "K"): "विजया", (11, "S"): "आमलकी", (11, "K"): "पापमोचनी",
}
ADHIK_EKADASHI = {"S": "पद्मिनी", "K": "परमा"}
NAVDURGA = ["शैलपुत्री", "ब्रह्मचारिणी", "चंद्रघंटा", "कूष्मांडा", "स्कंदमाता", "कात्यायनी",
            "कालरात्रि", "महागौरी", "सिद्धिदात्री"]

# (name, amanta masa index, tithi 1..30, moment, kind, theme, reference key or None)
# moment: rise | madhyahna | aparahna | pradosh | nishita | moonrise
RULES = [
    ("गणेश जयंती", 10, 4, "madhyahna", "jayanti", "ganesh", None),
    ("रथ सप्तमी", 10, 7, "rise", "tyohar", "surya", None),
    ("वसंत पंचमी", 10, 5, "rise", "tyohar", "saraswati", "Vasant Panchami"),
    ("महाशिवरात्रि", 10, 29, "nishita", "tyohar", "shiv", "Maha Shivaratri"),
    ("होलिका दहन", 11, 15, "pradosh", "tyohar", "holi", "Holika Dahan"),
    ("रंग पंचमी", 11, 20, "rise", "tyohar", "holi", None),
    ("शीतला अष्टमी", 11, 23, "rise", "vrat", "devi", None),
    ("हिंदू नव वर्ष (गुड़ी पड़वा)", 0, 1, "rise", "tyohar", "surya", None),
    ("गणगौर", 0, 3, "rise", "vrat", "devi", None),
    ("राम नवमी", 0, 9, "madhyahna", "jayanti", "ram", "Rama Navami"),
    ("महावीर जयंती", 0, 13, "rise", "jayanti", "mahavir", "Mahavir Jayanti"),
    ("हनुमान जयंती", 0, 15, "rise", "jayanti", "hanuman", None),
    ("अक्षय तृतीया", 1, 3, "rise", "tyohar", "lakshmi", None),
    ("परशुराम जयंती", 1, 3, "pradosh", "jayanti", "vishnu", None),
    ("गंगा सप्तमी", 1, 7, "madhyahna", "tyohar", "ganga", None),
    ("सीता नवमी", 1, 9, "madhyahna", "jayanti", "ram", None),
    ("नृसिंह जयंती", 1, 14, "pradosh", "jayanti", "vishnu", None),
    ("बुद्ध पूर्णिमा", 1, 15, "rise", "jayanti", "buddha", "Buddha Purnima"),
    ("वट सावित्री व्रत", 1, 30, "rise", "vrat", "devi", None),
    ("शनि जयंती", 1, 30, "rise", "jayanti", "pitru", None),
    ("गंगा दशहरा", 2, 10, "rise", "tyohar", "ganga", None),
    ("कबीर जयंती", 2, 15, "rise", "jayanti", "guru", None),
    ("जगन्नाथ रथ यात्रा", 3, 2, "rise", "tyohar", "jagannath", "Rath Yatra"),
    ("गुरु पूर्णिमा", 3, 15, "rise", "tyohar", "guru", None),
    ("हरियाली तीज", 4, 3, "rise", "vrat", "devi", None),
    ("नाग पंचमी", 4, 5, "rise", "tyohar", "shiv", None),
    ("कजरी तीज", 4, 18, "rise", "vrat", "devi", None),
    ("तुलसीदास जयंती", 4, 7, "rise", "jayanti", "ram", None),
    ("रक्षा बंधन", 4, 15, "rise", "tyohar", "rakhi", "Raksha Bandhan"),
    ("कृष्ण जन्माष्टमी", 4, 23, "nishita", "jayanti", "krishna", "Janmashtami"),
    ("हरतालिका तीज", 5, 3, "rise", "vrat", "devi", None),
    ("गणेश चतुर्थी", 5, 4, "madhyahna", "tyohar", "ganesh", "Ganesh Chaturthi"),
    ("ऋषि पंचमी", 5, 5, "madhyahna", "vrat", "guru", None),
    ("राधा अष्टमी", 5, 8, "madhyahna", "jayanti", "krishna", None),
    ("अनंत चतुर्दशी", 5, 14, "rise", "tyohar", "vishnu", None),
    ("पितृ पक्ष प्रारंभ", 5, 16, "aparahna", "vrat", "pitru", None),
    ("सर्व पितृ अमावस्या", 5, 30, "aparahna", "vrat", "pitru", None),
    ("दुर्गा अष्टमी", 6, 8, "rise", "tyohar", "devi", "Durga Ashtami"),
    ("महानवमी", 6, 9, "rise", "tyohar", "devi", "Maha Navami"),
    ("विजयादशमी (दशहरा)", 6, 10, "aparahna", "tyohar", "ram", "Dussehra"),
    ("शरद पूर्णिमा", 6, 15, "pradosh", "tyohar", "chandra", None),
    ("वाल्मीकि जयंती", 6, 15, "rise", "jayanti", "ram", "Maharishi Valmiki"),
    ("करवा चौथ", 6, 19, "moonrise", "vrat", "chandra", "Karaka Chaturthi"),
    ("अहोई अष्टमी", 6, 23, "pradosh", "vrat", "devi", None),
    ("धनतेरस", 6, 28, "pradosh", "tyohar", "lakshmi", None),
    ("नरक चतुर्दशी", 6, 29, "rise", "tyohar", "diwali", None),
    ("दीपावली", 6, 30, "pradosh", "tyohar", "diwali", "Diwali"),
    ("गोवर्धन पूजा", 7, 1, "rise", "tyohar", "krishna", "Govardhan Puja"),
    ("भाई दूज", 7, 2, "aparahna", "tyohar", "diwali", "Bhai Duj"),
    ("छठ पूजा", 7, 6, "rise", "tyohar", "surya", "Chhath Puja"),
    ("तुलसी विवाह", 7, 12, "pradosh", "tyohar", "vishnu", None),
    ("गुरु नानक जयंती", 7, 15, "rise", "jayanti", "prakash", "Guru Nanak"),
    ("देव दीपावली", 7, 15, "pradosh", "tyohar", "ganga", None),
    ("काल भैरव जयंती", 7, 23, "nishita", "jayanti", "shiv", None),
    ("कार्तिक पूर्णिमा", 7, 15, "rise", "tyohar", "ganga", None),
    ("विवाह पंचमी", 8, 5, "rise", "tyohar", "ram", None),
    ("गीता जयंती", 8, 11, "rise", "jayanti", "krishna", None),
    ("अन्नपूर्णा जयंती", 8, 15, "rise", "jayanti", "lakshmi", None),
    ("दत्तात्रेय जयंती", 8, 15, "pradosh", "jayanti", "guru", None),
    ("मौनी अमावस्या", 9, 30, "rise", "tyohar", "ganga", None),
]
# Rules decided by a tithi but traditionally observed differently in some regions
NOTES = {"तुलसी विवाह": "कई जगह देवउठनी एकादशी को ही तुलसी विवाह होता है",
         "काल भैरव जयंती": "निशीथ काल (आधी रात) की अष्टमी से"}
NAVRATRI = ((0, "चैत्र"), (6, "शारदीय"))  # nine days from Shukla Pratipada
SANKRANTI_FESTIVAL = {"मकर": ("मकर संक्रांति", "Makar Sankranti")}
# Sankrantis with their own observance (computed, no official list): name, theme, note
SANKRANTI_PARV = {"मेष": ("बैसाखी (मेष संक्रांति)", "surya", "सौर नव वर्ष; खरमास समाप्त"),
                  "कन्या": ("विश्वकर्मा पूजा (कन्या संक्रांति)", "surya", ""),
                  "धनु": ("धनु संक्रांति — खरमास प्रारंभ", "surya", "खरमास में विवाह आदि शुभ कार्य नहीं किए जाते"),
                  "मीन": ("मीन संक्रांति — खरमास प्रारंभ", "surya", "खरमास में विवाह आदि शुभ कार्य नहीं किए जाते")}
MONTHLY_THEME = {"एकादशी": "vishnu", "प्रदोष": "shiv", "पूर्णिमा": "chandra", "अमावस्या": "pitru",
                 "संकष्टी चतुर्थी": "ganesh", "मासिक शिवरात्रि": "shiv"}


def _jd_day(swe, d):
    return swe.julday(d.year, d.month, d.day, -5.5)  # 00:00 IST


def _tithi_at(swe, jd):
    return int(((_lon(swe, jd, swe.MOON) - _lon(swe, jd, swe.SUN)) % 360) // 12) + 1


def _new_moon_before(swe, jd):
    """The new moon at or before jd (Newton steps on the Moon-Sun elongation)."""
    t = jd - ((_lon(swe, jd, swe.MOON) - _lon(swe, jd, swe.SUN)) % 360) / SYNODIC_DEG_PER_DAY
    for _ in range(8):
        e = (_lon(swe, t, swe.MOON) - _lon(swe, t, swe.SUN)) % 360
        if e > 180:
            e -= 360
        t -= e / SYNODIC_DEG_PER_DAY
    return t


@lru_cache(maxsize=256)
def _lunation(start_key):
    """(masa index, adhik) for the amanta month that starts at the new moon start_key/1e4."""
    swe = _swe()
    start = start_key / 1e4
    end = _new_moon_before(swe, start + 31)
    s0 = int(_lon(swe, start + 1e-4, swe.SUN) // 30)
    s1 = int(_lon(swe, end + 1e-4, swe.SUN) // 30)
    return (s0 + 1) % 12, s0 == s1


def masa_at(swe, jd):
    """Amanta lunar month (index into MASA, is_adhik) in force at jd."""
    nm = _new_moon_before(swe, jd)
    if nm > jd:  # a Newton step can land just after jd
        nm = _new_moon_before(swe, nm - 2)
    return _lunation(round(nm * 1e4))


def _moments(swe, d):
    jd0 = _jd_day(swe, d)
    flags = swe.FLG_MOSEPH
    rise = swe.rise_trans(jd0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, DELHI, flags=flags)[1][0]
    sset = swe.rise_trans(rise, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, DELHI, flags=flags)[1][0]
    nrise = swe.rise_trans(sset, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, DELHI, flags=flags)[1][0]
    try:
        moon = swe.rise_trans(jd0 + 0.5, swe.MOON, swe.CALC_RISE | swe.BIT_DISC_CENTER, DELHI, flags=flags)[1][0]
        if moon - jd0 > 1.25:
            moon = sset + 0.15
    except Exception:  # noqa: BLE001 - very rare: no moonrise that night
        moon = sset + 0.15
    day = sset - rise
    return {"rise": rise, "madhyahna": rise + day * 0.5, "aparahna": rise + day * 0.7,
            "pradosh": sset + 0.03, "nishita": (sset + nrise) / 2, "moonrise": moon}


@lru_cache(maxsize=2048)
def day_facts(iso):
    """Tithi and amanta month at each deciding moment of one civil date."""
    swe = _swe()
    d = date.fromisoformat(iso)
    out = {}
    for k, jd in _moments(swe, d).items():
        m, adhik = masa_at(swe, jd)
        out[k] = (_tithi_at(swe, jd), m, adhik)
    return out


def _matches(d, moment, masa, tithi):
    """The deciding moment of d falls in (masa, tithi), or that tithi is
    kshaya (skipped) between d's and the next day's moments."""
    t, m, adhik = day_facts(d.isoformat())[moment]
    if adhik:
        return False
    if t == tithi and m == masa:
        return True
    t2, m2, adhik2 = day_facts((d + timedelta(days=1)).isoformat())[moment]
    prev, nxt = (tithi - 2) % 30 + 1, tithi % 30 + 1
    return t == prev and t2 == nxt and masa in (m, m2) and not adhik2


def tithi_label(t, masa, adhik=False):
    paksha, name = panchang._tithi_name(t)
    spoken = MASA[(masa + 1) % 12] if t > 15 else MASA[masa]  # purnimanta for Krishna paksha
    if adhik:
        spoken = "अधिक " + MASA[masa]
    return f"{spoken} {paksha.replace(' पक्ष', '')} {name}" if t not in (15, 30) else f"{spoken} {name}"


def _event(d, name, kind, theme, ref=None, note="", video=True, label=""):
    return {"date": d.isoformat(), "name": name, "kind": kind, "theme": theme, "ref": ref,
            "tithi": label, "vaar": VAAR[d.weekday()], "note": note, "video": video}


def _sankrantis(year):
    """Sidereal solar ingress; observed on the ingress day, or the next day when
    the ingress is after sunset."""
    swe = _swe()
    out, jd = [], swe.julday(year - 1, 12, 20, 0)
    prev = int(_lon(swe, jd, swe.SUN) // 30)
    end = swe.julday(year + 1, 1, 10, 0)
    while jd < end:
        nxt = jd + 1 / 24
        s = int(_lon(swe, nxt, swe.SUN) // 30)
        if s != prev:
            lo, hi = jd, nxt
            for _ in range(30):
                mid = (lo + hi) / 2
                if int(_lon(swe, mid, swe.SUN) // 30) == prev:
                    lo = mid
                else:
                    hi = mid
            y, m, dd, _h = swe.revjul(hi + 5.5 / 24)
            d = date(int(y), int(m), int(dd))
            if hi > _moments(swe, d)["pradosh"] - 0.03:
                d += timedelta(days=1)
            out.append((d, SIGNS[s]))
            prev = s
        jd = nxt
    return [(d, s) for d, s in out if d.year == year]


ECLIPSE_KIND = {"sol": {4: "पूर्ण", 8: "वलयाकार", 16: "खंडग्रास"},
                "lun": {4: "पूर्ण", 16: "खंडग्रास", 64: "उपच्छाया"}}


def eclipses(year):
    """Solar/lunar eclipses in the year and whether any phase is visible from Delhi."""
    swe = _swe()
    out = []
    for kind, glob, loc in (("sol", swe.sol_eclipse_when_glob, swe.sol_eclipse_when_loc),
                            ("lun", swe.lun_eclipse_when, swe.lun_eclipse_when_loc)):
        jd = swe.julday(year, 1, 1, 0)
        end = swe.julday(year + 1, 1, 1, 0)
        while True:
            flags, tret = glob(jd, swe.FLG_MOSEPH)
            if tret[0] >= end:
                break
            y, m, dd, _h = swe.revjul(tret[0] + 5.5 / 24)
            d = date(int(y), int(m), int(dd))
            typ = next((v for k, v in ECLIPSE_KIND[kind].items() if flags & k), "आंशिक")
            local = ""
            try:
                lflags, ltret = loc(tret[0] - 1, DELHI, swe.FLG_MOSEPH)[:2]
                visible = abs(ltret[0] - tret[0]) < 0.5
                if visible:
                    local = next((v for k, v in ECLIPSE_KIND[kind].items() if lflags & k), "आंशिक")
            except Exception:  # noqa: BLE001
                visible = False
            out.append({"date": d, "kind": kind, "type": typ, "visible_in_india": visible, "local_type": local,
                        "max_utc": round(tret[0], 5)})
            jd = tret[0] + 20
    return sorted(out, key=lambda e: e["date"])


@lru_cache(maxsize=8)
def year_events(year):
    evs = []
    days = [date(year, 1, 1) + timedelta(days=i) for i in range((date(year + 1, 1, 1) - date(year, 1, 1)).days)]
    for name, masa, tithi, moment, kind, theme, ref in RULES:
        for d in days:
            if _matches(d, moment, masa, tithi) and not (evs and evs[-1]["name"] == name
                                                         and (d - date.fromisoformat(evs[-1]["date"])).days < 3):
                evs.append(_event(d, name, kind, theme, ref, label=tithi_label(tithi, masa), note=NOTES.get(name, "")))
    holika = [e for e in evs if e["name"] == "होलिका दहन"]
    for e in holika:
        d = date.fromisoformat(e["date"]) + timedelta(days=1)
        evs.append(_event(d, "होली", "tyohar", "holi", "Holi", label="चैत्र कृष्ण प्रतिपदा"))
    for masa, label in NAVRATRI:
        for d in days:
            if _matches(d, "rise", masa, 1) and not any(e["name"].startswith(f"{label} नवरात्रि") and
                                                        abs((date.fromisoformat(e["date"]) - d).days) < 12 for e in evs):
                for k in range(9):
                    evs.append(_event(d + timedelta(days=k), f"{label} नवरात्रि — दिन {k + 1}: माँ {NAVDURGA[k]}",
                                      "tyohar", "devi", None, label=tithi_label(min(k + 1, 9), masa),
                                      note="तिथि घटने-बढ़ने पर दिन आगे-पीछे हो सकता है"))
    # monthly vrats (same rules as panchang.compute: Ekadashi at sunrise, Pradosh at sunset ...);
    # a tithi that never holds at the deciding moment (kshaya) is kept on the day it runs.
    def hit(d, moment, targets):
        t = day_facts(d.isoformat())[moment][0]
        if t in targets:
            return t
        t2 = day_facts((d + timedelta(days=1)).isoformat())[moment][0]
        for x in targets:
            if t == (x - 2) % 30 + 1 and t2 == x % 30 + 1:
                return x
        return None

    for d in days:
        f = day_facts(d.isoformat())
        _t, m, adhik = f["rise"]
        t = hit(d, "rise", (11, 26))
        if t and not _dup(evs, "एकादशी", d):
            paksha = "S" if t == 11 else "K"
            nm = (ADHIK_EKADASHI[paksha] if adhik else EKADASHI[(m, paksha)])
            evs.append(_event(d, f"{nm} एकादशी", "vrat", "vishnu", None, label=tithi_label(t, m, adhik),
                              note="स्मार्त/वैष्णव परंपरा में एक दिन का अंतर हो सकता है"))
        t = hit(d, "pradosh", (13, 28))
        if t and not _dup(evs, "प्रदोष", d):
            evs.append(_event(d, panchang.PRADOSH[VAAR[d.weekday()]] + " व्रत", "vrat", "shiv", None,
                              label=tithi_label(t, f["pradosh"][1], f["pradosh"][2])))
        if hit(d, "rise", (15,)) and not _dup(evs, "पूर्णिमा", d):
            pm = f"अधिक {MASA[m]}" if adhik else MASA[m]
            evs.append(_event(d, f"{pm} पूर्णिमा", "vrat", "chandra", None, label=tithi_label(15, m, adhik)))
        if hit(d, "rise", (30,)) and not _dup(evs, "अमावस्या", d):
            am = f"अधिक {MASA[m]}" if adhik else MASA[(m + 1) % 12]
            special = {0: "सोमवती", 5: "शनिश्चरी"}.get(d.weekday())    # Monday / Saturday
            evs.append(_event(d, f"{special} अमावस्या ({am})" if special else f"{am} अमावस्या", "vrat", "pitru", None,
                              label=tithi_label(30, m, adhik),
                              note=f"{VAAR[d.weekday()]} को अमावस्या का विशेष संयोग" if special else ""))
        # सावन सोमवार: Mondays of the purnimanta Shravan (amanta Ashadha Krishna + Shravan Shukla, plus an adhik Shravan)
        if d.weekday() == 0 and ((m == 3 and _t > 15 and not adhik) or (m == 4 and (adhik or _t <= 15))):
            n = sum(1 for e in evs if e["name"].startswith("सावन सोमवार")
                    and (d - date.fromisoformat(e["date"])).days < 70) + 1
            evs.append(_event(d, f"सावन सोमवार ({NTH_SOMVAR[n - 1]})", "vrat", "shiv", None,
                              label=tithi_label(_t, m, adhik)))
        if hit(d, "moonrise", (19,)) and not _dup(evs, "संकष्टी", d):
            evs.append(_event(d, "संकष्टी चतुर्थी", "vrat", "ganesh", None,
                              label=tithi_label(19, f["moonrise"][1], f["moonrise"][2]), note="चंद्रोदय के समय चतुर्थी"))
        if hit(d, "nishita", (29,)) and not _dup(evs, "शिवरात्रि", d):
            evs.append(_event(d, "मासिक शिवरात्रि", "vrat", "shiv", None,
                              label=tithi_label(29, f["nishita"][1], f["nishita"][2])))
    for d, sign in _sankrantis(year):
        name, ref = SANKRANTI_FESTIVAL.get(sign, (f"{sign} संक्रांति", None))
        note = "खरमास समाप्त" if sign == "मकर" else ""
        if sign in SANKRANTI_PARV:
            name, _theme, note = SANKRANTI_PARV[sign]
        evs.append(_event(d, name, "tyohar" if ref else "sankranti", "surya", ref, note=note,
                          label=f"सूर्य का {sign} राशि में प्रवेश", video=bool(ref) or sign in ("मेष", "कर्क", *SANKRANTI_PARV)))
        if sign == "मकर":
            evs.append(_event(d - timedelta(days=1), "लोहड़ी", "tyohar", "holi", None,
                              label="मकर संक्रांति की पूर्व संध्या", note="पंजाब और उत्तर भारत में मकर संक्रांति से एक दिन पहले"))
    for e in eclipses(year):
        body = "सूर्य" if e["kind"] == "sol" else "चंद्र"
        evs.append(_event(e["date"], f"{e['type']} {body} ग्रहण", "grahan", "grahan", None,
                          label=(f"दिल्ली से {e['local_type']} दिखेगा" if e["visible_in_india"]
                                 else "भारत में नहीं दिखेगा"),
                          note=("सूतक केवल भारत में दिखने वाले ग्रहण पर माना जाता है" if e["visible_in_india"]
                                else "भारत में दिखाई नहीं देगा, सूतक नहीं"),
                          video=e["visible_in_india"] and e["local_type"] != "उपच्छाया"))
    _attach_status(evs, year)
    # Lohri is the eve of Makar Sankranti: when the official list puts Sankranti on another day, so does Lohri
    makar = next((e for e in evs if e["ref"] == "Makar Sankranti"), None)
    if makar and makar["status"] == "CHECK":
        for e in evs:
            if e["name"] == "लोहड़ी":
                e["status"] = "CHECK"
                e["official_date"] = (date.fromisoformat(makar["official_date"]) - timedelta(days=1)).isoformat()
                e["source"] = makar["source"]
    # one festival on a date hides the generic monthly vrat of the same kind
    names = {(e["date"], e["theme"]) for e in evs if e["kind"] != "vrat"}
    evs = [e for e in evs if not (e["kind"] == "vrat" and e["name"].endswith(("पूर्णिमा", "अमावस्या"))
                                  and (e["date"], e["theme"]) in names)]
    return sorted(evs, key=lambda e: (e["date"], KIND_ORDER[e["kind"]], e["name"]))


NTH_SOMVAR = ("पहला", "दूसरा", "तीसरा", "चौथा", "पाँचवाँ", "छठा", "सातवाँ", "आठवाँ", "नौवाँ")
KIND_ORDER = {"tyohar": 0, "jayanti": 1, "grahan": 2, "sankranti": 3, "vrat": 4}


def _dup(evs, word, d):
    """Same monthly vrat already listed today or in the 2 days before (a tithi
    that holds at the deciding moment on two days is observed on the first)."""
    near = {(d - timedelta(days=k)).isoformat() for k in range(3)}
    return any(word in e["name"] and e["date"] in near for e in evs)


def reference(year):
    try:
        return json.loads((DATA / f"festival_reference_{year}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _attach_status(evs, year):
    ref = reference(year)
    dates = ref.get("dates", {})
    ecl = {(x["date_ist"], x["kind"]) for x in ref.get("eclipses", [])}
    for e in evs:
        e["status"], e["source"] = "COMPUTED", "पंचांग गणना (दिल्ली, लाहिड़ी)"
        if e["kind"] == "grahan" and ref.get("eclipses"):
            kind = "sol" if "सूर्य" in e["name"] else "lun"
            e["source"] = "NASA Eclipse (eclipse.gsfc.nasa.gov)"
            e["status"] = "VERIFIED" if (e["date"], kind) in ecl else "CHECK"
        if e["ref"] and e["ref"] in dates:
            official = dates[e["ref"]]
            e["source"] = ref.get("dates_source", "")
            if official == e["date"]:
                e["status"] = "VERIFIED"
            else:
                e["status"], e["official_date"] = "CHECK", official


def auto_video(e):
    """Big festivals only when the official list agrees; vrats/sankranti/grahan
    from the panchang; never a CHECK date."""
    if not e["video"] or e["status"] == "CHECK":
        return False
    if e["kind"] in ("tyohar", "jayanti") and e["ref"]:
        return e["status"] == "VERIFIED"
    return True


@lru_cache(maxsize=None)
def shubh_rashi(iso):
    """Signs the channel's daily-rashifal rule rates "शुभ" on this date (Moon gochar in
    houses 1/3/6/7/10/11 from the sign AND the sign lord not in 6/8/12; rashifal.balance),
    in zodiac order. If none qualifies, the signs with a favourable Moon gochar.
    Returns (signs, basis)."""
    import rashifal
    p = panchang.compute(iso)
    good = [s for s in SIGNS if rashifal.balance(p["houses"][s], p["moon_sign"])[0] == "शुभ"]
    if good:
        return good, "गोचर: चंद्रमा और राशि-स्वामी दोनों अनुकूल"
    return ([s for s in SIGNS if p["houses"][s]["moon_house"] in rashifal.MOON_GOOD],
            "गोचर: चंद्रमा अनुकूल")


def month_events(year, month):
    return [e for e in year_events(year) if e["date"][:7] == f"{year:04d}-{month:02d}"]


def due(today, days_ahead=2):
    """Events whose video should be made today (event date = today + days_ahead)."""
    target = (today + timedelta(days=days_ahead)).isoformat()
    return [e for e in year_events(int(target[:4])) if e["date"] == target and auto_video(e)]


def year_json(year):
    evs = year_events(year)
    return {"year": year, "version": 1,
            "note": "तिथियाँ दिल्ली के सूर्योदय/प्रदोष/निशीथ के अनुसार पंचांग गणना; ✓ = आधिकारिक सूची से मिलान",
            "events": [{**{k: v for k, v in e.items() if k != "ref"}, "auto_video": auto_video(e),
                        "shubh_rashi": shubh_rashi(e["date"])[0], "shubh_basis": shubh_rashi(e["date"])[1]}
                       for e in evs]}


def write_years(folder, years):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for y in years:
        (folder / f"festivals-{y}.json").write_text(json.dumps(year_json(y), ensure_ascii=False, indent=0) + "\n",
                                                     encoding="utf-8")


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", help="YYYY-MM: print that month")
    ap.add_argument("--write", help="folder: write festivals-YYYY.json for --years")
    ap.add_argument("--years", nargs="*", type=int, default=[])
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--due", action="store_true", help="print events whose video is due today")
    a = ap.parse_args()
    today = date.fromisoformat(a.today)
    if a.month:
        y, m = map(int, a.month.split("-"))
        for e in month_events(y, m):
            print(e["date"], e["status"][:4], e["kind"], e["name"], "·", e["tithi"], "·", e["note"])
    if a.write:
        write_years(a.write, a.years or [today.year, today.year + 1])
    if a.due:
        json.dump([{k: v for k, v in e.items() if k != "ref"} for e in due(today)], sys.stdout, ensure_ascii=False)
