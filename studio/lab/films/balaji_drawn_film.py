"""Balaji in moving drawings: takes the times and lines of balaji_film.py, puts the drawn clip nNN in place of vNN, keeps to the good seconds of each clip (balaji_limits.json).
python balaji_drawn_film.py WORKDIR plan      (WORKDIR = bala/w; clips lie in ../look/mo and ../look/mo/clips_hd)"""
import json,sys,os,subprocess
H="/home/user/Ai--assistant-/studio/lab/films/"; os.chdir(sys.argv[1]); LIM=json.load(open(H+"balaji_limits.json")); g={"os":os}; src=open(H+"balaji_film.py").read(); exec(src.split("#==")[0],g)
A=[];t=0
for f,a,b,gap,*_ in g["SEG"]: t+=gap; A.append(t); t+=b-a
SEG=g["SEG"]; g.update(A=A,E=lambda k:A[k]+SEG[k][2]-SEG[k][1],TEND=t); exec(src.split("#==")[1].split("# camera more than")[0],g); SH=g["SHOTS"]; D=g["D"]
M="../look/mo/"
def clip(c):
    n="n"+c[1:] if c[0]=="v" else c.rstrip("0123456789") if c in("rcrack0","rpack0") else c
    for d in (M+"clips_hd/",M,"../look/f/clips_hd/"):
        if os.path.exists(d+n+".mp4"): return n,d+n+".mp4"
    return n,None
if __name__=="__main__":
    miss={}; use={}; need=0
    for i,s in enumerate(SH):
        e=SH[i+1][0] if i+1<len(SH) else D; n,p=clip(s[2]); d=e-s[0]; L=LIM.get(n,[0,4]); use[n]=use.get(n,0)+1
        if p is None or L is None: miss.setdefault(n,[]).append(round(s[0]))
        elif d>L[1]-L[0]+.05: need+=1; print(f"short: {n} at {s[0]:.0f}s needs {d:.1f}, good {L[1]-L[0]:.1f}")
    print(len(SH),"shots",round(D,1),"s; ready",len(SH)-sum(map(len,miss.values())),"; clips missing",len(miss)); print(miss)
