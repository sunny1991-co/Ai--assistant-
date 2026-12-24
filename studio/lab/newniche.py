"""Read only, fair sample: ordinary Shorts (newest first, 7-21 days old, not the most viewed) of small Hindi channels, topic by topic, and how steady those channels are.  python studio/lab/newniche.py"""
import datetime, os, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import channel_review as cr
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
def job(n):
    try:
        ids = []
        for q in Q[n][0]:
            tok = None
            for _ in range(1): ids += [i["id"]["videoId"] for i in cr.get("search", {"part": "id", "q": q, "type": "video", "order": "date", "maxResults": 50, "regionCode": "IN", "relevanceLanguage": "hi", "videoDuration": "short", "publishedAfter": iso(21), "publishedBefore": iso(7)}).get("items", [])]
        v = [x for x in cr.videos(list(dict.fromkeys(ids))) if x["seconds"] <= 180 and re.search(Q[n][1], x["title"], re.I)]; C = {}; cs = list({x["channel_id"] for x in v})
        for k in range(0, len(cs), 50):
            for c in cr.get("channels", {"part": "statistics,snippet,contentDetails", "id": ",".join(cs[k:k + 50])})["items"]: C[c["id"]] = (int(c["statistics"].get("subscriberCount", 0)), int(c["statistics"]["videoCount"]), c["contentDetails"]["relatedPlaylists"]["uploads"], c["snippet"]["publishedAt"][:7], c["snippet"]["title"])
        one = {}
        for x in v:
            if x["channel_id"] in C and C[x["channel_id"]][0] < 30000: one.setdefault(x["channel_id"], x)     # one Short a channel
        w = sorted(x["views"] for x in one.values()); steady = []
        for cid in list(one)[:22]:                                                                            # how do these channels do usually?
            try:
                it = cr.get("playlistItems", {"part": "contentDetails", "playlistId": C[cid][2], "maxResults": 20})["items"]; z = [y["views"] for y in cr.videos([y["contentDetails"]["videoId"] for y in it]) if y["seconds"] <= 180]
                if len(z) >= 5: steady.append((st.median(z), max(z), C[cid][0], C[cid][4]))
            except Exception: pass  # noqa: BLE001
        m = sorted(s[0] for s in steady); pc = lambda t: f"{100 * sum(x >= t for x in w) / max(1, len(w)):.0f}%"
        return [f"FAIR {n} | channels {len(w)} | median {st.median(w) if w else 0:.0f} | 10k+ {pc(1e4)} | 1lakh+ {pc(1e5)} | steady: usual video of {len(m)} channels: median {st.median(m) if m else 0:.0f}, top quarter {m[-max(1, len(m) // 4)] if m else 0:.0f}, channels usual>=10k {sum(x >= 1e4 for x in m)}/{len(m)}"] + [f"BEST {n} | usual {a:.0f} | max {b} | subs {c} | {d}" for a, b, c, d in sorted(steady, reverse=True)[:3]]
    except Exception as e: return [f"FAIR {n} {type(e).__name__} {str(e)[:150]}"]  # noqa: BLE001,E701
with ThreadPoolExecutor(8) as p:
    for o in p.map(job, Q): print("\n".join(o), flush=True)
print("FAIR units", dict(cr.UNITS))
