"""Read only, fair sample: ordinary Shorts (newest first, 7-21 days old, not the most viewed) of small Hindi channels, topic by topic, and how steady those channels are.  python studio/lab/newniche.py"""
import datetime, os, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json, time
import channel_review as cr, video_watch
now = datetime.datetime.now(datetime.timezone.utc); iso = lambda d: (now - datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
# topic: (searches, words of which the title needs one)
Q = {"body": (["शरीर में क्या होता है shorts", "sharir ke andar kya hota hai 3d"], "शरीर|sharir|sarir|body|पेट|pet |दिल|dil|दिमाग|dimag|brain|kidney|liver|lungs|खाली|khali|खाने|khane|health|blood|खून|नींद|neend"),
     "horror": (["bhoot ki kahani animation shorts", "horror story hindi shorts"], "भूत|bhoot|horror|चुड़ैल|chudail|haunted|डर|dar"),
     "family_story": (["emotional hindi moral story ai animation shorts", "माँ बेटा कहानी animation shorts"], "कहानी|kahani|story|माँ|maa|पापा|papa|सास|moral|गरीब"),
     "kids_story": (["बच्चों की कहानी cartoon shorts", "jungle ki kahani cartoon shorts"], "कहानी|kahani|story|cartoon|कार्टून|शेर|खरगोश|moral"),
     "psychology": (["मनोविज्ञान तथ्य shorts", "psychology facts hindi shorts"], "psycholog|मनोवि|facts|दिमाग|लोग|इंसान"), "space": (["अंतरिक्ष रहस्य shorts hindi", "space facts hindi shorts"], "space|अंतरिक्ष|planet|ग्रह|चाँद|moon|sun|सूरज|earth|पृथ्वी|black hole|galaxy|nasa"),
     "animals": (["जानवरों के रोचक तथ्य shorts", "animal facts hindi shorts"], "animal|जानवर|शेर|साँप|सांप|snake|पक्षी|bird|मछली|fish|हाथी|facts"), "what_if": (["क्या होगा अगर shorts", "what if hindi shorts"], "अगर|agar|what if"),
     "history": (["इतिहास की कहानी shorts ai", "महाराणा प्रताप शिवाजी shorts"], "इतिहास|history|राजा|महाराणा|शिवाजी|युद्ध|raja|itihas|वीर"), "law": (["कानूनी अधिकार shorts hindi", "police rights hindi shorts"], "कानून|kanoon|law|अधिकार|police|पुलिस|court|धारा|rights|वकील"),
     "money": (["पैसे की बातें shorts hindi", "finance tips hindi shorts"], "पैसे|paise|money|finance|बैंक|bank|loan|invest|sip|अमीर"), "motivation": (["motivational story hindi shorts ai", "प्रेरक कहानी shorts"], "motivat|प्रेर|सफल|story|कहानी|success"),
     "gk_quiz": (["gk question hindi shorts", "paheli shorts hindi"], "gk|quiz|सवाल|question|पहेली|paheli|riddle"), "bhakti_story": (["krishna story ai animation shorts hindi", "हनुमान जी कहानी shorts"], "कृष्ण|krishna|हनुमान|hanuman|शिव|shiv|राम|ram|भगवान|गणेश"),
     "tech_how": (["कैसे काम करता है 3d animation shorts hindi", "how it works hindi shorts"], "कैसे|kaise|how|works|machine|मशीन|engine"), "sheru_ai_animals": (["sheru bhai shorts", "cat ai story hindi shorts"], "sheru|शेरू|cat|बिल्ली|monkey|बंदर|lion")}
ask = ("Watch this whole Short with sound. Strict, concrete. One JSON object only, short values in simple Hindi: \"story\": in 2 lines; \"who\": which characters; \"first_2_seconds\"; \"voice\": narrator or characters talking, how many voices, any child; \"picture\": how much really moves, lips move or not; \"shots\": number; \"why_people_stay\"; \"weakest_thing\"; \"score\": 0-10.")
S = {"sheru": (["sheru bhai shorts", "शेरू भाई cartoon shorts"], "sheru|शेरू"), "cat_story": (["cat ai story hindi shorts", "billi ki kahani ai shorts"], "cat|बिल्ली|billi"), "family": Q["family_story"], "body": Q["body"]}
def one(a):
    n, lo, hi = a
    try:
        ids = []
        for q in S[n][0][:2 if n != "body" else 1]: ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "date", "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short", "publishedAfter": iso(hi), "publishedBefore": iso(lo)}).get("items", [])]
        v = [x for x in cr.videos(list(dict.fromkeys(ids))) if x["seconds"] <= 180 and re.search(S[n][1], x["title"], re.I)]; subs = {}; cs = list({x["channel_id"] for x in v})
        for k in range(0, len(cs), 50):
            for c in cr.get("channels", {"part": "statistics", "id": ",".join(cs[k:k + 50])})["items"]: subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
        one = {}
        for x in v:
            if subs.get(x["channel_id"], 1e9) < 30000: one.setdefault(x["channel_id"], x)
        w = [x["views"] for x in one.values()]; r = [f"TIME {n} | {lo}-{hi} days ago | channels {len(w)} | median {st.median(w) if w else 0:.0f} | 10k+ {sum(x >= 1e4 for x in w)} | 1lakh+ {sum(x >= 1e5 for x in w)}"]
        if lo == 7 and n != "body":
            for x in sorted(one.values(), key=lambda x: -x["views"])[:4]: r.append(f"LIKE {n} | {x['views']} | subs {subs[x['channel_id']]} | {x['seconds']}s | {x['id']} | {x['channel']} | {x['title'][:90]}")
            for x in sorted(one.values(), key=lambda x: -x["views"])[:2]:
                for _ in range(2):
                    try: r.append(f"SAW {n} {x['id']} " + json.dumps(video_watch.ask(video_watch.youtube_part(x["id"]), video_watch.keys("quiz")[:1], models=("gemini-flash-lite-latest",), prompt=ask, pause=3), ensure_ascii=False)); break
                    except Exception as e: err = f"SAW {n} {type(e).__name__} {str(e)[:80]}"; time.sleep(5)  # noqa: BLE001,E701
                else: r.append(err)
        return r
    except Exception as e: return [f"TIME {n} {type(e).__name__} {str(e)[:120]}"]  # noqa: BLE001,E701
with ThreadPoolExecutor(8) as p:
    for o in p.map(one, [(n, lo, hi) for n in ("sheru", "cat_story", "family") for lo, hi in ((7, 21), (40, 60), (100, 130))]): print("\n".join(o), flush=True)
print("TIME units", dict(cr.UNITS))
