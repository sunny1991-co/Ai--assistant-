"""Today's news for the exam quiz channel: only trusted feeds, only stories that pass the safety rules.

Owner (19 Dec): "pure world ki latest aur india se related news ... phele ye check kare ki us din log kya search kar
rahe hai phir uski sahi news nikale", with the legal rules agreed in chat:
  • trusted sources only: official (PIB, RBI, ...) and big news agencies / papers; nothing is copied, we only take
    facts and write our own questions;
  • the 2-source rule: a story is used only if an official source published it, or at least two different
    publishers carry it;
  • sensitive stories never go out automatically: BLOCK (victims, communal violence, suicide ...) are dropped,
    REVIEW (courts, arrests, elections, defence operations ...) are left out of the automatic quiz;
  • what people search today (Google Trends India + search suggestions) moves a story up, never lets a weak one in.

    python studio/current_affairs.py [OUT.json]      → verified stories of the last 36 hours (for a look)
"""
import email.utils
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

UA = "Mozilla/5.0 (compatible; quiz-studio)"
# (name, url, kind). kind "official" = the government body itself (a primary source on its own).
FEEDS = (
    ("PIB", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3", "official"),
    ("PIB हिंदी", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=2&Regid=3", "official"),
    ("RBI", "https://www.rbi.org.in/pressreleases_rss.xml", "official"),
    ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss", "news"),
    ("The Hindu", "https://www.thehindu.com/news/international/feeder/default.rss", "news"),
    ("The Hindu", "https://www.thehindu.com/sci-tech/feeder/default.rss", "news"),
    ("Indian Express", "https://indianexpress.com/section/india/feed/", "news"),
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml", "news"),
    ("BBC हिंदी", "https://feeds.bbci.co.uk/hindi/rss.xml", "news"),
    # Google News: many publishers at once; each item names its publisher ("Title - Publisher")
    ("Google News", "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en", "aggregator"),
    ("Google News", "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-IN&gl=IN&ceid=IN:en", "aggregator"),
    ("Google News", "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=en-IN&gl=IN&ceid=IN:en", "aggregator"),
)
TRENDS = "https://trends.google.com/trending/rss?geo=IN"
SEARCH_SEEDS = ("current affairs today", "aaj ka current affairs", "करंट अफेयर्स")
# Only these publishers count towards the 2-source rule when they come through Google News.
TRUSTED = ("pib", "press information bureau", "rbi", "reserve bank", "pti", "press trust", "ani", "reuters",
           "associated press", "ap news", "bbc", "the hindu", "indian express", "hindustan times", "times of india",
           "ndtv", "livemint", "mint", "economic times", "business standard", "deccan herald", "the tribune",
           "dd news", "doordarshan", "all india radio", "news on air", "isro", "the print", "theprint", "scroll",
           "down to earth", "al jazeera", "the guardian", "dainik jagran", "amar ujala", "dainik bhaskar",
           "jansatta", "navbharat times", "aaj tak", "abp", "india today", "zee news", "wion", "firstpost")

BLOCK = re.compile(r"\b(rape[ds]?|raping|sexual(ly)? assault\w*|molest\w*|pocso|minor girl|acid attack|suicide|"
                   r"lynch\w*|communal|riot\w*|beheaded|gang-?raped|honou?r killing|obscene|porn\w*)\b|"
                   r"बलात्कार|दुष्कर्म|यौन|छेड़छाड़|आत्महत्या|खुदकुशी|लिंचिंग|सांप्रदायिक|दंगा|दंगे", re.I)
REVIEW = re.compile(r"\b(court|supreme court|high court|hearing|bail|arrest\w*|accused|alleged\w*|allegation\w*|fir|"
                    r"cbi|enforcement directorate|raid\w*|probe|scam|chargesheet|election\w*|poll[s]?|exit poll|"
                    r"voting|campaign|encounter|terror\w*|militant\w*|operation|killed|dead|death toll|murder\w*|"
                    r"temple|mosque|church|caste|religio\w*|protest\w*|clash\w*|controvers\w*|slams|attacks?)\b|"
                    r"अदालत|न्यायालय|सुनवाई|ज़मानत|जमानत|गिरफ्तार|गिरफ़्तार|आरोप|छापा|घोटाला|चुनाव|मतदान|"
                    r"मुठभेड़|आतंक|हत्या|मौत|मंदिर|मस्जिद|जाति|धर्म|विरोध|प्रदर्शन|विवाद", re.I)
# What exam papers ask about: schemes, appointments, awards, reports and rankings, firsts, science and space,
# economy, environment, defence exercises, summits and agreements, sports results, important days.
EXAM = re.compile(r"\b(scheme|yojana|mission|launch\w*|inaugurat\w*|appoint\w*|named|elected|award\w*|prize|"
                  r"index|ranking|report|survey|summit|conference|mou|agreement|pact|treaty|partnership|"
                  r"isro|nasa|satellite|rocket|space|gdp|inflation|repo rate|rbi|budget|gst|tax|exports?|"
                  r"tiger|wildlife|ramsar|wetland|national park|gi tag|unesco|heritage|climate|cop\d*|"
                  r"exercise|navy|air force|army|missile|first|record|world|international day|anniversary|"
                  r"championship|medal|trophy|cup|olympic|policy|bill|act|amendment|ministry|minister)\b|"
                  r"योजना|मिशन|लॉन्च|शुभारंभ|नियुक्त|पुरस्कार|सम्मान|सूचकांक|रिपोर्ट|सम्मेलन|समझौता|"
                  r"इसरो|उपग्रह|अंतरिक्ष|जीडीपी|महंगाई|रेपो|बजट|निर्यात|बाघ|विरासत|जलवायु|अभ्यास|मिसाइल|"
                  r"पहला|पहली|रिकॉर्ड|विश्व|दिवस|पदक|ट्रॉफी|नीति|विधेयक|मंत्रालय", re.I)
STOP = set("a an the of in on at to for and or is are was were be by with from as its it this that new after over "
           "into about says said will has have had not no up out more than first india indian govt government "
           "news today day latest live update updates".split())


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def _when(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        d = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(raw, name, kind):
    """RSS or Atom → [{"title", "summary", "url", "publisher", "kind", "when"}]."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    out = []
    atom = "{http://www.w3.org/2005/Atom}"
    items = root.iter("item") if root.find(".//item") is not None else root.iter(atom + "entry")
    for it in items:
        def text(tag):
            el = it.find(tag)
            if el is None:
                el = it.find(atom + tag)
            return (el.text or "") if el is not None else ""
        title = clean(text("title"))
        if not title:
            continue
        link = text("link").strip()
        if not link:
            el = it.find(atom + "link")
            link = el.get("href", "") if el is not None else ""
        publisher = name
        if kind == "aggregator":
            src = it.find("source")
            m = re.match(r"^(.*)\s+-\s+([^-]{2,60})$", title)
            if src is not None and (src.text or "").strip():
                publisher = src.text.strip()
            elif m:
                publisher = m.group(2).strip()
            if m:
                title = m.group(1).strip()
        out.append({"title": title, "summary": clean(text("description") or text("summary"))[:600], "url": link,
                    "publisher": publisher, "kind": kind, "when": _when(text("pubDate") or text("updated")
                                                                         or text("published"))})
    return out


def trusted(item):
    if item["kind"] in ("official", "news"):
        return True
    p = item["publisher"].lower()
    return any(t in p for t in TRUSTED)


def collect(get=_get, now=None, hours=36):
    """All trusted items of the last `hours`, and the feeds that answered."""
    now = now or datetime.now(timezone.utc)
    items, report = [], []
    for name, url, kind in FEEDS:
        try:
            got = parse_feed(get(url), name, kind)
        except Exception as e:  # noqa: BLE001 — a feed that does not answer is skipped, never fatal
            report.append(f"✖ {name}: {type(e).__name__}")
            continue
        fresh = [x for x in got if x["when"] is None or now - x["when"] <= timedelta(hours=hours)]
        fresh = [x for x in fresh if trusted(x)]
        report.append(f"✔ {name}: {len(fresh)}")
        items += fresh
    return items, report


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", text.lower()) if w not in STOP and len(w) > 2}


def similar(a, b):
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def group(items, threshold=0.5):
    """Same event from different publishers → one story: {"title", "items": [...]}."""
    stories = []
    for it in items:
        for s in stories:
            if similar(it["title"], s["title"]) >= threshold:
                s["items"].append(it)
                break
        else:
            stories.append({"title": it["title"], "items": [it]})
    return stories


def trending(get=_get):
    """What India searches today: Google Trends daily searches + suggestions for current affairs."""
    out = []
    try:
        root = ET.fromstring(get(TRENDS))
        out += [clean(t.text) for t in root.iter("title") if t.text and "Daily Search Trends" not in t.text]
    except Exception:  # noqa: BLE001
        pass
    for seed in SEARCH_SEEDS:
        try:
            t = get("https://suggestqueries.google.com/complete/search?client=firefox&hl=hi&gl=in&q="
                    + urllib.parse.quote(seed)).decode("utf-8", "replace")
            out += [str(x) for x in (json.loads(t[t.index("["):])[1] or [])]
        except Exception:  # noqa: BLE001
            pass
    return [x for x in dict.fromkeys(out) if x]


def judge(story, searches=()):
    """Adds the checks to a story: sources, verified (2-source rule), safety, exam score, search match."""
    text = " ".join(f"{x['title']} {x['summary']}" for x in story["items"])
    publishers = sorted({x["publisher"] for x in story["items"]})
    official = any(x["kind"] == "official" for x in story["items"])
    story["publishers"] = publishers
    story["official"] = official
    story["verified"] = official or len({p.lower() for p in publishers}) >= 2
    story["safety"] = "block" if BLOCK.search(text) else "review" if REVIEW.search(story["title"]) else "ok"
    story["searched"] = [q for q in searches if len(words(q)) and similar(q, story["title"]) >= 0.6][:3]
    story["score"] = (len(EXAM.findall(text)) + 3 * official + 2 * min(4, len(publishers)) + 4 * bool(story["searched"]))
    story["text"] = text[:2000]
    story["sources"] = [{"name": x["publisher"], "url": x["url"]} for x in story["items"]][:4]
    return story


def usable(stories):
    """Only verified, safe stories, best for exams first."""
    keep = [s for s in stories if s["verified"] and s["safety"] == "ok" and s["score"] > 0]
    return sorted(keep, key=lambda s: -s["score"])


def today(get=_get, now=None, searches=None):
    items, report = collect(get, now)
    searches = trending(get) if searches is None else searches
    stories = [judge(s, searches) for s in group(items)]
    held = [s for s in stories if s["safety"] != "ok" and s["verified"]]
    good = usable(stories)
    log(f"news: {len(items)} items → {len(stories)} stories → {len(good)} verified and safe "
        f"({len(held)} held back by the safety rules); searches: {len(searches)}")
    return {"stories": good[:40], "held": [{"title": s["title"], "why": s["safety"]} for s in held][:30],
            "feeds": report, "searches": searches[:30]}


if __name__ == "__main__":
    got = today()
    for s in got["stories"]:
        s.pop("items", None)
    text = json.dumps(got, ensure_ascii=False, indent=1, default=str)
    if len(sys.argv) > 1:
        open(sys.argv[1], "w", encoding="utf-8").write(text)
    else:
        print(text)
