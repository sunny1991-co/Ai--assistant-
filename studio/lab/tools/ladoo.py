"""ladoo.py OUT : the laddoo Short. Shots p/ladoo-N.jpg, or clips/N.mp4 when there is real motion."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed
OUT=sys.argv[1]; SR=48000; W,H=1080,1920; FPS=30
# line -> (voice, caption pieces, picture, zoom from-to, x focus, silence after)
L=[("l0-2",["अरे! मेरे सारे लड्डू","*कहाँ गए?"],1,(1.0,1.16),.5,.10),("l1-1",["*मैंने नहीं खाए, माँ!"],2,(1.04,1.18),.5,.45),("l2-2",["अच्छा? तो ये मुँह पर","*क्या लगा है?"],3,(1.0,1.12),.5,.15),
   ("l3-1",["वो... वो तो","*हवा उड़ाकर ले आई!"],4,(1.02,1.14),.5,.35),("l4-2",["पर ये लड्डू जंगल की","*तरफ़ कैसे गए?"],5,(1.0,1.25),.5,.25),("l5-2",["माँ, मेरे दोस्त भूखे थे","मैंने सारे लड्डू","*उन्हें खिला दिए"],6,(1.12,1.0),.5,.15),
   ("l6-2",["ये आख़िरी वाला...","*आपके लिए बचाया है, माँ!"],7,(1.0,1.12),.5,.30),("l7-1",["मेरे लाल! तू तो","*सबका पेट भरने वाला निकला!"],8,(1.0,1.10),.5,2.3)]
voice=[]
for i,(v,*_) in enumerate(L):
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"v/{v}.wav","-af",f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample={SR}","-ac","1",f"t{i}.wav"],check=True)
    x,_=sf.read(f"t{i}.wav"); voice.append(x/(np.sqrt(np.mean(x[np.abs(x)>.02]**2))+1e-9)*.13)
LEAD=.08; DUR=[round((LEAD+len(v)/SR+l[5])*FPS)/FPS for v,l in zip(voice,L)]; T=[0]
for d in DUR: T.append(T[-1]+d)
D=T[-1]; n=int(D*SR); print("seconds",round(D,2),[round(d,2) for d in DUR])
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM); GOLD,WHITE=(255,222,60,255),(255,255,255,255); blank=lambda:Image.new("RGBA",(W,H),(0,0,0,0))
def text(im,t,y,size,fill):
    d=ImageDraw.Draw(im); f=font(size)
    while d.textlength(t,font=f)>900: size-=4; f=font(size)
    x=510-d.textlength(t,font=f)/2; sh=blank(); ImageDraw.Draw(sh).text((x,y+8),t,font=f,fill=(0,0,0,230),stroke_width=16,stroke_fill=(0,0,0,230)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); ImageDraw.Draw(im).text((x,y),t,font=f,fill=fill,stroke_width=8,stroke_fill=(40,12,10,255))
layers=[]
for i,(v,cap,*_) in enumerate(L):
    e=len(voice[i])/SR; ls=np.cumsum([0]+[len(c) for c in cap])/sum(len(c) for c in cap); w=int(.02*SR); en=np.convolve(np.abs(voice[i]),np.ones(w)/w,"same")[::w]; act=np.cumsum(en>.012); cuts=[0]
    for f in ls[1:-1]: k=int(np.searchsorted(act,f*act[-1])); a,b=max(0,k-14),min(len(en),k+14); cuts.append((a+int(np.argmin(np.convolve(en,np.ones(3)/3,"same")[a:b])))*w/SR)
    cuts.append(e+.12)
    for k,c in enumerate(cap): im=blank(); g=c[0]=="*"; text(im,c.lstrip("*"),1370,112 if g else 100,GOLD if g else WHITE); im.save(f"c{i}{k}.png"); layers.append((f"c{i}{k}.png",T[i]+LEAD+cuts[k],T[i]+LEAD+cuts[k+1]))
im=blank(); text(im,"लड्डू चोर कौन?",190,120,GOLD); im.save("hook.png"); layers.append(("hook.png",0,T[2]))
im=blank(); text(im,"जो बाँटकर खाए,",1230,100,WHITE); text(im,"वही बजरंगबली को भाए!",1370,104,GOLD); text(im,"कमेंट में: जय श्री राम",1530,74,WHITE); im.save("end.png"); layers.append(("end.png",T[7]+LEAD+len(voice[7])/SR+.15,D))
def shot(i):
    _,_,p,(z0,z1),cx,_=L[i]; fr=round(T[i+1]*FPS)-round(T[i]*FPS); clip=f"clips/{p}.mp4"; z=f"{z0}+({z1}-{z0})*on/{fr}"
    if os.path.exists(clip): src=["-i",clip]; pre=f"setpts=PTS*{max(1,fr/FPS/float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',clip])))+.02},minterpolate=fps=30:mi_mode=blend,"; z=f"1+.03*on/{fr}"; d=1
    else: src=["-i",f"p/ladoo-{p}.jpg"]; pre=""; d=fr
    subprocess.run(["ffmpeg","-v","error","-y",*src,"-vf",pre+f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,zoompan=z='{z}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*.4':d={d}:s=1080x1920:fps=30,format=yuv420p","-frames:v",str(fr),"-an","-c:v","libx264","-crf","17","-preset","veryfast",f"s{i}.mp4"],check=True)
if "keep" not in sys.argv:
    with ThreadPoolExecutor(3) as p: list(p.map(shot,range(8)))
fx=np.zeros((n,2)); vo=np.zeros(n)
def add(x,t,g): i=int(max(0,t)*SR); x=np.stack([x,x],1) if x.ndim==1 else x; x=x[:max(0,n-i)]; fx[i:i+len(x)]+=x*g
def hit(s=1.): x=np.arange(int(s*SR))/SR; return np.sin(2*np.pi*np.cumsum(52*(1+2.4*np.exp(-x*28)))/SR)*np.exp(-x*5)
def pluck(f,s=.35): x=np.arange(int(s*SR))/SR; return (np.sin(2*np.pi*f*x)+.4*np.sin(4*np.pi*f*x))*np.exp(-x*11)
def boing(): x=np.arange(int(.5*SR))/SR; return np.sin(2*np.pi*np.cumsum(260+180*np.sin(2*np.pi*7*x)*np.exp(-x*3))/SR)*np.exp(-x*6)
e=lambda i:T[i]+LEAD+len(voice[i])/SR
add(hit(),0,.8); add(sfx.bell(2,f=900),.02,.2); add(boing(),e(1)+.05,.5); [add(pluck(f),e(2)-.05+k*.09,.35) for k,f in enumerate((520,440,370))]; add(sfx.wind(2.2),T[3],.5); add(boing(),e(3)+.05,.45)
[add(pluck(f),T[4]+.1+k*.28,.35) for k,f in enumerate((392,440,494,523,587))]; add(sfx.shimmer(3),T[5],.35); add(sfx.bell(4,f=780),T[6],.25); add(sfx.shimmer(3),T[7],.35); add(hit(1.6),e(7)+.15,.9); add(sfx.bell(5,f=460),e(7)+.15,.45)
for t in T[1:8]: add(sfx.puff(.4),t-.14,.13)
music_bed.make_upbeat("bed.wav",D+.5,seed=21); b,r=sf.read("bed.wav"); b=b if b.ndim>1 else np.stack([b,b],1); x=np.arange(n)/SR*r
bed=np.stack([np.interp(x,np.arange(len(b)),b[:,c]) for c in (0,1)],1); bed/=np.abs(bed).max(); bed*=np.interp(np.arange(n)/SR,[0,.3,D-1,D],[.6,1,1,0])[:,None]
for i,v in enumerate(voice): j=int((T[i]+LEAD)*SR); vo[j:j+len(v)]+=v[:n-j]
sm=np.convolve(np.abs(vo),np.ones(9600)/9600,"same"); duck=1-.55*np.clip(sm/.05,0,1); m=np.tanh((vo[:,None]*1.25+(fx*.5+bed*.17)*duck[:,None])*1.1); sf.write("mix.wav",m/np.abs(m).max()*.9,SR)
inp=[];g=""
for i in range(8): inp+=["-i",f"s{i}.mp4"]; g+=f"[{i}:v]fps=30,settb=1/30,setsar=1[v{i}];"
g+="".join(f"[v{i}]" for i in range(8))+"concat=n=8:v=1:a=0[z0];"
for k,(p,a,b) in enumerate(layers): inp+=["-i",p]; g+=f"[z{k}][{8+k}:v]overlay=enable='between(t,{a-.006:.3f},{b-.007:.3f})'[z{k+1}];"
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-i","mix.wav","-filter_complex",g+f"[z{len(layers)}]format=yuv420p[o];[{8+len(layers)}:a]loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.78:level=false,aresample=48000[s]","-map","[o]","-map","[s]","-t",str(D),"-c:v","libx264","-crf","19","-preset","fast","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
