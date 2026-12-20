"""What Indian viewers search and watch most, for "सच समझो" (owner: "automatic youtube watch kare, phir jo sabse
jyada search karne wali video hai jo humare channel pr sahi bethe").

Only the allowed ways, the same as the app's 🔎 Trends (web/js/trends.js):
  • Google / YouTube search suggestions (what people type), scored by their rank;
  • with YOUTUBE_API_KEY (GitHub Secret, never printed): the official YouTube Data API v3 — the most viewed
    Hindi videos of the last 30 days for a few seed searches, scored by views per day.
Titles and counts are only a demand signal: nothing is copied from those videos; our script is written fresh
with sources. Every network problem is skipped; an empty list means "pick from the category as before".
"""
import json
import os
import time
import urllib.parse
import urllib.request

SEEDS = {   # per khoj.CATEGORIES name: what a curious Indian family types
    "रोज़मर्रा के रहस्य": ["kyon hota hai", "क्यों होता है", "rochak tathya"],
    "विज्ञान": ["science facts hindi", "विज्ञान कैसे काम करता है"],
    "खेती": ["kaise ugaya jata hai", "खेती कैसे होती है"],
    "चीज़ें कैसे बनती हैं": ["kaise banta hai", "कैसे बनता है factory"],
    "परिवहन": ["train kaise chalti hai", "हवाई जहाज कैसे उड़ता है"],
    "प्रकृति": ["prakriti rahasya", "भारत की अद्भुत जगह"],
    "इतिहास": ["itihas ka sach", "भारत का इतिहास रोचक"],
    "साइबर जागरूकता": ["online fraud kaise hota hai", "cyber fraud se kaise bache"],
    "घर की सुरक्षा": ["gas cylinder safety", "गैस सिलेंडर क्यों", "train safety facts"],
    "क्या सच में": ["kya sach mein", "क्या सच में", "asli sach"],
    "नए नियम": ["naye niyam 1 january", "नए नियम लागू"],
    # 20 Dec niche scan: quick body-science and temple-history Shorts break out even on new, small channels
    "शरीर का विज्ञान": ["body facts in hindi", "शरीर के रोचक तथ्य", "हमें छींक क्यों आती है"],
    "मंदिरों का इतिहास": ["मंदिर का रहस्य", "ancient temple architecture india", "मंदिर कैसे बना"],
}
API = "https://www.googleapis.com/youtube/v3/"
TOP = 30


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; studio)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def suggest(q, yt=True, get=_get):
    url = ("https://suggestqueries.google.com/complete/search?client=firefox&hl=hi&gl=in"
           + ("&ds=yt" if yt else "") + "&q=" + urllib.parse.quote(q))
    try:
        t = get(url)
        return [str(x) for x in (json.loads(t[t.index("["):])[1] or [])]
    except Exception:
        return []


def popular(q, key, get=_get, now=None):
    """[(title, views per day)] of the most viewed Hindi videos of the last 30 days for one search."""
    now = now or time.time()
    after = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 30 * 86400))
    try:
        s = json.loads(get(API + "search?" + urllib.parse.urlencode(dict(
            part="snippet", type="video", maxResults=8, order="viewCount", regionCode="IN",
            relevanceLanguage="hi", publishedAfter=after, q=q, key=key))))
        ids = [x.get("id", {}).get("videoId") for x in s.get("items", [])]
        ids = [i for i in ids if i]
        if not ids:
            return []
        v = json.loads(get(API + "videos?" + urllib.parse.urlencode(dict(part="snippet,statistics", id=",".join(ids), key=key))))
    except Exception:
        return []
    out = []
    for x in v.get("items", []):
        sn, st = x.get("snippet", {}), x.get("statistics", {})
        try:
            age = max(1.0, (now - time.mktime(time.strptime(sn["publishedAt"][:19], "%Y-%m-%dT%H:%M:%S"))) / 86400)
        except (KeyError, ValueError):
            age = 30.0
        out.append((sn.get("title", ""), int(st.get("viewCount", 0) or 0) / age))
    return out


def demand(category, key=None, get=_get, api_queries=2):
    """Top phrases and video titles for a category, best first: [{"q", "score", "where"}]."""
    key = key if key is not None else os.environ.get("YOUTUBE_API_KEY", "")
    seeds = SEEDS.get(category, [])
    score, where = {}, {}
    def add(q, s, w):
        k = q.strip()
        if not k:
            return
        score[k] = score.get(k, 0) + s
        where.setdefault(k, set()).add(w)
    for seed in seeds:
        for yt in (True, False):
            for i, q in enumerate(suggest(seed, yt, get)):
                add(q, 10 - min(9, i), "YT" if yt else "G")
    print(f"YouTube Data API: {'on' if key else 'off (no YOUTUBE_API_KEY secret, search suggestions only)'}", flush=True)
    if key:
        ranked = sorted(score, key=score.get, reverse=True)[:api_queries] or seeds[:api_queries]
        videos = [t for q in ranked for t in popular(q, key, get)]
        if videos:
            best = max(s for _, s in videos) or 1
            top_search = max(score.values(), default=20)
            for title, s in videos:
                add(title, 1.2 * top_search * s / best, "video")   # the most watched title leads the list
    top = sorted(score, key=score.get, reverse=True)[:TOP]
    return [{"q": q, "score": round(score[q], 1), "where": "+".join(sorted(where[q]))} for q in top]
