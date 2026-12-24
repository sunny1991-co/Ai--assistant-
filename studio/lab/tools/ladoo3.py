"""ladoo.py OUT : the laddoo Short. Shots p/ladoo-N.jpg, or clips/N.mp4 when there is real motion."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed
TAKE,OUT=sys.argv[1:3]; SR=48000; W,H=1080,1920; FPS=30
# only the mother speaks (the owner refused every child voice); little Hanuman answers without words: B = his answer in a bubble
# shot: (picture, zoom, x focus, length); voice piece: (start and end in the take, time in the film)
SH=[(1,(1.0,1.14),.5,2.6),(2,(1.05,1.2),.5,1.9),(3,(1.0,1.12),.42,3.1),(4,(1.02,1.14),.5,2.0),(5,(1.0,1.22),.5,4.4),(6,(1.0,1.12),.42,5.1),(7,(1.0,1.12),.5,5.0),(8,(1.0,1.14),.5,6.3)]
L=[(0,0,p,z,x,0) for p,z,x,_ in SH]; T=[0]
for s in SH: T.append(round((T[-1]+s[3])*FPS)/FPS)
D=T[-1]; n=int(D*SR); print("seconds",round(D,2),[round(q,2) for q in T])
VO=[(0,2.45,T[0]+.05),(3.12,6.2,T[2]+.05),(6.8,11.2,T[4]+.0),(11.85,15.9,T[5]+.85),(16.4,19.75,T[6]+1.5),(20.85,24.3,T[7]+.1)]
CAPS=[(0,0,"अरे! मेरे सारे लड्डू"),(0,1.94,"*कहाँ गए?"),(1,3.12,"अच्छा... तो ये मुँह पर"),(1,5.46,"*क्या लगा है?"),(2,6.8,"*हवा ले गई?"),(2,8.35,"और ये लड्डू जंगल की"),(2,10.68,"*तरफ़ कैसे गए?"),(3,11.85,"ओह... तूने सब"),(3,13.96,"अपने भूखे दोस्तों को"),(3,15.22,"*खिला दिए!"),(4,16.4,"और ये आख़िरी वाला"),(4,18.6,"*मेरे लिए?"),(5,20.85,"मेरे लाल! तू तो सबका"),(5,23.0,"*पेट भरने वाला निकला!")]
BUB=[("मैंने? ना-ना!",T[1]+.1,T[2]),("वो... हवा ले गई!",T[3]+.1,T[4]),("ये आपके लिए, माँ",T[6]+.1,T[6]+1.45)]
subprocess.run(["ffmpeg","-v","error","-y","-i",TAKE,"-af",f"aresample={SR},highpass=f=80","-ac","1","take.wav"],check=True); x,_=sf.read("take.wav"); X=x/(np.sqrt(np.mean(x[np.abs(x)>.02]**2))+1e-9)*.13
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM); GOLD,WHITE=(255,222,60,255),(255,255,255,255); blank=lambda:Image.new("RGBA",(W,H),(0,0,0,0))
def text(im,t,y,size,fill):
    d=ImageDraw.Draw(im); f=font(size)
    while d.textlength(t,font=f)>900: size-=4; f=font(size)
    x=510-d.textlength(t,font=f)/2; sh=blank(); ImageDraw.Draw(sh).text((x,y+8),t,font=f,fill=(0,0,0,230),stroke_width=16,stroke_fill=(0,0,0,230)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); ImageDraw.Draw(im).text((x,y),t,font=f,fill=fill,stroke_width=8,stroke_fill=(40,12,10,255))
layers=[]
for k,(i,a,c) in enumerate(CAPS):
    a0,b0,at=VO[i]; e=CAPS[k+1][1] if k+1<len(CAPS) and CAPS[k+1][0]==i else b0+.1; im=blank(); g=c[0]=="*"; text(im,c.lstrip("*"),1370,112 if g else 100,GOLD if g else WHITE); im.save(f"c{k}.png"); layers.append((f"c{k}.png",at+a-a0,at+e-a0))
def bubble(im,t,y=1330):
    f=font(92); d=ImageDraw.Draw(im); w=d.textlength(t,font=f); sh=blank(); ImageDraw.Draw(sh).rounded_rectangle((510-w/2-48,y+10,510+w/2+48,y+178),84,fill=(0,0,0,150)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); d=ImageDraw.Draw(im)
    d.polygon([(470,y+12),(550,y+12),(520,y-52)],fill=(255,250,235,255)); d.rounded_rectangle((510-w/2-48,y,510+w/2+48,y+168),84,fill=(255,250,235,255),outline=(255,150,40,255),width=6); d.text((510-w/2,y+16),t,font=f,fill=(120,40,10,255))
for k,(c,a,b) in enumerate(BUB): im=blank(); bubble(im,c); im.save(f"b{k}.png"); layers.append((f"b{k}.png",a,b))
im=blank(); text(im,"लड्डू चोर कौन?",190,120,GOLD); im.save("hook.png"); layers.append(("hook.png",0,T[2]))
im=blank(); text(im,"जो बाँटकर खाए,",1230,100,WHITE); text(im,"वही बजरंगबली को भाए!",1370,104,GOLD); text(im,"कमेंट में: जय श्री राम",1530,74,WHITE); im.save("end.png"); layers.append(("end.png",T[7]+3.75,D))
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
add(hit(),0,.8); add(sfx.bell(2,f=900),.02,.2)
add(boing(),T[1]+.1,.55); [add(pluck(f),T[1]+.5+k*.16,.45) for k,f in enumerate((587,494,587,494))]      # he shakes his head
add(sfx.wind(2.2),T[3]-.1,.6); [add(pluck(f),T[3]+.15+k*.13,.4) for k,f in enumerate((440,523,659))]     # he points at the window
[add(pluck(f),T[4]+.1+k*.28,.3) for k,f in enumerate((392,440,494,523,587))]; add(sfx.shimmer(3),T[5],.45); add(sfx.bell(4,f=780),T[6]+.1,.3); [add(pluck(f,.6),T[6]+.2+k*.2,.35) for k,f in enumerate((523,659,784))]
add(sfx.shimmer(3),T[7],.35); add(hit(1.6),T[7]+3.7,.9); add(sfx.bell(5,f=460),T[7]+3.7,.45)
for t in T[1:8]: add(sfx.puff(.4),t-.14,.13)
music_bed.make_upbeat("bed.wav",D+.5,seed=21); b,r=sf.read("bed.wav"); b=b if b.ndim>1 else np.stack([b,b],1); x=np.arange(n)/SR*r
bed=np.stack([np.interp(x,np.arange(len(b)),b[:,c]) for c in (0,1)],1); bed/=np.abs(bed).max(); bed*=np.interp(np.arange(n)/SR,[0,.3,D-1,D],[.6,1,1,0])[:,None]

for a,b,at in VO:
    y=X[int(a*SR):int(b*SR)].copy(); q=int(.015*SR); y[:q]*=np.linspace(0,1,q); y[-q:]*=np.linspace(1,0,q); j=int(at*SR); vo[j:j+len(y)]+=y[:n-j]
sm=np.convolve(np.abs(vo),np.ones(9600)/9600,"same"); duck=1-.55*np.clip(sm/.05,0,1); m=np.tanh((vo[:,None]*1.25+(fx*.5+bed*.24)*duck[:,None])*1.1); sf.write("mix.wav",m/np.abs(m).max()*.9,SR)
inp=[];g=""
for i in range(8): inp+=["-i",f"s{i}.mp4"]; g+=f"[{i}:v]fps=30,settb=1/30,setsar=1[v{i}];"
g+="".join(f"[v{i}]" for i in range(8))+"concat=n=8:v=1:a=0[z0];"
for k,(p,a,b) in enumerate(layers): inp+=["-i",p]; g+=f"[z{k}][{8+k}:v]overlay=enable='between(t,{a-.006:.3f},{b-.007:.3f})'[z{k+1}];"
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-i","mix.wav","-filter_complex",g+f"[z{len(layers)}]format=yuv420p[o];[{8+len(layers)}:a]loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.78:level=false,aresample=48000[s]","-map","[o]","-map","[s]","-t",str(D),"-c:v","libx264","-crf","19","-preset","fast","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
