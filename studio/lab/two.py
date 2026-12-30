"""Test only: voice takes and free real footage (Pixabay) for a सच समझो Short (airplane window) and an Exam Adda Short (the bird that flies backwards).  python studio/lab/two.py OUT"""
import base64, json, os, sys, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import media, stock
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
K = ["बाइक की टंकी, पीछे से दबी हुई क्यों होती है? सुंदर दिखने के लिए? नहीं... इसमें एक राज़ है!",
     "अगली बार बाइक पर बैठो, तो अपने घुटनों को देखना। वो सीधे, इसी गड्ढे में जाते हैं!",
     "यही इसका असली काम है! घुटने टंकी को पकड़ लेते हैं... और आप और बाइक, एक हो जाते हैं।",
     "मोड़ पर बाइक झुके, या अचानक ब्रेक लगे... यही पकड़, आपको थामे रखती है!",
     "और एक राज़, टंकी के अंदर है! पेट्रोल को कभी, ढक्कन तक मत भरवाना।",
     "धूप में पेट्रोल गर्म होकर, फैलता है! जगह नहीं मिली... तो वो बाहर रिसने लगता है।",
     "यक़ीन नहीं आता? तो नीचे जाओ, और ज़रा ध्यान से देखो..."]
Q = ["ये पक्षी आगे ही नहीं... पीछे की तरफ़ भी उड़ सकता है!", "कौन है ये? बाज़, तोता, हमिंगबर्ड, या कबूतर?",
     "सही जवाब है, हमिंगबर्ड! इसका दिल, एक मिनट में, बारह सौ बार तक धड़क सकता है!",
     "अब आपकी बारी! दुनिया का सबसे बड़ा पक्षी कौन सा है? शुतुरमुर्ग, या एमू? कमेंट में लिखिए!"]
CLIPS = {'peepal': 'banyan tree india', 'family': 'indian family', 'womanin': 'indian woman home', 'student': 'student studying night', 'shopin': 'indian shopkeeper', 'doctor': 'doctor patient check', 'sleep': 'sleepless man bed night', 'call': 'elderly phone call', 'office': 'office worker laptop india', 'bills': 'calculator bills money table', 'calendar': 'calendar pages', 'eclipse': 'solar eclipse', 'wedding': 'indian wedding fire', 'sweeper': 'street sweeper', 'hanuman': 'hanuman statue', 'dungeon': 'dark dungeon stone', 'oil': 'pouring oil', 'road': 'man walking road sunrise', 'door': 'door opening light', 'exam': 'writing exam', 'sewing': 'sewing machine woman', 'jar': 'coins jar saving', 'argue': 'couple argument', 'bridge': 'person climbing mountain sunrise', 'zodiac': 'zodiac constellation', 'sky3': 'dawn sky timelapse', 'drive': 'driving car night road', 'brothers': 'brothers hug', 'sign': 'signing document'}
WIKI = []
EXACT = []
IDS = {'saturn1': 129938, 'saturn2': 133151, 'saturn3': 223676, 'saturn4': 74916, 'jup1': 118001, 'jup2': 160398, 'mars1': 149029, 'mars2': 65129, 'sun1': 374344, 'moon1': 23567, 'moon2': 219754, 'stars1': 119213, 'stars2': 104602, 'astro': 201293, 'diya1': 136381, 'diya2': 44740, 'diya3': 186931, 'diya4': 136504, 'aarti1': 1636, 'aarti2': 444, 'ghat1': 397352, 'ghat2': 260716, 'ghat3': 346724, 'ghat4': 86686, 'ghat5': 1647, 'ghat6': 396895, 'temple1': 110715, 'hanu': 320561, 'temple2': 200024, 'temple3': 442, 'dawn1': 175487, 'dawn2': 204006, 'dawn3': 22609, 'incense': 38137, 'book': 99964, 'rupee1': 253935, 'rupee2': 302977, 'street': 84223, 'village': 137059, 'rain': 212726, 'clock': 8897, 'old': 125430, 'pen': 107240, 'venus': 223486, 'lampflower': 51142}      # {"name": "63189"}: a clip of our store (footage.json), fetched again by its Pixabay number
PICS = []


def hear(path, key):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model", "saarika:v2.5"), ("language_code", "hi-IN")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + path.read_bytes() + f"\r\n--{b}--\r\n".encode()
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.sarvam.ai/speech-to-text", body, {"api-subscription-key": key, "Content-Type": f"multipart/form-data; boundary={b}"}), timeout=90))["transcript"]


def take(job):
    ch, i, text, speaker, pace, temp, env = job
    try:
        key = os.environ[env]
        d = media._post("https://api.sarvam.ai/text-to-speech", {"text": text, "target_language_code": "hi-IN", "speaker": speaker, "model": "bulbul:v3", "pace": pace, "temperature": temp, "speech_sample_rate": 24000}, {"api-subscription-key": key})
        p = out / f"v-{ch}-{speaker}-{i}.wav"; p.write_bytes(base64.b64decode(d["audios"][0])); return f"HEARD {p.name} | {hear(p, key)}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD {ch}-{i} | {type(exc).__name__} {str(exc)[:120]}"


