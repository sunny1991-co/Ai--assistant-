"""mk.py SPEC OUT : a Short from real footage. SPEC is a python file giving V (voice wavs), CAP (caption pieces per line, * = gold), SHOTS (line, piece, clip, clip start, crop 0-1, zoom), PAD, CARDS(fn), SFX(fn)."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed
SR=48000; LEAD=.06; GAP=.06; spec={}; exec(open(sys.argv[1]).read(),spec); V,CAP,SHOTS,PAD=(spec[k] for k in ("V","CAP","SHOTS","PAD")); OUT=sys.argv[2]; W=spec.get("WORK","w"); os.makedirs(W,exist_ok=True)
voice=[]
for i,f in enumerate(V):
    t=f"{W}/t{i}.wav"; subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-af",f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,rubberband=tempo={spec.get('TEMPO',1.0)},aresample={SR},highpass=f=80","-ac","1",t],check=True)
    x,_=sf.read(t); voice.append(x/(np.sqrt(np.mean(x[np.abs(x)>.02]**2))+1e-9)*.13)
DUR=[round((LEAD+len(v)/SR+GAP+PAD.get(i,0))*30)/30 for i,v in enumerate(voice)]; T=[0]
for d in DUR: T.append(T[-1]+d)
D=T[-1]; n=int(D*SR)
def parts(i):
    v=np.abs(voice[i]); w=int(.02*SR); e=np.convolve(v,np.ones(w)/w,"same")[::w]; act=np.cumsum(e>.012); tot=act[-1]; say=spec["SAY"][i] if "SAY" in spec else CAP[i]
    L=np.cumsum([len(x) for x in say])/sum(len(x) for x in say); cut=[0]
    for f in L[:-1]:
        k=int(np.searchsorted(act,f*tot)); a,b=max(0,k-16),min(len(e),k+16); k=a+int(np.argmin(np.convolve(e,np.ones(4)/4,"same")[a:b])); cut.append(max(cut[-1]+.25,k*w/SR))
    c=spec.get("CUT",{}).get(i,cut)+[len(voice[i])/SR+GAP]; return [(T[i]+LEAD+a,T[i]+LEAD+b) for a,b in zip(c,c[1:])]
P=[parts(i) for i in range(len(V))]; at=lambda l,k: T[l] if k==0 else round(P[l][k][0]*30)/30
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM); GOLD,WHITE=(255,222,60,255),(255,255,255,255)
blank=lambda:Image.new("RGBA",(1080,1920),(0,0,0,0))
def text(im,t,y,size,fill,stroke=9,cx=500,maxw=880):
    d=ImageDraw.Draw(im); f=font(size)
    while d.textlength(t,font=f)>maxw: size-=4; f=font(size)
    x=cx-d.textlength(t,font=f)/2; sh=blank(); ImageDraw.Draw(sh).text((x,y+8),t,font=f,fill=(0,0,0,230),stroke_width=16,stroke_fill=(0,0,0,230)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); ImageDraw.Draw(im).text((x,y),t,font=f,fill=fill,stroke_width=stroke,stroke_fill=(12,12,22,255))
layers=[]
for i,ps in enumerate(CAP):
    for k,c in enumerate(ps):
        if not c: continue
        g=c.startswith("*"); im=blank(); text(im,c.lstrip("*"),spec.get("CAPY",1230),128 if g else 112,GOLD if g else WHITE); im.save(f"{W}/c{i}{k}.png"); layers.append((f"{W}/c{i}{k}.png",*P[i][k]))
ctx=dict(T=T,P=P,D=D,at=at,blank=blank,text=text,font=font,layers=layers,W=W,GOLD=GOLD,WHITE=WHITE,Image=Image,ImageDraw=ImageDraw,ImageFilter=ImageFilter,np=np,sfx=sfx,SR=SR)
if "CARDS" in spec: spec["CARDS"](ctx)
ST=[at(l,k)+o for l,k,o in ((*s[:2],s[6] if len(s)>6 else 0) for s in SHOTS)]+[D]; N=len(SHOTS); print("seconds",round(D,2),"shots",[round(b-a,2) for a,b in zip(ST,ST[1:])]); print([[round(a-T[i],2) for a,b in p] for i,p in enumerate(P)])
def shot(i):
    _,_,clip,ss,cx,z=SHOTS[i][:6]; d=ST[i+1]-ST[i]; fr=max(1,round(ST[i+1]*30)-round(ST[i]*30))
    zz=f"scale=-2:'max(1920,ceil(1080*ih/iw/2)*2)',scale='max(1080,iw)':-2,crop=1080:1920:(iw-1080)*{cx}:(ih-1920)/2,setsar=1,scale=2160:3840,zoompan=z='1+{z}*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30"
    subprocess.run(["ffmpeg","-v","error","-y","-stream_loop","-1","-ss",str(ss),"-i",clip,"-vf","fps=30,"+zz+",eq=saturation=1.12:contrast=1.05,format=yuv420p","-frames:v",str(fr),"-an","-c:v","libx264","-crf","17","-preset","veryfast",f"{W}/s{i}.mp4"],check=True)
if "keep" not in sys.argv:
    with ThreadPoolExecutor(3) as p: list(p.map(shot,range(N)))
fx=np.zeros((n,2)); vo=np.zeros(n)
def add(x,t,g):
    i=int(max(0,t)*SR); x=np.stack([x,x],1) if x.ndim==1 else x; x=x[:max(0,n-i)]; fx[i:i+len(x)]+=x*g
def hit(s=1.2): x=np.arange(int(s*SR))/SR; return np.sin(2*np.pi*np.cumsum(50*(1+2.4*np.exp(-x*28)))/SR)*np.exp(-x*5)
def tick(): x=np.arange(int(.09*SR))/SR; return np.sin(2*np.pi*1900*x)*np.exp(-x*70)
def ding(): x=np.arange(int(1.4*SR))/SR; return (np.sin(2*np.pi*1318*x)+.6*np.sin(2*np.pi*1976*x))*np.exp(-x*4)*.5
for t in ST[1:N]: add(sfx.puff(.4),t-.14,.13)
spec["SFX"](dict(ctx,add=add,hit=hit,tick=tick,ding=ding))
music_bed.make_upbeat(f"{W}/bed.wav",D+.5,seed=spec.get("SEED",5)); b,r=sf.read(f"{W}/bed.wav"); b=b if b.ndim>1 else np.stack([b,b],1); x=np.arange(n)/SR*r
bed=np.stack([np.interp(x,np.arange(len(b)),b[:,c]) for c in (0,1)],1); bed/=np.abs(bed).max(); bed*=np.interp(np.arange(n)/SR,[0,.4,D-.5,D],[.7,1,1,.3])[:,None]
for i,v in enumerate(voice): j=int((T[i]+LEAD)*SR); vo[j:j+len(v)]+=v[:n-j]
sm=np.convolve(np.abs(vo),np.ones(9600)/9600,"same"); duck=1-.55*np.clip(sm/.05,0,1)
m=vo[:,None]*1.25+(fx*.5+bed*.17)*duck[:,None]; m=np.tanh(m*1.1); sf.write(f"{W}/mix.wav",m/np.abs(m).max()*.9,SR)
inp=[];g=""
for i in range(N): inp+=["-i",f"{W}/s{i}.mp4"]; g+=f"[{i}:v]fps=30,settb=1/30,setsar=1[v{i}];"
g+="".join(f"[v{i}]" for i in range(N))+f"concat=n={N}:v=1:a=0[z0];"
for k,(p,a,b) in enumerate(layers): inp+=["-i",p]; g+=f"[z{k}][{N+k}:v]overlay=enable='between(t,{a-.006:.3f},{b-.007:.3f})'[z{k+1}];"
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-i",f"{W}/mix.wav","-filter_complex",g+f"[z{len(layers)}]format=yuv420p[o];[{N+len(layers)}:a]loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.78:level=false,aresample=48000[s]","-map","[o]","-map","[s]","-t",str(D),"-c:v","libx264","-crf","19","-preset","fast","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
