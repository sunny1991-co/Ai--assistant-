"""Short out of the gold film (plan of 29 Dec: 2-3 Shorts out of each film): the van stands still, the end stays open.  python sona_1991_short.py LONG.mp4 OUTDIR"""
import json,re,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
SRC,O=sys.argv[1],Path(sys.argv[2]); O.mkdir(exist_ok=True)
FT=next(p for p in subprocess.run(["fc-list",":lang=hi","file","style"],capture_output=True,text=True).stdout.splitlines() if "Bold" in p and "Serif" not in p and "ondensed" not in p).split(":")[0]; F=lambda s:ImageFont.truetype(FT,s,layout_engine=ImageFont.Layout.RAQM)
PARTS=[(0,14.6),(44.63,53.43),(84.53,110.5)]; END=2.6                      # seconds of the film
CUT=[(0,.5),(.733,.5),(3.667,.5),(4.933,.55),(7.067,.62),(10.3,.5),(13.067,.5),(44.63,.72),(48.033,.5),(50.933,.5),(84.53,.3),(87.233,.5),(89.533,.5),(91.867,.5),(95.3,.25),(96.8,.6),(100.767,.5),(104.567,.42),(107.3,.6),(108.5,.4)]
seg=json.load(open("/home/user/Ai--assistant-/studio/lab/films/sona_1991_seg.json")); t=0; WORDS=[]
for x in seg:
    t+=x[3]; d=x[2]-x[1]; ch=[c.strip() for c in re.split(r"(?<=[।?…])\s*|\.\.\.\s*|,\s",x[-1]) if c.strip()]; n=sum(map(len,ch)); a=t
    for c in ch: b=a+d*len(c)/n; WORDS.append((a,b,c.strip("। "))); a=b
    t+=d
BAKED=[(.6,5.0),(7.0,10.4),(91.2,95.4),(51.0,53.5)]                                    # writing that is already in the film
def text(name,lines,y,size,col,box=None):
    im=Image.new("RGBA",(1080,1920)); d=ImageDraw.Draw(im); f=F(size)
    for i,l in enumerate(lines):
        w=d.textlength(l,font=f); yy=y+i*int(size*1.42)
        if box: d.rounded_rectangle(((1080-w)/2-26,yy-8,(1080+w)/2+26,yy+size*1.36),18,fill=box)
        d.text((540,yy),l,font=f,fill=col[i%len(col)],anchor="ma",stroke_width=0 if box else 7,stroke_fill="black")
    im.save(O/name)
def wrap(s,size,W=960):
    d=ImageDraw.Draw(Image.new("RGB",(9,9))); L=[""]
    for w in s.split():
        if d.textlength((L[-1]+" "+w).strip(),font=F(size))>W: L.append("")
        L[-1]=(L[-1]+" "+w).strip()
    return L
V=[];off={};T=0
for a,b in PARTS:
    off[a]=T-a; T+=b-a
    for i,(s,cx) in enumerate(CUT):
        if a-.01<=s<b: V.append((s,min([c for c,_ in CUT if c>s]+[b,b] if s<108 else [b]) if s<108 else b,cx))
V=[(s,min(e,next(b for a,b in PARTS if a-.01<=s<b)),cx) for s,e,cx in V]+[(110.5,110.5+END,.62)]
V[0]=(7.4,8.133,.62)       # first picture: the gold
i=next(i for i,v in enumerate(V) if v[0]==10.3); V[i:i+1]=[(104.75,106.05,.42),(11.6,13.067,.5)]          # nobody looks into the camera (owner, 29 Dec)
i=next(i for i,v in enumerate(V) if v[0]==50.933); V[i:i+1]=[(8.2,9.167,.62),(51.9,53.43,.5)]          # the gold itself, then the door without his glance
i=next(i for i,v in enumerate(V) if v[0]==100.767); V[i]=(100.767,104.567,.17,1.75,.95)                     # only his hand on the crate
H=1500; w=int(1080*1080/H)//2*2; fc=[]; y0=250
def cut(j):                                      # every shot by itself, one filter for all of them took too much memory
    i,(s,e,cx,*zz)=j; z,cy=zz or (1,.5); cw,chh=int(w/z)//2*2,int(1080/z)//2*2; subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",f"{s:.3f}","-t",f"{e-s:.3f}","-i",SRC,"-an","-vf",f"crop={cw}:{chh}:{max(0,min(1920-cw,int(cx*1920-cw/2)))}:{int((1080-chh)*cy)},scale=1080:{H}:flags=lanczos,unsharp=5:5:.5,fps=30,pad=1080:1920:0:{y0}:color=0x0b0d12","-threads","2","-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p",str(O/f"v{i}.mp4")],check=True)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as x: list(x.map(cut,enumerate(V)))
(O/"l.txt").write_text("".join(f"file 'v{i}.mp4'\n" for i in range(len(V))))
A=[(a,b) for a,b in PARTS]+[(195.4,195.4+END)]
for i,(a,b) in enumerate(A): fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,afade=t=out:st={b-a-.2:.2f}:d=0.2[a{i}]")
fc.append("".join(f"[a{i}]" for i in range(len(A)))+f"concat=n={len(A)}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
text("title.png",["1991: देश का सोना","बीच सड़क पर क्यों रुका?"],36,72,["#ffd23c","white"]); C=[("title.png",0,T+END)]; k=0
for a,b,c in WORDS:
    for p,q in PARTS:
        if p<=a+.05<q and not any(x<=(a+b)/2<=y for x,y in BAKED):
            text(f"c{k}.png",wrap(c,66),1180 if len(wrap(c,66))<2 else 1100,66,["white"]); C.append((f"c{k}.png",a+off[p],min(b,q)+off[p])); k+=1
text("end.png",["फिर क्या हुआ?","पूरी कहानी इसी चैनल पर"],1060,70,["#111"],"#ffd23c"); C.append(("end.png",T,T+END))
import os                                        # the writing as one picture sequence: one name for each moment
N=round((T+END)*30); (O/"q").mkdir(exist_ok=True); done={}; lines=[]
for n in range(N):
    on=tuple(f for f,a,b in C if a<=n/30<b)
    if on not in done:
        im=Image.new("RGBA",(1080,1920))
        for f in on: im.alpha_composite(Image.open(O/f))
        done[on]=f"m{len(done)}.png"; im.save(O/done[on])
    if lines and lines[-1][0]==done[on]: lines[-1][1]+=1
    else: lines.append([done[on],1])
(O/"m.txt").write_text("".join(f"file '{f}'\nduration {n/30:.5f}\n" for f,n in lines)+f"file '{lines[-1][0]}'\n")
fc=[x.replace("[0:a]","[2:a]") for x in fc]+["[1:v]fps=30[m];[0:v][m]overlay=0:0:shortest=0[o]"]
subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","concat","-safe","0","-i",str(O/"l.txt"),"-f","concat","-safe","0","-i",str(O/"m.txt"),"-i",SRC,"-filter_complex",";".join(fc),"-map","[o]","-map","[a]","-t",f"{T+END:.2f}","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",str(O/"short.mp4")],check=True); print(round(T+END,1),"s",FT)
