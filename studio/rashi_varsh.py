"""New-year Rashifal series: one Short per sign (owner, 19 Dec: "2027 राशिफल" series, "Haan sab build karo").

The 19 Dec research: single-sign Shorts about the coming year ("कुंभ राशि 2027 की सबसे बड़ी भविष्यवाणी", "तुला राशि
2027 में क्या बदलेगा?") got 3–8 lakh views each in December. From 20 to 31 December one sign a day, मेष first. The
readings rest on the real sidereal (Lahiri) sign changes of Jupiter, Saturn and Rahu–Ketu in the year, computed here
with Swiss Ephemeris, never on guesses.

From 1 January 2027 the same Short every month (owner, 20 Dec: "jaisi videos chale wo bnao"): on days 1–12 the
month's Rashifal for one sign, मेष first, resting on the computed sign changes of the Sun, Mars, Mercury, Venus,
Jupiter, Saturn and Rahu–Ketu in that month. The full daily Rashifal with all 12 signs stays the main video.

    python studio/rashi_varsh.py topic YYYY-MM-DD   → the day's topic, or nothing outside the series days
"""
from __future__ import annotations

import sys
from datetime import date

import panchang

SIGNS = panchang.SIGNS
PREFIX = "वर्ष राशिफल: "
MONTHS = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
ORDINAL = "पहले दूसरे तीसरे चौथे पाँचवें छठे सातवें आठवें नौवें दसवें ग्यारहवें बारहवें".split()
FIRST_DAY = (12, 20)    # 20 December: मेष; 31 December: मीन


def year_for(day):
    d = date.fromisoformat(day)
    return d.year + 1


def sign_for(day):
    """Index of the sign whose Short is made on this day, or None."""
    d = date.fromisoformat(day)
    n = (d - date(d.year, *FIRST_DAY)).days
    return n if 0 <= n < 12 else None


MONTH_PREFIX = "मासिक राशिफल: "
MONTHLY_FROM = date(2027, 1, 1)


def month_sign_for(day):
    """Index of the sign whose monthly Short is made on this day (days 1–12 from January 2027), or None."""
    d = date.fromisoformat(day)
    return d.day - 1 if d >= MONTHLY_FROM and d.day <= 12 else None


def topic(day):
    n = sign_for(day)
    if n is not None:
        return f"{PREFIX}{SIGNS[n]} {year_for(day)}"
    m = month_sign_for(day)
    d = date.fromisoformat(day)
    return "" if m is None else f"{MONTH_PREFIX}{SIGNS[m]} {MONTHS[d.month - 1]} {d.year}"


