"""The small moving-drawing film (owner, 30 Dec: 'subah acchi si chhoti si video').  python mini.py OUT ; clips in clips_hd, voice lines from ../../seg.json"""
import json,os,subprocess,sys,numpy as np
from PIL import Image,ImageDraw,ImageFont
SR=48000; J={str(x[0]):x for x in json.load(open("../../seg.json"))}; have=lambda k:os.path.exists(f"clips_hd/{k}.mp4")
full=all(have(k) for k in ("k6","k7","k8","k9"))
# (voice line, pause after, [(clip, start, seconds or 0 = until the line ends)])
if full: PLAN=[("5",.4,[("dm2",0,3.2),("k9",0,0)]),("24",.45,[("k8",0,2.5),("k1",0,3.5),("k2",.2,0)]),("24+1",.5,[("k3",.1,3.6),("k4",.4,0)]),("24+2",.6,[("k5",0,0)]),("24+3",.9,[("k6",0,2.9),("k7",1.5,0)])]
else: PLAN=[("24",.45,[("k1",0,3.5),("k2",0,0)]),("24+1",.5,[("k3",.1,3.6),("k4",.4,0)]),("24+2",.9,[("k5",0,0)])]
LIM=dict(k6=2.75,k8=2.15,k9=2.95,k1=3.5,k4=3.0,k5=3.45,dm2=2.6)      # after this second something is wrong in the clip
A={};t=.35;SH=[];V=[]
for k,p,sh in PLAN:
    _,w,a,b,txt,_s=J[k]; A[k]=t; V.append((t,"../../"+w,a,b)); end=t+(b-a)+p; q=t-(.35 if not SH else 0); 
    for c,s,d in sh:
        d=d or end-q; SH.append((q,c,s,d)); q+=d
    t=end
D=t; print("length",round(D,2),"shots",[(round(q,1),c,round(d,2)) for q,c,s,d in SH])
FPS=48; tmp=[]      # the clips keep their own 16 drawings a second: in-between frames smear quick hands
for i,(q,c,s,d) in enumerate(SH):
    n=round((q+d)*FPS)-round(q*FPS); L=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f"clips_hd/{c[:3].rstrip(chr(122))}.mp4"])); L=min(L,LIM.get(c,9)); sp=max(1.0,d/(L-s-.05)); o=f"s{i}.mp4"; tmp.append(o)
    if sp>1.3: print("SLOW",c,round(sp,2))
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(s),"-i",f"clips_hd/{c[:3].rstrip(chr(122))}.mp4","-vf",f"setpts={sp:.4f}*PTS,fps={FPS},scale=1920:1108:flags=lanczos,crop=1920:1080,"+("crop=1130:636:480:380,scale=1920:1080:flags=lanczos,unsharp=5:5:.5," if c.endswith("z") else "")+f"tpad=stop_mode=clone:stop_duration=1","-frames:v",str(n),"-an","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
open("l.txt","w").write("".join(f"file {x}\n" for x in tmp))
# words on the picture: only what has to stay
F="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"; ft=ImageFont.truetype(F,78,layout_engine=ImageFont.Layout.RAQM)
CAP=([(A["5"]+.1,A["5"]+2.4,"20,000 रुपये")] if "5" in A else [])+[(A["24"]+(2.4 if full else .2),A["24"]+(5.4 if full else 3.0),"राजकोट, 1980 का दशक")]
fl="[0:v]null[b0]"; inp=[]
for i,(a,b,x) in enumerate(CAP):
    im=Image.new("RGBA",(1920,1080)); g=ImageDraw.Draw(im); w=g.textlength(x,font=ft); g.text(((1920-w)/2,900),x,font=ft,fill=(255,244,214,255),stroke_width=7,stroke_fill=(40,24,12,255)); im.save(f"cap{i}.png"); inp+=["-loop","1","-t",f"{D:.2f}","-i",f"cap{i}.png"]
    fl+=f";[{i+1}:v]format=rgba,fade=in:st={a}:d=0.25:alpha=1,fade=out:st={b-.25}:d=0.25:alpha=1[c{i}];[b{i}][c{i}]overlay=enable='between(t,{a},{b})'[b{i+1}]"
