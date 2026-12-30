"""Read only: how do long films (over 4 minutes) on temples run?  A: most seen of the last year. B: fair sample, 15-120 days old, by relevance, channels under 1 lakh: median views.  python studio/lab/themes.py"""
import datetime,re,statistics as st,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import channel_review as cr
now=datetime.datetime.now(datetime.timezone.utc); iso=lambda d:(now-datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
Q={"kedar2013":("केदारनाथ 2013 की पूरी कहानी","kedar|केदार"),"kedar_story":("केदारनाथ मंदिर की कहानी इतिहास रहस्य","kedar|केदार"),"kedar_anim":("kedarnath story animation hindi","kedar|केदार"),
"badri":("बद्रीनाथ मंदिर की कहानी रहस्य","badri|बद्री|बदरी"),"badri_diya":("बद्रीनाथ 6 महीने अखंड ज्योति दीया","badri|बद्री|बदरी|kedar|केदार|दीप|ज्योति"),"somnath":("सोमनाथ मंदिर की कहानी इतिहास","somnath|सोमनाथ"),
"jagannath":("जगन्नाथ पुरी मंदिर रहस्य कहानी","jagan|जगन्नाथ|puri|पुरी"),"sankranti":("मकर संक्रांति क्यों मनाते हैं कहानी","sankranti|संक्रांति|संक्रान्ति")}
def one(n):
    q,w=Q[n]; r=[]
    try:
        for tag,o,lo,hi in (("TOP","viewCount",0,400),("FAIR","relevance",15,120 if n!="sankranti" else 400)):
            ids=[i["id"]["videoId"] for i in cr.get("search",{"part":"id","q":q,"type":"video","order":o,"maxResults":50,"regionCode":"IN","relevanceLanguage":"hi","videoDuration":"medium","publishedAfter":iso(hi),"publishedBefore":iso(lo)}).get("items",[])]
            v=[x for x in cr.videos(ids) if re.search(w,x["title"],re.I)]; subs={}; cs=list({x["channel_id"] for x in v})
            for c in cr.get("channels",{"part":"statistics","id":",".join(cs)})["items"] if cs else []: subs[c["id"]]=int(c["statistics"].get("subscriberCount",0))
            if tag=="FAIR":
                b={}
                for x in v:
                    if subs.get(x["channel_id"],1e9)<100000: b.setdefault(x["channel_id"],x)
                m=[x["views"] for x in b.values()]; r.append(f"FAIR {n} | small channels {len(m)} | median {st.median(m) if m else 0:.0f} | 10k+ {sum(x>=1e4 for x in m)} | 1lakh+ {sum(x>=1e5 for x in m)}"); v=list(b.values())
            for x in sorted(v,key=lambda x:-x["views"])[:6 if tag=="TOP" else 4]: r.append(f"{tag} {n} | {x['views']} | subs {subs.get(x['channel_id'])} | {x['seconds']}s | {str(x.get('published',''))[:10]} | {x['id']} | {x['channel']} | {x['title'][:100]}")
    except Exception as e: r.append(f"{n} {type(e).__name__} {str(e)[:150]}")
    return r
with ThreadPoolExecutor(8) as p:
    for o in p.map(one,Q): print("\n".join(o),flush=True)
print("units",dict(cr.UNITS))
