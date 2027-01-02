"""filmw.py: film.py for wide films (1920x1080). FILM.py OUT: a story whose people speak for themselves. Real motion clips (clips/N.mp4) or stills (p/N.jpg), lips that follow the words, own music and sounds.
FILM.py gives: SEG=[(wav, from, to, silence before, who, words)], SHOTS=[(t,"act",clip,q0,speed,(z0,z1),(cx,cy),{who:face box})|(t,"pic",file,z0,z1,cx,cy)], CAP=[(a,b,text,yellow[,y,size])], MUSIC(add,tone,D), END. A[k], E(k) = start and end of line k."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,talk,lips,align
OUT=sys.argv[2]
if not os.path.basename(OUT).startswith("draft") and subprocess.run([sys.executable,"/home/user/Ai--assistant-/studio/lab/tools/scene_check.py",sys.argv[1]]).returncode: sys.exit("continuity faults: only a draft*.mp4 may be built")
SR=48000; FPS=30; day={"os":os,"np":np,"sfx":sfx}; src=open(sys.argv[1]).read(); exec(src.split("#==")[0],day)
def wav(f):
    subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-af",f"aresample={SR},highpass=f=65","-ac","1","tmp.wav"],check=True); return sf.read("tmp.wav")[0]
W_={f:wav(f) for f in {x[0] for x in day["SEG"]}}; A=[]; t=0
for f,a,b,gap,*_ in day["SEG"]: t+=gap; A.append(t); t+=b-a
day.update(A=A,E=lambda k:A[k]+day["SEG"][k][2]-day["SEG"][k][1],TEND=t); exec(src.split("#==")[1],day); g=day.get
D=round(g("D")*30)/30; n=int(D*SR); SH=g("SHOTS"); CAP=g("CAP"); v=np.zeros(n+SR); WHO={}; nf=round(D*FPS)+2; kk=int(.008*SR); parts={}
for (f,a,b,_,who,txt),t in zip(day["SEG"],A):
    x=W_[f][int(a*SR):int(b*SR)].copy(); x[:kk]*=np.linspace(0,1,kk); x[-kk:]*=np.linspace(1,0,kk); r=np.sqrt(np.mean(x[np.abs(x)>.02]**2)); x*=g("LEVEL",{}).get(who,1.)*.14/r; i=int(t*SR); parts.setdefault(who,[np.zeros(n+SR),[]]); parts[who][0][i:i+len(x)]+=x; parts[who][1].append((t,t+b-a,txt)); v[i:i+len(x)]+=x
for w,(x,l) in parts.items(): WHO[w]=talk.visemes(x,SR,nf,align.words(x,SR,l))          # each word at its own moment, opening and width
v=v[:n]
T=[round(s[0]*FPS) for s in SH]+[round(D*FPS)]; assert all(b-a>=8 for a,b in zip(T,T[1:])),T
def zoom(src,z0,z1,fr,dst,d,cx=.5,cy=.42): cx,cy=(str(q).replace('FR',str(fr)) for q in (cx,cy)); subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-vf",f"scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160,zoompan=z='{z0}+({z1}-{z0})*on/{fr}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*{cy}':d={d}:s=1920x1080:fps=30,unsharp=5:5:.4,setsar=1"+g("LOOK",{}).get(dst,""),"-frames:v",str(fr),"-an","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",dst],check=True)
def shot(i):
    if os.environ.get("ONLY") and str(i) not in os.environ["ONLY"].replace(","," ").split(): return
    s=SH[i]; fr=T[i+1]-T[i]
    if s[1]=="pic": return zoom(s[2],s[3],s[4],fr,f"s{i}.mp4",fr,s[5],s[6])
    c,q0,sp,z,(cx,cy),who=s[2:]
    if not os.path.exists(f"clips/{c}.mp4"): return zoom(f"p/{c}.jpg",*z,fr,f"s{i}.mp4",fr,cx,cy)
    f=lips.frames(f"big_{c}.mp4"); L=len(f)-2; P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1920x1080","-r","30","-i","-","-an","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p",f"q{i}.mp4"],stdin=subprocess.PIPE)
    q=min(int(q0*30),L-2); sp=min(sp,(L-1-q)/max(1,fr-1))          # never past the end: the clip ran backwards there, water rose and fallen men stood up (owner, 27 Dec: "ulta pulta")
    for k in range(fr): P.stdin.write(f[min(L-1,int(k*sp+q))].tobytes())
    P.stdin.close(); P.wait(); cur=f"q{i}.mp4"
    for j,(w,b) in enumerate(who.items()): lips.say(cur,f"w{i}_{j}.mp4",b[:4],WHO[w][:,T[i]:T[i]+fr]*np.array([[b[4] if len(b)>4 else 1],[1]]),keep=b[5] if len(b)>5 else 0,clean=len(b)>6 and bool(b[6]),low=b[7] if len(b)>7 else 0); cur=f"w{i}_{j}.mp4"
    zoom(cur,*z,fr,f"s{i}.mp4",1,cx,cy)
def big(c):
    clip=f"clips/{c}.mp4"; o=f"big_{c}.mp4"; hd=f"clips_hd/{c}.mp4"; sharp=os.path.exists(hd) and os.path.getmtime(hd)>os.path.getmtime(clip)       # srx.py: enlarged by Real-ESRGAN, not softly
    if sharp:
        if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(hd): subprocess.run([sys.executable,"/home/user/Ai--assistant-/studio/lab/tools/between.py",hd,o,"1920","1080"],check=True,stdout=subprocess.DEVNULL)
        return
    if os.path.exists(clip) and (not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(clip)): subprocess.run(["ffmpeg","-v","error","-y","-i",clip,"-vf",("" if subprocess.check_output(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",clip],text=True).strip()=="30/1" else "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,")+"scale=1920:1108:flags=lanczos,crop=1920:1080"+("" if sharp else ",unsharp=5:5:.6")+",setsar=1","-an","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
with ThreadPoolExecutor(4) as p: list(p.map(big,sorted({s[2] for i,s in enumerate(SH) if s[1]=="act" and (not os.environ.get("ONLY") or str(i) in os.environ["ONLY"].replace(","," ").split())}))); list(p.map(shot,range(len(SH))))
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
ft=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM)
import re as _re
LF="/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"; lft=lambda s:ImageFont.truetype(LF,s)
def runs(t,size): return [(x,lft(size) if _re.match("[A-Za-z]",x) else ft(size)) for x in _re.findall("[A-Za-z]+|[^A-Za-z]+",t)]          # the Hindi font has no Latin letters
def text(im,t,y,size,fill,w=1700):
    d=ImageDraw.Draw(im); wide=lambda s:sum(d.textlength(x,font=f) for x,f in runs(t,s))
    while wide(size)>w: size-=3
    base=y+ft(size).getmetrics()[0]; b=Image.new("RGBA",im.size)
    for img,dy,col,sw,sc in ((b,6,(0,0,0,230),16,(0,0,0,230)),(im,0,fill,7,(20,10,5,255))):
        if img is im: im.alpha_composite(b.filter(ImageFilter.GaussianBlur(11)))
        X=960-wide(size)/2
        for x,f in runs(t,size): ImageDraw.Draw(img).text((X,base+dy),x,font=f,fill=col,stroke_width=sw,stroke_fill=sc,anchor="ls"); X+=d.textlength(x,font=f)
    return im
Y=(255,214,90,255); W=(255,255,255,255); layers=[]; new=lambda:Image.new("RGBA",(1920,1080))
for i,(a,b,t,y,*o) in enumerate(CAP): im=new(); text(im,t,o[0] if o else 930,o[1] if len(o)>1 else 72,Y if y else W); im.save(f"c{i}.png"); layers.append((f"c{i}.png",a,min(b,D)))
for f,a,b in g("LAYERS",lambda *a:[])(new,text,ImageDraw,ft,lft): layers.append((f,a,b))
fx=np.zeros((n,2))
def add(x,t,a): x=np.stack([x,x],1) if x.ndim==1 else x; i=int(max(0,t)*SR); x=x[:max(0,n-i)]; fx[i:i+len(x)]+=x*a
tone=lambda f,s,d,h=(1,.3,.1),a=.006:(lambda t:sum(q*np.sin(2*np.pi*f*(k+1)*t) for k,q in enumerate(h))*np.exp(-t*d)*np.minimum(1,t/a))(np.arange(int(s*SR))/SR)
g("MUSIC")(add,tone,D); sm=np.convolve(np.abs(v),np.ones(4800)/4800,"same"); m=fx*day.get("FXV",1)*(1-.5*np.clip(sm/.05,0,1))[:,None]+v[:,None]; m=np.tanh(m*1.4)/1.4; q=int(.6*SR); m[-q:]*=np.linspace(1,0,q)[:,None]; sf.write("mix.wav",m,SR)
def dress(i):                      # the words and icons of one shot, four shots at a time
    a,b=T[i]/FPS,T[i+1]/FPS; L=[(f,x,y) for f,x,y in layers if x<b-.001 and y>a+.001]; c=["ffmpeg","-v","error","-y","-i",f"s{i}.mp4"]; fc=[]; cur="0:v"
    for k,(f,x,y) in enumerate(L): c+=["-i",f]; fc.append(f"[{cur}][{k+1}:v]overlay=enable='between(t,{x-a:.3f},{y-a-.001:.3f})'[o{k}]"); cur=f"o{k}"
    subprocess.run(c+(["-filter_complex",";".join(fc),"-map",f"[{cur}]"] if L else [])+["-frames:v",str(T[i+1]-T[i]),"-r","30","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-video_track_timescale","15360",f"d{i}.mp4"],check=True)
with ThreadPoolExecutor(4) as p: list(p.map(dress,range(len(SH))))
open("l.txt","w").write("".join(f"file 'd{i}.mp4'\n" for i in range(len(SH)))); subprocess.run("ffmpeg -v error -y -f concat -safe 0 -i l.txt -c copy v.mp4",shell=True,check=True)
subprocess.run(["ffmpeg","-v","error","-y","-i","v.mp4","-i","mix.wav","-map","0:v","-map","1:a","-c:v","copy","-af","acompressor=threshold=0.35:ratio=6:attack=0.3:release=60,lowpass=f=13000,loudnorm=I=-15:TP=-2.5:LRA=11,aresample=192000,alimiter=limit=0.66:level=false:attack=1:release=40,aresample=48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",f"{D:.3f}",OUT],check=True); print("ok",OUT,D)
