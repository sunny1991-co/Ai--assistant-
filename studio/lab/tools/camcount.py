"""Counts camera and gaze in movement texts before the GPU runs.  python camcount.py day/khoj-cine.json [batch or shot names]"""
import json,re,sys,collections
J=json.load(open(sys.argv[1])); want=set(sys.argv[2:]); T={}
for b,v in J.items():
    if isinstance(v,dict):
        for n,t in v.items():
            if isinstance(t,str) and (not want or b in want or n in want): T[n]=t.lower()
C=[("follow",r"camera (?:\w+ ){0,3}(follow|walks|goes with|travels with|glides (?:\w+ )?behind)"),("push",r"(nearer|closer|push|draws in|moves in|towards)"),("pull",r"(pulls? back|backwards|draws back|moves back|away from)"),("side",r"(sideways|slides|glides|pan|along)"),("rise",r"(rises|sinks|tilts|upwards?|downwards?|up to|lowers)"),("around",r"(around|circles|orbit)")]
c=collections.Counter(); noeye=[]
for n,t in T.items():
    cam=" ".join(s for s in re.split(r"(?<=[.])\s",t) if "camera" in s); c[next((k for k,r in C if re.search(r,cam)),"still" if cam else "none")]+=1
    if re.search(r"\b(man|men|woman|women|boy|girl|he|she|people|they)\b",t) and not re.search(r"\b(look|looks|eyes|watch|watches|gaze|from behind|back to us|hands?)\b",t): noeye.append(n)
N=len(T); print(N,"shots",{k:f"{100*v//max(1,N)}%" for k,v in c.most_common()}); print("no word where people look:",noeye)
