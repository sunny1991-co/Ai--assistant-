"""kumbh_talk.py YYYY-MM-DD: the day's script (scripts/kumbh/DATE.txt) becomes three talks in day/khoj.json, in the fixed voice of कुंभ भाग्य दीप."""
import json,sys,re
R="/home/user/Ai--assistant-/studio/lab/"; d=sys.argv[1]; P=re.split(r"\n\[\d+\]\n",open(f"{R}scripts/kumbh/{d}.txt").read())[1:]; J=json.load(open(R+"day/khoj.json")); V=json.load(open(R+"channels/kumbh-voice.json"))
n=len(P); L=[sum(len(x) for x in P[:i+1]) for i in range(n)]; T=L[-1]; G=[[],[],[]]
for x,l in zip(P,L): G[min(2,int((l-len(x)/2)*3/T))].append(x.strip())
how=V["how"]
J.update(talks=[{**V,"name":f"kd{d[-2:]}{i+1}","how":how,"text":"\n".join(g),"takes":1} for i,g in enumerate(G)],todo=[f"kd{d[-2:]}{i+1}" for i in range(3)],run=f"Kumbh voice {d}"); json.dump(J,open(R+"day/khoj.json","w"),ensure_ascii=False,indent=1); print([(t["name"],len(t["text"].split())) for t in J["talks"]])
