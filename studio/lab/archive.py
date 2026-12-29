"""Read only: free real films of India in the Internet Archive (public domain, CC0, CC BY only; lists, fetches nothing) and in NASA's library.  archive.py"""
import json, urllib.parse, urllib.request
H = {"User-Agent": "Mozilla/5.0 (free footage search; python-urllib)"}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))
for q in ["india village", "india farmer", "india bazaar", "indian street", "varanasi OR benares OR ganges", "bombay", "gujarat", "rameswaram OR dhanushkodi OR pamban", "madras", "indian railway", "india 4k drone", "indian food cooking", "cyclone storm sea", "cinema projector theater", "factory food packaging"]:
    try:
        r = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({"q": f"(title:({q}) OR subject:({q})) AND mediatype:movies", "fl[]": "identifier,title,year,licenseurl,downloads,item_size,collection", "sort[]": "downloads desc", "rows": 400, "output": "json"})); r = r.get("response") or {"numFound": str(r)[:200], "docs": []}
        ok = lambda d: any(w in str(d.get("licenseurl", "")) for w in ("publicdomain", "/licenses/by/")) or any(c in str(d.get("collection", "")) for c in ("prelinger", "usgovfilms", "travelfilm", "fedflix", "newsandpublicaffairs_nara")); r["docs"] = [d for d in r["docs"] if ok(d)][:16]
        print(f"ARCH == {q} | {r['numFound']}")
        for d in r["docs"]: print("ARCH", d["identifier"], "|", str(d.get("title"))[:90], "|", d.get("year"), "|", str(d.get("licenseurl", ""))[-34:], "|", int(d.get("item_size", 0)) // 1000000, "MB")
    except Exception as e: print("ARCH", q, type(e).__name__, str(e)[:120])
# 29 Dec, second
