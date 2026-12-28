"""Two scripts judged without names: each judge reads them in both orders; ten things, ten marks each."""
import os,json,re,time,urllib.request
D="studio/lab/textduel/"; X,Y=[open(D+f).read().strip() for f in("x.txt","y.txt")]
Q=["पहले 5 सेकंड रोकते हैं","शुरू का सवाल आख़िर तक खींचता है","हर पंक्ति पिछली से जुड़ी है","इंसान का दिल दिखता है","हर पंक्ति का चलता हुआ चित्र बन सकता है","भाषा सरल और बोलने में सुंदर","सच्चाई: लोक-कथा को लोक-कथा कहा गया","कोई बात बार-बार नहीं","अंत दिल छूता है और अगले भाग का इंतज़ार जगाता है","भक्ति और सम्मान"]
o=open(D+"order.md").read(); ch=re.match(r"channel:\s*(\w+)",o)[1].upper(); K=os.environ["GEMINI_API_KEY_"+ch]
if ch!="SANATAN": Q[6]="सच्चाई: विज्ञान या इतिहास की हर बात सही"; Q[8]="अंत असरदार है और दोबारा या आगे देखने का मन करता है"; Q[9]="देखने वाले का सम्मान, डराना या झूठा वादा नहीं"
P=lambda a,b:"नीचे एक YouTube video का काम और उस पर लिखी दो scripts हैं। लेखक पता नहीं। सख़्त और निष्पक्ष रहो, आम दर्शक की नज़र से। इन दस बातों पर हर script को 0 से 10 अंक दो:\n"+"\n".join(f"{i+1}. {q}" for i,q in enumerate(Q))+"\n\nसिर्फ JSON दो: {\"A\":[दस अंक],\"B\":[दस अंक],\"A_best\":\"सबसे अच्छी पंक्ति\",\"B_best\":\"सबसे अच्छी पंक्ति\",\"A_weak\":\"सबसे बड़ी कमी\",\"B_weak\":\"सबसे बड़ी कमी\",\"A_facts\":\"तथ्य की कोई गलती या शक\",\"B_facts\":\"तथ्य की कोई गलती या शक\"}\n\n=== काम ===\n"+o.split("\n",1)[1]+"\n\n=== SCRIPT A ===\n"+a+"\n\n=== SCRIPT B ===\n"+b
def ask(p,n=0):
    M=["gemini-3-flash-preview","gemini-flash-lite-latest"]
    for m in (M if n<2 else M[::-1]):          # two judges, each reads both orders
        for _ in range(2):
            try:
                r=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",json.dumps({"contents":[{"parts":[{"text":p}]}],"generationConfig":{"responseMimeType":"application/json"}}).encode(),{"Content-Type":"application/json","x-goog-api-key":K})
                t=json.load(urllib.request.urlopen(r,timeout=150))["candidates"][0]["content"]["parts"]
                return m,json.loads("".join(x.get("text","") for x in t))
            except Exception as e: print(m,type(e).__name__,getattr(e,"code",""),flush=True); time.sleep(8)
S={"x":[],"y":[]}
for n in range(4):
    turn=n%2; m,j=ask(P(Y,X) if turn else P(X,Y),n) or (0,0)
    if not j: continue
    x,y=("B","A") if turn else ("A","B"); S["x"].append(j[x]); S["y"].append(j[y])
    print(n,m,"x",sum(j[x]),"y",sum(j[y])); 
    for k,l in(("x",x),("y",y)): print("  ",k,j[l],"| best:",j[l+"_best"],"| weak:",j[l+"_weak"],"| facts:",j[l+"_facts"])
for k in S: print(k,"mean of each",[round(sum(c)/len(c),1) for c in zip(*S[k])],"total",round(sum(map(sum,S[k]))/max(1,len(S[k])),1))