def commons(q):          # real scientific films of Wikimedia Commons, free licences only; the licence is printed for the credit line
    import time; got = []
    try:
        import urllib.parse; time.sleep(8)
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 12, "gsrsearch": q + " filetype:video", "prop": "imageinfo", "iiprop": "url|size|extmetadata"})
        H = {"User-Agent": "Mozilla/5.0 (free footage search; python-urllib)"}
        for n, p in enumerate(json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)).get("query", {}).get("pages", {}).values()):
            i = p["imageinfo"][0]; m = i.get("extmetadata", {}); f = out / f"w-{q.replace(' ', '_')}-{n}{Path(i['url'].split('?')[0]).suffix}"
            lic = m.get("LicenseShortName", {}).get("value", "?")
            time.sleep(4)
            if i["size"] < 230_000_000 and "SA" not in lic:
                f.write_bytes(urllib.request.urlopen(urllib.request.Request(i["url"], headers=H), timeout=300).read())
            got.append(f"HEARD wiki {f.name} {i.get('width')}x{i.get('height')} {i['size']//1000}kB | {lic} | {p['title']} | {str(m.get('Artist', {}).get('value', ''))[:160]}".replace("\n", " "))
    except Exception as exc:  # noqa: BLE001
        got.append(f"HEARD wiki {q} {type(exc).__name__} {str(exc)[:100]}")
    return "\n".join(got)


def pics(q):
    import time, urllib.parse; got = []
    try:
        time.sleep(6); H = {"User-Agent": "Mozilla/5.0 (free footage search; python-urllib)"}
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 25, "gsrsearch": q + " filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1920})
        for n, p in enumerate(json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)).get("query", {}).get("pages", {}).values()):
            i = p["imageinfo"][0]; m = i.get("extmetadata", {}); lic = m.get("LicenseShortName", {}).get("value", "?"); f = out / f"z-{q.replace(' ', '_')}-{n}.jpg"
            if "SA" in lic or "NC" in lic or "ND" in lic or min(i["width"], i["height"]) < 1000: continue
            time.sleep(2); f.write_bytes(urllib.request.urlopen(urllib.request.Request(i.get("thumburl") or i["url"], headers=H), timeout=90).read())
            got.append(f"HEARD pic {f.name} {i['width']}x{i['height']} | {lic} | {p['title']} | {str(m.get('Artist', {}).get('value', ''))[:200]}".replace("\n", " "))
    except Exception as exc:  # noqa: BLE001
        got.append(f"HEARD pic {q} {type(exc).__name__} {str(exc)[:100]}")
    return "\n".join(got)


def clips(job):
    name, q = job; got = []
    try:
        for n, (page, url, w, h, s, tags) in enumerate(stock.videos(q, per_page=12, tags=True)[:3]):
            req = urllib.request.Request(url, headers={"User-Agent": stock.USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(40_000_000)
            f = out / f"c-{name}-{n}.mp4"; f.write_bytes(data); got.append(f"HEARD clip {f.name} {w}x{h} {s}s {page} | {tags[:90]}")
    except Exception as exc:  # noqa: BLE001
        got.append(f"HEARD clip {name} {type(exc).__name__} {str(exc)[:80]}")
    return "\n".join(got)


def again(job):
    name, i = job
    try:
        h = stock._get(stock.VIDEOS, {"id": i}, stock.keys())["hits"][0]; v = next(h["videos"][s] for s in ("large", "medium") if h["videos"].get(s, {}).get("url"))
        (out / f"c-{name}-0.mp4").write_bytes(urllib.request.urlopen(urllib.request.Request(v["url"], headers={"User-Agent": stock.USER_AGENT}), timeout=90).read())
        return f"HEARD again c-{name}-0.mp4 {v.get('width')}x{v.get('height')} {i}"
    except Exception as exc:  # noqa: BLE001
        return f"HEARD again {name} {type(exc).__name__} {str(exc)[:80]}"


KH = os.environ.get("KHOJ_SPEAKER") or "shubh"
jobs = []
with ThreadPoolExecutor(3) as a, ThreadPoolExecutor(6) as b:
    v, c = a.map(take, jobs), b.map(clips, CLIPS.items())
    for line in [*v, *c]:
        print(line, flush=True)
for line in map(again, IDS.items()): print(line, flush=True)
for n, t in enumerate(EXACT):          # one named film: the address from the archive itself, fetched in one go
    import subprocess, urllib.parse
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "titles": t, "prop": "videoinfo", "viprop": "url|size|derivatives"})
    v = list(json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (free footage search; python-urllib)"}), timeout=60))["query"]["pages"].values())[0]["videoinfo"][0]
    d = sorted((x for x in v.get("derivatives", []) if "webm" in x["src"] and x.get("height", 0) <= 1080), key=lambda x: x.get("height", 0)); a = d[-1]["src"] if d else v["url"]
    r = subprocess.run(["curl", "-sS", "-m", "240", "-A", "Mozilla/5.0 (free footage search)", "-o", str(out / f"w-exact{n}.webm"), "-w", "%{http_code} %{size_download}", a], capture_output=True, text=True)
    print("HEARD exact", t, a, r.stdout, r.stderr[:100], flush=True)
for line in [*map(commons, WIKI), *map(pics, PICS)]:
    print(line, flush=True)
# voice: Gemini (day/khoj.json tk1, tk2), Sarvam's free credit of this channel is used up
# w-*: films of Wikimedia Commons, turned into mp4 by the workflow