def month_changes(year, month):
    """[(planet, [(date text, sign index), ...])] through one month (sidereal): the sign on the 1st, then each change."""
    swe = panchang._swe()
    start = swe.julday(year, month, 1, -5.5)
    end = swe.julday(year + (month == 12), month % 12 + 1, 1, -5.5)
    out = []
    for name, body in (("सूर्य", swe.SUN), ("मंगल", swe.MARS), ("बुध", swe.MERCURY), ("शुक्र", swe.VENUS),
                       ("गुरु", swe.JUPITER), ("शनि", swe.SATURN), ("राहु", swe.MEAN_NODE)):
        jd = start
        sign = int(panchang._lon(swe, jd, body) // 30)
        changes = [(f"1 {MONTHS[month - 1]}", sign)]
        while jd < end:
            jd += 1 / 24
            now = int(panchang._lon(swe, jd, body) // 30)
            if now != sign:
                y, m, d, _ = swe.revjul(jd + 5.5 / 24)
                text = f"{int(d)} {MONTHS[int(m) - 1]}"
                if changes[-1][0] == text:      # a change on the same day replaces the sign that held only hours
                    changes.pop()
                changes.append((text, now))
                sign = now
        out.append((name, changes))
        if name == "राहु":
            out.append(("केतु", [(t, (s + 6) % 12) for t, s in changes]))
    return out


def month_facts(sign, year, month):
    return "\n".join(f"{name}: " + "; ".join(f"{t} से {SIGNS[s]} में ({ORDINAL[house(s, sign) - 1]} भाव में)" for t, s in ch)
                     for name, ch in month_changes(year, month))


def transits(year):
    """[(planet, [(date text, sign index), ...])] for Jupiter, Saturn, Rahu and Ketu through the year (sidereal)."""
    swe = panchang._swe()
    out = []
    for name, body in (("गुरु", swe.JUPITER), ("शनि", swe.SATURN), ("राहु", swe.MEAN_NODE)):
        jd, end = swe.julday(year, 1, 1, 0), swe.julday(year + 1, 1, 1, 0)
        sign = int(panchang._lon(swe, jd, body) // 30)
        changes = [("1 जनवरी", sign)]
        while jd < end:
            jd += 0.25
            now = int(panchang._lon(swe, jd, body) // 30)
            if now != sign:
                y, m, d, _ = swe.revjul(jd + 5.5 / 24)
                changes.append((f"{int(d)} {MONTHS[m - 1]}", now))
                sign = now
        out.append((name, changes))
        if name == "राहु":
            out.append(("केतु", [(t, (s + 6) % 12) for t, s in changes]))
    return out


def house(planet_sign, sign):
    """House counted from the sign (the sign itself is the 1st)."""
    return (planet_sign - sign) % 12 + 1


def facts(sign, year):
    lines = []
    for name, changes in transits(year):
        steps = "; ".join(f"{t} से {SIGNS[s]} में ({ORDINAL[house(s, sign) - 1]} भाव में)" for t, s in changes)
        lines.append(f"{name}: {steps}")
    return "\n".join(lines)


RULES = """YEARLY RASHIFAL SHORT: the year {year} for {sign} राशि only (moon sign), as a Short of 40–50 seconds:
exactly 8 scenes, 85–110 Hindi words in total (20 Dec: longer drafts made 63–66 s videos, over the limit). Use ONLY
these computed sidereal (Lahiri) planet positions for {year}, counted from {sign} as the 1st house:
{facts}
Explain in simple Hindi what these mean by traditional Vedic astrology for work, money, family and health, and when
in the year (give the months above). Say once that it is by ज्योतिषीय मान्यता, a general reading by moon sign. No
fear, no guarantees, no money or health advice, no numbers that are not above. First line: a hook for {sign} राशि
about the biggest change of the year. End with one simple traditional उपाय, said as a belief ("मान्यता है कि शनिवार को हनुमान चालीसा पढ़ने से
मन को शांति मिलती है"), never as a promise ("…से शनि दोष कम होगा" is a guarantee: 22 Dec review), and ask
viewers to comment their sign.
title and short_title: the same, at most 60 characters, starting with "{sign} राशि {year}" then a hook (e.g.
"{sign} राशि {year}: शनि का बड़ा बदलाव कब?"), no hashtags. Image prompts: calm Indian devotional scenes, skies,
temples, diyas, no text. NO HUMAN-ANIMAL MIX: never draw the sign's animal as a person's head or body part (21 Dec:
a man with a bull's head); people stay fully human. NO ZODIAC GLYPHS OR SYMBOLS: the picture model draws the
wrong sign (21 Dec: the Aries ram on a वृषभ Short); the sign is named only in the words."""


WORDS = (80, 115)   # spoken Hindi words the Short may have (about 40–52 s with the local voice)
FIT_SECONDS = 52.0  # the narration is gently sped up (at most 10 %) to fit this, under the 55.5 s QC limit


MONTH_RULES = RULES.replace("YEARLY RASHIFAL SHORT: the year {year}", "MONTHLY RASHIFAL SHORT: the month {year}") \
    .replace("for {year}, counted", "for {year}, counted") \
    .replace("when\nin the year (give the months above)", "when\nin the month (give the dates above)") \
    .replace("about the biggest change of the year", "about the biggest change of the month") \
    .replace("starting with \"{sign} राशि {year}\"", "starting with \"{sign} राशि {year}\"") \
    .replace("(e.g.\n\"{sign} राशि {year}: शनि का बड़ा बदलाव कब?\")", "(e.g.\n\"{sign} राशि {year}: किस तारीख़ से बदलेगा समय?\")")


def rules_for(topic_text):
    if topic_text.startswith(MONTH_PREFIX):
        name, month, year = topic_text[len(MONTH_PREFIX):].split()
        return MONTH_RULES.format(year=f"{month} {year}", sign=name,
                                  facts=month_facts(SIGNS.index(name), int(year), MONTHS.index(month) + 1))
    if not topic_text.startswith(PREFIX):
        return ""
    name, year = topic_text[len(PREFIX):].split()
    sign = SIGNS.index(name)
    return RULES.format(year=year, sign=name, facts=facts(sign, int(year)))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "topic":
        print(topic(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
