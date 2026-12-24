"""Read only: which kind of story goes best for the devotion and the mystery channel? Ordinary Shorts, 5-25 days old, newest first, small channels; the best are watched whole.  python studio/lab/themes.py"""
import datetime, json, re, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr, video_watch
now = datetime.datetime.now(datetime.timezone.utc); iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
G = "शिव|shiv|mahadev|महादेव|हनुमान|hanuman|bajrang|गणेश|ganesh|कृष्ण|krishna|kanha|राम|ram|काली|kali|पार्वती|parvati|भोले|bhole|शनि|shani|रावण|ravan|नरसिंह|narsi|विष्णु|vishnu"
Q = {"B shiv_krodh": ("shiv ji ko krodh aaya kahani shorts ai", G), "B gods_fight": ("hanuman ji vs yuddh ai animation shorts", G), "B bal_hanuman": ("bal hanuman ai animation shorts", G), "B shiv_parvati_ganesh_family": ("shiv parvati ganesh kahani animation shorts", G), "B krishna_leela": ("bal krishna leela ai animation shorts", G),
     "B god_helps_poor": ("भगवान ने गरीब भक्त की मदद की कहानी shorts", G + "|भगवान|bhagwan|bhakt|भक्त"), "B kali_narsimha": ("maa kali narasimha avatar krodh shorts", G), "B why_mystery": ("हनुमान जी शिव जी रहस्य क्यों shorts", G),
     "K mystery_place": ("रहस्यमयी जगह मंदिर रहस्य shorts", "रहस्य|rahasya|mystery|mysterious|मंदिर|mandir|temple|राज"), "K true_event": ("सच्ची घटना रहस्य ai shorts hindi", "सच|true|घटना|रहस्य|mystery|real"), "K inventions_why": ("ऐसा क्यों होता है 3d shorts hindi", "क्यों|kyu|kyo|why|कैसे|kaise"),
     "K survival": ("survival story hindi shorts ai", "surviv|बच|ज़िंदा|जिंदा|zinda|story|कहानी")}
ask = ("Watch this whole Short with sound. Strict, concrete. One JSON object only, short values in simple Hindi: \"story\": 2 lines; \"first_2_seconds\": words and picture; \"voice\"; \"picture\": how much really moves; \"shots\": number; \"why_people_stay\"; \"weakest_thing\"; \"score\": 0-10.")
def job(n):
    q, need = Q[n]
    try:
        ids = [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "date", "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short", "publishedAfter": iso(25), "publishedBefore": iso(5)}).get("items", [])]
        v = [x for x in cr.videos(list(dict.fromkeys(ids))) if x["seconds"] <= 180 and re.search(need, x["title"], re.I)]; subs = {}; cs = list({x["channel_id"] for x in v})
        for c in cr.get("channels", {"part": "statistics", "id": ",".join(cs[:50])})["items"] if cs else []: subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
        one = {}
        for x in v:
            if subs.get(x["channel_id"], 1e9) < 50000: one.setdefault(x["channel_id"], x)
        w = sorted(one.values(), key=lambda x: -x["views"]); z = [x["views"] for x in w]
        r = [f"THEME {n} | channels {len(z)} | median {st.median(z) if z else 0:.0f} | 10k+ {sum(a >= 1e4 for a in z)} | 1lakh+ {sum(a >= 1e5 for a in z)}"] + [f"HIT {n} | {x['views']} | subs {subs[x['channel_id']]} | {x['seconds']}s | {x['id']} | {x['channel']} | {x['title'][:95]}" for x in w[:5]]
        for x in w[:1]:
            for _ in range(2):
                try: r.append(f"SAW {n} {x['id']} " + json.dumps(video_watch.ask(video_watch.youtube_part(x["id"]), video_watch.keys("khoj" if n[0] == "K" else "sanatan")[:1], models=("gemini-flash-lite-latest",), prompt=ask, pause=3), ensure_ascii=False)); break
                except Exception as e: err = f"SAW {n} {type(e).__name__} {str(e)[:80]}"; time.sleep(5)  # noqa: BLE001,E701
            else: r.append(err)
        return r
    except Exception as e: return [f"THEME {n} {type(e).__name__} {str(e)[:140]}"]  # noqa: BLE001,E701
with ThreadPoolExecutor(6) as p:
    for o in p.map(job, Q): print("\n".join(o), flush=True)
print("THEME units", dict(cr.UNITS))
