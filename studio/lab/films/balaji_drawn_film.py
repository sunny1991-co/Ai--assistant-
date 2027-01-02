"""Balaji in moving drawings: takes the times and lines of balaji_film.py, puts the drawn clip nNN in place of vNN, keeps to the good seconds of each clip (balaji_limits.json).
python balaji_drawn_film.py WORKDIR plan | shots k/n | join      (WORKDIR = bala/w; clips lie in ../look/mo and ../look/mo/clips_hd)"""
import json,sys,os,subprocess
H_="/home/user/Ai--assistant-/studio/lab/films/"; os.chdir(sys.argv[1]); LIM=json.load(open(H_+"balaji_limits.json")); g={"os":os}; src=open(H_+"balaji_film.py").read(); exec(src.split("#==")[0],g)
A=[];t=0
for f,a,b,gap,*_ in g["SEG"]: t+=gap; A.append(t); t+=b-a
SEG=g["SEG"]; g.update(A=A,E=lambda k:A[k]+SEG[k][2]-SEG[k][1],TEND=t); exec(src.split("#==")[1].split("# camera more than")[0],g); exec("Y0=905\n"+src.split("Y0=905\n")[1].split("SCENE={")[0],g); SH=g["SHOTS"]; D=g["D"]
M="../look/mo/"
SUB={124:"n39b",0:"y1",2:"y1",18:"x3",33:"x5",47:"x13",68:"x14",70:"x14",72:"x2",82:"x6",99:"x6",121:"x8",153:"x10",160:"x1",162:"x9",172:"x11",174:"x15",185:"x2",195:"x12",197:"x14"}      # a clip that would come again or looks at us: another drawing, once it is there
for _i,_n in SUB.items():
    if any(os.path.exists(d+_n+".mp4") for d in (M+"clips_hd/",M)): SH[_i]=SH[_i][:2]+(_n,)+SH[_i][3:]
def clip(c):
    n="n"+c[1:] if c[0]=="v" else c.rstrip("0123456789") if c in("rcrack0","rpack0") else c
    for d in (M+"clips_hd/",M,"../look/f/clips_hd/"):
        if os.path.exists(d+n+".mp4"): return n,d+n+".mp4"
    return n,None
import hashlib,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
FPS=30; W,H=1920,1080; BIG="../look/big/"; NF=round(D*FPS); T0=[round(s[0]*FPS) for s in SH]+[NF]; NEW=g["A"][20]      # until 1982 the picture is brown and pale like an old film, then the colour comes
# camera for a shot whose own words did not ask for one: near, far, sideways, never the same twice in a row; a clip seen again is seen from nearer and from another place
MOVE=[((1.0,1.07),(.5,.5),(.5,.47)),((1.08,1.08),(.46,.5),(.54,.5)),((1.12,1.0),(.5,.47),(.5,.5)),((1.08,1.08),(.54,.5),(.46,.5))]      # owner, 31 December: seen from a little way off
AGAIN=[((1.14,1.22),(.44,.46),(.47,.47)),((1.24,1.12),(.55,.47),(.53,.48)),((1.12,1.2),(.5,.45),(.51,.46)),((1.2,1.2),(.45,.47),(.54,.47))]
NEAR={"rcoins":(.6,.55),"n4":(.53,.46),"n30":(.58,.52),"x2":(.46,.36),"n131":(.5,.4),"n55":(.5,.75),"n105":(.45,.5),"n10":(.5,.5)}      # only here the camera goes near: this is what must be seen
def cams():
    HARD={"n13":(.5,.42),"n18":(.6,.36),"n42":(.56,.55),"n48":(.5,.5)}
    n={}; o=[]; a=b=0; hard=0
    for i,s in enumerate(SH):
        c=clip(s[2])[0]; k=n.get(c,0); n[c]=k+1
        if c in NEAR and not k: o.append(((1.0,1.3),(.5,.5),NEAR[c]))
        elif k and i and clip(SH[i-1][2])[0]==c and not hard: o.append(((1.5,1.62),HARD.get(c,(.5,.5)),HARD.get(c,(.5,.5)))); hard=1; b+=1; continue      # twice in a row: wide, then clearly near, then wide again
        elif k: o.append(AGAIN[b%4]); b+=1
        else: o.append(MOVE[a%4]); a+=1
        hard=0
    return o
