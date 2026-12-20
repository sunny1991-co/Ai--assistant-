"""New-year Rashifal series: one Short per sign (owner, 19 Dec: "2027 राशिफल" series, "Haan sab build karo").

The 19 Dec research: single-sign Shorts about the coming year ("कुंभ राशि 2027 की सबसे बड़ी भविष्यवाणी", "तुला राशि
2027 में क्या बदलेगा?") got 3–8 lakh views each in December. From 20 to 31 December one sign a day, मेष first. The
readings rest on the real sidereal (Lahiri) sign changes of Jupiter, Saturn and Rahu–Ketu in the year, computed here
with Swiss Ephemeris, never on guesses.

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


def topic(day):
    n = sign_for(day)
    return "" if n is None else f"{PREFIX}{SIGNS[n]} {year_for(day)}"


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
about the biggest change of the year. End with one simple traditional उपाय and ask viewers to comment their sign.
title and short_title: the same, at most 60 characters, starting with "{sign} राशि {year}" then a hook (e.g.
"{sign} राशि {year}: शनि का बड़ा बदलाव कब?"), no hashtags. Image prompts: the zodiac symbol of {sign} and calm
Indian devotional skies, no text."""


WORDS = (80, 115)   # spoken Hindi words the Short may have (about 40–52 s with the local voice)
FIT_SECONDS = 52.0  # the narration is gently sped up (at most 10 %) to fit this, under the 55.5 s QC limit


def rules_for(topic_text):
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
