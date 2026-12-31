"""Read only: how do long films (over 4 minutes) on temples run?  A: most seen of the last year. B: fair sample, 15-120 days old, by relevance, channels under 1 lakh: median views.  python studio/lab/themes.py"""
import datetime,re,statistics as st,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import channel_review as cr
now=datetime.datetime.now(datetime.timezone.utc); iso=lambda d:(now-datetime.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
Q={'mesh': ('मेष राशि 2027 राशिफल', 'मेष|mesh|aries'), 'vrishabh': ('वृषभ राशि 2027 राशिफल', 'वृषभ|vrishabh|vrishabha|taurus|वृष'), 'mithun': ('मिथुन राशि 2027 राशिफल', 'मिथुन|mithun|gemini'), 'kark': ('कर्क राशि 2027 राशिफल', 'कर्क|kark|cancer'), 'singh': ('सिंह राशि 2027 राशिफल', 'सिंह|singh|leo'), 'kanya': ('कन्या राशि 2027 राशिफल', 'कन्या|kanya|virgo'), 'tula': ('तुला राशि 2027 राशिफल', 'तुला|tula|libra'), 'vrishchik': ('वृश्चिक राशि 2027 राशिफल', 'वृश्चिक|vrishchik|vrischik|scorpio'), 'dhanu': ('धनु राशि 2027 राशिफल', 'धनु|dhanu|sagittarius'), 'makar': ('मकर राशि 2027 राशिफल', 'मकर|makar|capricorn'), 'kumbh': ('कुंभ राशि 2027 राशिफल', 'कुंभ|kumbh|aquarius|कुम्भ'), 'meen': ('मीन राशि 2027 राशिफल', 'मीन|meen|pisces')}
def one(n):
    q,w=Q[n]; r=[]
    try:
        for tag,o,lo,hi in (("TOP","viewCount",0,60),("FAIR","relevance",3,60)):
            ids=[i["id"]["videoId"] for i in cr.get("search",{"part":"id","q":q,"type":"video","order":o,"maxResults":50,"regionCode":"IN","relevanceLanguage":"hi","videoDuration":"medium","publishedAfter":iso(hi),"publishedBefore":iso(lo)}).get("items",[])]
            v=[x for x in cr.videos(ids) if re.search(w,x["title"],re.I)]; subs={}; cs=list({x["channel_id"] for x in v})
            for c in cr.get("channels",{"part":"statistics","id":",".join(cs)})["items"] if cs else []: subs[c["id"]]=int(c["statistics"].get("subscriberCount",0))
            if tag=="FAIR":
                b={}
                for x in v:
                    if subs.get(x["channel_id"],1e9)<100000: b.setdefault(x["channel_id"],x)
                m=[x["views"] for x in b.values()]; r.append(f"FAIR {n} | small channels {len(m)} | median {st.median(m) if m else 0:.0f} | 10k+ {sum(x>=1e4 for x in m)} | 1lakh+ {sum(x>=1e5 for x in m)}"); v=list(b.values())
            for x in sorted(v,key=lambda x:-x["views"])[:2]: r.append(f"{tag} {n} | {x['views']} | subs {subs.get(x['channel_id'])} | {x['seconds']}s | {str(x.get('published',''))[:10]} | {x['id']} | {x['channel']} | {x['title'][:100]}")
    except Exception as e: r.append(f"{n} {type(e).__name__} {str(e)[:150]}")
    return r
for c in cr.get("channels",{"part":"snippet,brandingSettings,status","id":"UC6uozSv1Qtvj48G8AoVI9ZA"})["items"]:   # our own channel as YouTube shows it
    s=c["snippet"]; b=c.get("brandingSettings",{}); print("OURS",s["title"],"|",s.get("customUrl"),"| banner",bool(b.get("image",{}).get("bannerExternalUrl")),"| country",s.get("country"),"| kids",c.get("status",{}).get("madeForKids"),"| keywords",b.get("channel",{}).get("keywords")); print("OURS-D",s["description"].replace("\n"," / ")); print("OURS-P",s["thumbnails"]["high"]["url"])
for x in cr.get("videos",{"part":"snippet,status,statistics","id":"rTFIdQhFIj8"})["items"]: print("FILM",x["status"].get("privacyStatus"),x["statistics"],x["snippet"]["publishedAt"],x["snippet"]["title"])
for cat in ():      # what India watches most right now
  for x in cr.get("videos",{"part":"snippet,statistics","chart":"mostPopular","regionCode":"IN","maxResults":50})["items"]: print("HOT",x["statistics"].get("viewCount"),"|",x["snippet"]["channelTitle"],"|",x["snippet"]["title"][:90],"|",x["snippet"].get("defaultAudioLanguage"))
if "all" in sys.argv:
  with ThreadPoolExecutor(8) as p:
      for o in p.map(one,Q): print("\n".join(o),flush=True)
  print("units",dict(cr.UNITS))
# views 31-1441
W="पीपल|peepal|pipal|pipal"
for q in ("पीपल के पेड़ के नीचे दीया जलाने के फायदे","पीपल पर दीपक जलाने का तरीका शनिवार"):
    for d in ("medium","short","long"):
        ids=[i["id"]["videoId"] for i in cr.get("search",{"part":"id","q":q,"type":"video","order":"relevance","maxResults":50,"regionCode":"IN","relevanceLanguage":"hi","videoDuration":d,"publishedAfter":iso(365),"publishedBefore":iso(3)}).get("items",[])]
        v=[x for x in cr.videos(ids) if re.search(W,x["title"],re.I)]; subs={}; cs=list({x["channel_id"] for x in v})
        for c in cr.get("channels",{"part":"statistics","id":",".join(cs)})["items"] if cs else []: subs[c["id"]]=int(c["statistics"].get("subscriberCount",0))
        b={}
        for x in v:
            if subs.get(x["channel_id"],1e9)<100000: b.setdefault(x["channel_id"],x)
        m=sorted((x["views"] for x in b.values()),reverse=True); print("PI",d,q[:22],"| all",len(v),"small",len(m),"median",st.median(m) if m else 0,m[:12],flush=True)
        for x in sorted(v,key=lambda x:-x["views"])[:7]: print("PT",x["views"],subs.get(x["channel_id"]),x["seconds"],str(x["published"])[:10],x["channel"][:20],"|",x["title"][:85],flush=True)