# sound
X=np.zeros(int((D+1)*SR),np.float32)
def rd(f,ss=0,d=None,af=None): return np.frombuffer(subprocess.check_output(["ffmpeg","-v","error"]+(["-stream_loop","-1"] if d else [])+["-ss",str(ss),"-i",f]+(["-t",str(d)] if d else [])+(["-af",af] if af else [])+["-ac","1","-ar",str(SR),"-f","f32le","-"]),np.float32).copy()
def add(x,t,g=1):
    i=int(max(0,t)*SR); m=min(len(x),len(X)-i); X[i:i+m]+=x[:m]*g
voice=np.zeros_like(X)
for t0,w,a,b in V:
    x=rd(w)[int((a-.03)*SR):int((b+.08)*SR)]; k=int(.02*SR); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); x*=.1/(np.sqrt(np.mean(x**2))+1e-6); i=int(t0*SR); voice[i:i+len(x)]+=x
def snd(n,t0,d,g,at=0,low=0,fade=.3):
    x=rd(f"../../snd/{n}.mp3",at,d,f"lowpass=f={low}" if low else None); x=np.clip(x/(np.sqrt(np.mean(x**2))+1e-6)*.05,-.4,.4); k=min(int(fade*SR),len(x)//2); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); add(x,t0,g)
AMB={"dm2z":[("wind-0",.35)],"dm2":[("wind-0",.35)],"k9":[("wind-0",.3),("steps-0",.45)],"k8":[("crowdhall-0",.5),("chips-0",.35)],"k1":[("bicycle-0",.7),("bazaar-0",.28)],"k2":[("steps-0",.55),("bazaar-0",.22)],"k3":[("bazaar-0",.25),("chips-1",.6)],"dm1":[("bazaar-0",.3)],"k4":[("wind-0",.4)],"k5":[("crickets-0",.4)],"k6":[("frying-0",.7),("fire-0",.45)],"k7":[("bazaar-0",.25),("chips-0",.3)]}
for q,c,s,d in SH:
    for n,g in AMB[c]: snd(n,q-.1,d+.2,g,low=5000 if n.startswith("bazaar") else 0,fade=.15)
def tone(f,d,dec,h=(1,.4,.15),a=.005):
    t=np.arange(int(d*SR))/SR; return sum(g*np.sin(2*np.pi*f*(i+1)*t) for i,g in enumerate(h)).astype(np.float32)*np.exp(-dec*t)*np.minimum(1,t/a)*np.minimum(1,(d-t)/.05)
SAD=[(73.4,146.8,174.6,220),(58.3,116.5,146.8,174.6),(65.4,130.8,155.6,196),(55,110,138.6,164.8)]; HOPE=[(65.4,130.8,164.8,196),(87.3,130.8,174.6,220),(73.4,146.8,174.6,220),(98,146.8,196,246.9)]
turn=A.get("24+3",D+9)-.3; t=0;k=0
while t<D-.4:
    c=(HOPE if t>=turn or t<A["24+1"]-.3 and t>A["24"]-.3 else SAD)[k%4]
    for f in c[1:]: add(tone(f,4.2,.35,(1,.3,.1),a=1.0),t,.011)
    add(tone(c[0],4,.7,(1,.5,.2),a=.05),t,.02)
    for j,m in enumerate((0,2,1,2,0,1)):
        if t+j*.7<D-1: add(tone(c[1:][m]*2,1.6,3,(1,.4,.15)),t+j*.7,.014)
    t+=4.2;k+=1
if full: [add(tone(f,2.6,1.4,(1,.4,.15),a=.01),A["24+3"]+3.1+i*.14,.022) for i,f in enumerate((261.6,329.6,392,523.2))]
env=np.sqrt(np.convolve(voice**2,np.ones(4800)/4800,"same")); duck=1-.45*np.clip(env/.05,0,1); M=voice+X*duck; e=int(.5*SR); n=int(D*SR); M=M[:n]; M[-e:]*=np.linspace(1,0,e)
np.clip(M/max(1,np.abs(M).max()/.95),-1,1).astype(np.float32).tofile("m.f32"); subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(SR),"-ac","1","-i","m.f32","-af","loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000","m.wav"],check=True)
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-i","l.txt",*inp,"-i","m.wav","-filter_complex",fl,"-map",f"[b{len(CAP)}]","-map",f"{len(CAP)+1}:a","-t",f"{D:.3f}","-c:v","libx264","-crf","19","-preset","medium","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",sys.argv[1]],check=True); print("built",sys.argv[1])
