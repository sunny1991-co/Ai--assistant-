"""The second writer: Gemini writes its own script from textduel/order.md (it never sees x.txt) -> y.txt; textduel.py then judges both without names."""
import os,json,re,time,urllib.request
D="studio/lab/textduel/"; o=open(D+"order.md").read(); ch=re.match(r"channel:\s*(\w+)",o)[1].upper(); K=os.environ["GEMINI_API_KEY_"+ch]
P="तुम हिंदी के सबसे अच्छे कहानी लेखकों में से एक हो। नीचे का काम पूरा करो। सिर्फ बोली जाने वाली पंक्तियाँ दो, हर पंक्ति नई line में, बिना नंबर, बिना scene या शीर्षक।\n\n"+o.split("\n",1)[1]
for m in ("gemini-3-flash-preview","gemini-flash-latest","gemini-flash-lite-latest")*2:
    try:
        r=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",json.dumps({"contents":[{"parts":[{"text":P}]}]}).encode(),{"Content-Type":"application/json","x-goog-api-key":K})
        t="".join(x.get("text","") for x in json.load(urllib.request.urlopen(r,timeout=150))["candidates"][0]["content"]["parts"])
        L=[re.sub(r"^[\d०-९]+[.)]\s*","",x).strip(" *") for x in t.splitlines() if x.strip()]
        if len(L)<6: raise ValueError("too short")
        open(D+"y.txt","w").write("\n".join(L)+"\n"); print("WRITER",m,len(L),"lines",len(t.split()),"words"); print("\n".join("Y| "+x for x in L)); break
    except Exception as e: print(m,type(e).__name__,getattr(e,"code",""),flush=True); time.sleep(8)
else: raise SystemExit("no second script")
