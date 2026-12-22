"""Which Gemini keys are set, which are the same key under two names, and which Gemini accepts (owner, 21 Dec:
"Tum check karo mene sabhi key add ki hai"). Read-only: one models.list call per distinct key (no generation quota),
then (owner, 22 Dec: "limit kya tum dekhte nahi ho") one tiny one-word request to see whether today's limit is left.
Never prints a key or any part of one.

    python studio/gemini_keys.py
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

NAMES = ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_PARV", "GEMINI_API_KEY_2_PARV",
         "GEMINI_API_KEY_KAHANI", "GEMINI_API_KEY_2_KAHANI", "GEMINI_API_KEY_QUIZ",
         "GEMINI_API_KEY_SANATAN", "GEMINI_API_KEY_2_SANATAN", "GEMINI_API_KEY_KHOJ", "GEMINI_API_KEY_2_KHOJ",
         "GEMINI_API_KEY_MAKEOVER", "GEMINI_API_KEY_2_MAKEOVER")
LIST = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1&key="
ASK = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key="
WHOSE = {"GEMINI_API_KEY": "owner", "GEMINI_API_KEY_QUIZ": "owner (Quiz)", "GEMINI_API_KEY_SANATAN": "wife",
         "GEMINI_API_KEY_KHOJ": "mother"}


def accepted(key, opener=urllib.request.urlopen):
    try:
        with opener(LIST + key, timeout=30) as r:
            json.load(r)
        return "ठीक (Gemini ने माना)"
    except urllib.error.HTTPError as e:
        return {400: "ग़लत key", 403: "ग़लत key / API बंद", 429: "अभी सीमा पर"}.get(e.code, f"HTTP {e.code}")
    except Exception as e:  # noqa: BLE001
        return type(e).__name__


def limit_left(key, opener=urllib.request.urlopen):
    """One tiny request (1 output token): is today's free limit left on this key?"""
    body = json.dumps({"contents": [{"parts": [{"text": "ok"}]}], "generationConfig": {"maxOutputTokens": 1}}).encode()
    req = urllib.request.Request(ASK + key, data=body, headers={"Content-Type": "application/json"})
    try:
        with opener(req, timeout=60) as r:
            json.load(r)
        return "आज की सीमा बाकी"
    except urllib.error.HTTPError as e:
        return {429: "आज की सीमा खत्म (429, 13:30 IST पर नई)", 503: "Gemini व्यस्त (503)"}.get(e.code, f"HTTP {e.code}")
    except Exception as e:  # noqa: BLE001
        return type(e).__name__


def both(key):
    first = accepted(key)
    return first if not first.startswith("ठीक") else f"{first}, {limit_left(key)}"


def report(env=None, check=both):
    env = os.environ if env is None else env
    seen, lines = {}, []
    for name in NAMES:
        v = (env.get(name) or "").strip()
        if not v:
            lines.append(f"{name}: खाली")
        elif v in seen:
            lines.append(f"{name}: भरी — वही key जो {seen[v]}")
        else:
            seen[v] = name
            who = f" [{WHOSE[name]}]" if name in WHOSE else ""
            lines.append(f"{name}{who}: भरी — {check(v)}")
    lines.append(f"अलग-अलग keys: {len(seen)}")
    return lines


if __name__ == "__main__":
    print("\n".join(report()))
