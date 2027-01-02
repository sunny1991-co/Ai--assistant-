"""Read only: free photos of India through Openverse (no key; CC0, public domain, CC BY only).  Lists, fetches nothing."""
import json, time, urllib.error, urllib.parse, urllib.request
H = {"User-Agent": "free-photo-search/1.0 (python-urllib)"}
for q in ["dhanushkodi", "dhanushkodi church ruins", "pamban bridge", "rameswaram temple", "varanasi ghat", "chitrakoot", "ayodhya", "tulsi manas mandir", "old cinema hall india", "indian village house", "indian farmer oxen", "rajkot", "grocery shop india", "steam train india"]:
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm,by", "page_size": 20}), headers=H), timeout=40)); big = [x for x in d["results"] if (x.get("width") or 0) >= 1280 and (x.get("width") or 0) > (x.get("height") or 1)]
        print(f"OPEN == {q} | {d['result_count']} | wide and big on page one {len(big)}")
        for x in big[:5]: print("OPEN", x["id"], "|", (x.get("title") or "")[:60], "|", x["license"], "|", f"{x['width']}x{x['height']}", "|", (x.get("creator") or "")[:30], "|", x.get("source"), "|", x.get("foreign_landing_url"))
    except urllib.error.HTTPError as e: print("OPEN", q, "HTTP", e.code, e.read()[:120])
    except Exception as e: print("OPEN", q, type(e).__name__, str(e)[:100])
    time.sleep(2)