def big(p,c):                                    # 16 -> 30 pictures a second along the motion, once per clip
    import sys as _s; _s.path.insert(0,H_+"../tools"); import between; os.makedirs(BIG,exist_ok=True); o=BIG+c+".mp4"
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(p): between.go(p,o+".t.mp4",W,H); os.replace(o+".t.mp4",o)
    return o
_y,_x=np.mgrid[0:H,0:W].astype(np.float32); VG=(1-.30*np.clip(np.hypot((_x-960)/1100,(_y-540)/640)-.5,0,1))[...,None]; GR=[np.random.default_rng(i).normal(0,5,(H//2,W//2)).astype(np.float32) for i in range(6)]
def old(im,k,j):                                 # k: 1 = old film, 0 = today
    x=im.astype(np.float32); y=x.mean(2,keepdims=True); x=x+(y*np.float32([.80,.985,1.08])+4-x)*.62*k; return x+cv2.resize(GR[(j//2)%6],(W,H))[...,None]*k
BF="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
def word(t,z,col):
    f=ImageFont.truetype(BF,z); w=int(f.getlength(t)); im=Image.new("RGBA",(w+60,int(z*1.75)),(0,0,0,0)); d=ImageDraw.Draw(im)
    for dy,c in ((6,(0,0,0,140)),(0,(20,10,5,255))): d.text((30,8+dy),t,font=f,fill=c,stroke_width=8,stroke_fill=c)
    d.text((30,8),t,font=f,fill=col); return im
CP=[(round(c[0]*FPS),round(c[1]*FPS),word(c[2],c[5],(255,214,90) if c[3] else (255,255,255))) for c in g["CAP"]]
def slow(c,L,n): return (min(L[1],4.06)-L[0])*FPS/max(1,n-1)
def pick(F,q,e,x,swing):                       # the picture between two pictures; to and fro with a soft turn
    w=e-q
    if swing and w>1:
        y=(x%(2*w)); y=y if y<=w else 2*w-y; r=min(6,w/3)
        y=w-r/2-(w-y)**2/(2*r) if y>w-r else r/2+y*y/(2*r) if y<r and x>=w else y; x=y
    x=min(max(x,0),w); a=int(x); t=x-a
    return F[q+a] if t<.04 or a>=w else cv2.addWeighted(F[q+a],1-t,F[q+a+1],t,0)
SWING={"n43","n84","x2","n36","n61","n64","n45","n89","n74","n110","n131","n30","n67","rfire","rmud","n15","rsteam","n23","rdiya","n49","n55","n80","rseats","n76","n77","n86","n106","n129","n123","n21","n66","n14","rchips","n50","n101"}      # small handwork, steam, sitting: goes to and fro instead of crawling; never a walk
def render(i,cam):
    s=SH[i]; c,p=clip(s[2]); f0,f1=T0[i],T0[i+1]; n=f1-f0; L=LIM.get(c,[0,4]); (z0,z1),a,b=cam
    use=sum(clip(x[2])[0]==c for x in SH[:i]); key=hashlib.md5(json.dumps((["v4"] if slow(c,L,n)<.98 else ["v3"])+[c,f0,f1,L,cam,os.path.getmtime(p),[(x,y) for x,y,_ in CP if x<f1 and y>f0]]).encode()).hexdigest()[:10]; dst=f"../look/shots/{i:03d}-{key}.mp4"
    if os.path.exists(dst): return
    for x in Path("../look/shots").glob(f"{i:03d}-*"): x.unlink()
    v=cv2.VideoCapture(big(p,c)); F=[]
    while 1:
        ok,x=v.read()
        if not ok: break
        F.append(x)
    q=round(L[0]*FPS); e=min(round(L[1]*FPS),len(F)-1); av=e-q; sp=min(1,av/max(1,n-1))
    swing=c in SWING and sp<.7
    if swing: sp=min(.8,max(.62,2*av/max(1,n-1)))
    if use and av>n+6: q+=(av-n) if use%2 else (av-n)//2           # the second time another moment of it
    if sp<.7: print("SLOW",i,c,round(sp,2),flush=True)
    E=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-g","30",dst+".t.mp4"],stdin=subprocess.PIPE)
    for j in range(n):
        t=j/max(1,n-1); zz=z0+(z1-z0)*t; cx=(a[0]+(b[0]-a[0])*t)*W; cy=(a[1]+(b[1]-a[1])*t)*H; hw,hh=W/2/zz,H/2/zz; cx=min(max(cx,hw),W-hw); cy=min(max(cy,hh),H-hh)
        im=cv2.warpAffine(pick(F,q,e,j*sp,swing),np.float32([[zz,0,W/2-cx*zz],[0,zz,H/2-cy*zz]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); fr=f0+j; k=float(np.clip((NEW+1.6-fr/FPS)/1.6,0,1)) if fr/FPS>g["A"][3]-.3 else 0
        im=((old(im,k,fr) if k else im)*VG).clip(0,255).astype(np.uint8)
        for u,w,tx in CP:
            if u<=fr<w:
                al=min(1,(fr-u+1)/6,(w-fr)/5); P=Image.fromarray(im[...,::-1]); y=np.array(tx); y[...,3]=(y[...,3]*al).astype(np.uint8); q_=Image.fromarray(y); P.paste(q_,((W-tx.width)//2,int(905-tx.height//2+14*(1-al))),q_); im=np.asarray(P)[...,::-1]
        E.stdin.write(im.tobytes())
    E.stdin.close(); E.wait(); os.replace(dst+".t.mp4",dst)
if __name__=="__main__" and sys.argv[2]=="plan":
    miss={}; use={}; need=0
    for i,s in enumerate(SH):
        e=SH[i+1][0] if i+1<len(SH) else D; n,p=clip(s[2]); d=e-s[0]; L=LIM.get(n,[0,4]); use[n]=use.get(n,0)+1
        if p is None or L is None: miss.setdefault(n,[]).append(round(s[0]))
        elif d>L[1]-L[0]+.05: need+=1; print(f"short: {n} at {s[0]:.0f}s needs {d:.1f}, good {L[1]-L[0]:.1f}")
    print(len(SH),"shots",round(D,1),"s; ready",len(SH)-sum(map(len,miss.values())),"; clips missing",len(miss)); print(miss); print("stand-ins to come",sorted(set(SUB.values())-{s[2] for s in SH}))

if __name__=="__main__" and sys.argv[2]=="shots":
    a,n=map(int,sys.argv[3].split("/")); os.makedirs("../look/shots",exist_ok=True); C=cams(); cv2.setNumThreads(1); names=sorted({s[2] for s in SH})
    for i in range(len(SH)):
        c,p=clip(SH[i][2])
        if names.index(SH[i][2])%n==a and p and LIM.get(c,0) is not None: render(i,C[i])
    print("done",a,flush=True)
if __name__=="__main__" and sys.argv[2]=="join":
    fs=[sorted(Path("../look/shots").glob(f"{i:03d}-*.mp4")) for i in range(len(SH))]; assert all(fs),[i for i,x in enumerate(fs) if not x]; Path("l.txt").write_text("".join(f"file '{x[0]}'\n" for x in fs))
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","concat","-safe","0","-i","l.txt","-i","mix.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-t",str(D),"-movflags","+faststart","film.mp4"],check=True); print("film",D)
