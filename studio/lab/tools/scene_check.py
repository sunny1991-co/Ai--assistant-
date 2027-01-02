"""scene_check.py FILM.py: continuity of a story BEFORE anyone sees it (owner, 25 Dec: "ye galtiyan mujhe dikhane se pehle pakda karo"). Exit 1 = not to be shown.
FILM.py must hold SCENE = {clip: dict(place="lobby", who={"papa":"sit","madam":"kneel"}, tears=False)} for every clip and picture: everybody who can be SEEN in it, also as a shoulder.
board=True: one teacher before a list that is being written, the eyes are on the list.
A person's pose may change only when the new clip has moves=["papa"] (we see him do it) or a new place / later=True begins."""
import sys,os,re
f=sys.argv[1]; src=open(f).read(); a,b=src.split("#==")[:2]; d={"os":os}
import numpy as np; d["np"]=np; d["sfx"]=None; exec(a,d); A=[]; t=0
for _,x,y,g,*_r in d["SEG"]: t+=g; A.append(t); t+=y-x
d.update(A=A,E=lambda k:A[k]+d["SEG"][k][2]-d["SEG"][k][1],TEND=t); exec(b,d); SC=d.get("SCENE"); bad=[]
if not SC: sys.exit("no SCENE table: write who is seen in every clip, sitting or standing, then check again")
SH=sorted(d["SHOTS"],key=lambda s:s[0]); D=d["D"]; ends=[s[0] for s in SH[1:]]+[D]; name=lambda s:s[2] if s[1]=="act" else os.path.splitext(os.path.basename(s[2]))[0]
move=sum(e-s[0] for s,e in zip(SH,ends) if s[1]=="act" and os.path.exists(f"clips/{s[2]}.mp4"))/D
if move<.6: bad.append(f"real motion only {move:.0%} of the time")
pose={}; place=None; here=set(); used={}; tears=[]
for s,e in zip(SH,ends):
    n=name(s); c=SC.get(n)
    if not c: bad.append(f"{s[0]:.1f}s {n}: not in SCENE"); continue
    new=c["place"]!=place or c.get("later")
    if new: pose={}; here=set()
    for w,p in c["who"].items():
        if w in pose and pose[w]!=p and w not in c.get("moves",[]): bad.append(f"{s[0]:.1f}s {n}: {w} was '{pose[w]}', is suddenly '{p}'")
        pose[w]=p
    lines=[k for k in range(len(A)) if A[k]<e-.15 and A[k]+d["SEG"][k][2]-d["SEG"][k][1]>s[0]+.3]
    for k in lines:
        w=d["SEG"][k][4]
        if not c.get("voice_over") and not c.get("board"): used.setdefault(n,set()).add(k)
        if w not in c["who"] and not c.get("voice_over"): bad.append(f"{s[0]:.1f}s {n}: {w} speaks and is not in the picture")
    gone=[w for w in here if w not in c["who"]]
    if gone and not new and not c.get("alone"): bad.append(f"{s[0]:.1f}s {n}: {', '.join(gone)} vanished")
    here=set(c["who"]) if new else here|set(c["who"]); [here.discard(w) for w in c.get("leaves",[])]; place=c["place"]
    if c.get("tears"): tears.append(n)
for n,k in used.items():
    k=sorted(k)      # one clip = one stretch of speech with one feeling, three pieces at most
    if len(k)>3 or k[-1]-k[0]>=len(k): bad.append(f"{n}: one clip under lines {k}, the face cannot fit them all")
if len(set(tears))>1: bad.append("tears in "+", ".join(sorted(set(tears))))
print(f"motion {move:.0%}, {len(SH)} shots"); print("\n".join("FAULT "+x for x in bad) or "continuity ok"); sys.exit(bool(bad))
