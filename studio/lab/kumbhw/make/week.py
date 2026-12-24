"""week.py VOICE OUT : the weekly one-sign Short. Shots s<i>.mp4 are made from clips/k-<i>.mp4 (real motion) or the picture."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed,bal_hanuman as bh
V,OUT=sys.argv[1:3]; SR=48000; TEMPO=1.07; LEAD=.12; GAP=.10
PIC={2:"k-2-1.jpg"}
# caption pieces (what is spoken, in order), * = gold
CAP=[["*कुंभ राशि वालों!","सच बताइए","सबकी मदद आप करते हैं","पर जब आपको","ज़रूरत पड़ती है","*फ़ोन कोई नहीं उठाता?"],["और जब दिल दुखता है","तो आप लड़ते नहीं","*बस, चुप हो जाते हैं","है ना?"],
     ["तो ध्यान से सुनिए!","कल से शुरू हो रहे","सप्ताह में, एक दिन","*इसी चुप्पी को तोड़ने का","*कौन सा दिन?"],["*सोमवार!","चंद्रमा और गुरु एक साथ","आपके रिश्तों के घर में!","जिससे बात बंद है","*पहला फ़ोन आप कीजिए!"],
     ["पर बुधवार और गुरुवार","क्रोध में","*कोई जवाब मत दीजिएगा!"],["और शनिवार की शाम","मन की शांति के लिए","पीपल के नीचे","*एक दीपक जलाइए"],["ये बात आपके साथ भी हुई है?","*कमेंट में अपना नाम लिखिए","*हर हर महादेव!"]]
SAY=[["कुंभ राशि वालों","सच बताइए","सबकी मदद आप करते हैं","पर जब आपको","ज़रूरत पड़ती है","तो फ़ोन कोई नहीं उठाता"],["और जब दिल दुखता है","तो आप लड़ते नहीं","बस चुप हो जाते हैं","है ना"],
     ["तो ध्यान से सुनिए","कल से शुरू हो रहे","सप्ताह में एक दिन","इसी चुप्पी को तोड़ने का है","कौन सा दिन"],["सोमवार","चंद्रमा और गुरु एक साथ","आपके रिश्तों के घर में","जिससे बात बंद है","उसे पहला फ़ोन आप कीजिए"],
     ["पर बुधवार और गुरुवार को","क्रोध में","कोई जवाब मत दीजिएगा"],["और शनिवार की शाम","मन की शांति के लिए","पीपल के नीचे","एक दीपक जलाइए"],["ये बात आपके साथ भी हुई है","तो कमेंट में अपना नाम लिखिए","हर हर महादेव"]]
# (line, first caption piece of the shot, picture, motion, zoom, caption height)
SHOTS=[(0,0,"n/a2.jpg",7,"1.14,1.0",1412),(0,2,"n/d.jpg",3,"1.0,1.06",1412),(0,3,"n/e1.jpg",8,"1.0,1.06",1412),(0,5,"n/e2.jpg",8,"1.0,1.05",1412),(1,0,"k-4-0.jpg",4,"1.0,1.12",1330),(1,2,"k-4-0.jpg",4,"1.45,1.60",1330),(2,0,"k-1-0.jpg",1,"1.10,1.03",1290),(2,3,"k-0-0.jpg",0,"1.04,1.16",1290),
       (3,0,"k-2-1.jpg",2,"1.0,1.10",1370),(3,3,"n/k-b.jpg",3,"1.04,1.16",1330),(4,0,"n/c.jpg",8,"1.30,1.44",1340),(5,0,"k-5-0.jpg",5,"1.02,1.10",960),(6,0,"k-6-0.jpg",6,"1.0,1.13",1412)]
voice=[]
for i in range(7):
    t=f"t{i}.wav"; subprocess.run(["ffmpeg","-v","error","-y","-i",f"n/v-{V}-{i}.wav","-af",f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,rubberband=tempo={1.0 if i in (0,5) else TEMPO},aresample={SR},highpass=f=80","-ac","1",t],check=True)
    x,_=sf.read(t); voice.append(x/(np.sqrt(np.mean(x[np.abs(x)>.02]**2))+1e-9)*.13)
DUR=[round((LEAD+len(v)/SR+GAP+{6:1.0,2:.6}.get(i,0))*25)/25 for i,v in enumerate(voice)]; T=[0]
for d in DUR: T.append(round(T[-1]+d,2))
D=T[-1]; n=int(D*SR); print("seconds",D,DUR)
# starts of the pieces, read from the pauses of this voice
CUT={0:[0,1.02,2.08,4.08,4.85,6.2],1:[0,1.4,2.65,4.5],2:[0,1.1,2.38,3.62,5.2],3:[0,.68,2.78,4.36,5.72],6:[0,1.82,3.64]}
def parts(i):
    if i in CUT: c=CUT[i]+[DUR[i]-LEAD]; return [(T[i]+LEAD+a,T[i]+LEAD+b) for a,b in zip(c,c[1:])]
    """Start and end of every caption piece: the pauses of the voice first, then the share of letters."""
    v=np.abs(voice[i]); w=int(.02*SR); e=np.convolve(v,np.ones(w)/w,"same")[::w]; loud=e>.012
    act=np.cumsum(loud); tot=act[-1]; L=np.cumsum([len(x) for x in SAY[i]])/sum(len(x) for x in SAY[i]); cut=[0]
    for f in L[:-1]:
        k=int(np.searchsorted(act,f*tot)); a,b=max(0,k-14),min(len(e),k+14); k=a+int(np.argmin(np.convolve(e,np.ones(3)/3,"same")[a:b])); cut.append(max(cut[-1]+.25,k*w/SR))
    cut.append(DUR[i]-LEAD-(0 if i<6 else 0)); return [(T[i]+LEAD+a,T[i]+LEAD+b) for a,b in zip(cut,cut[1:])]
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM)
GOLD,WHITE=(255,214,90,255),(255,255,255,255)
def text(im,t,y,size,fill,stroke=5):
    d=ImageDraw.Draw(im); f=font(size)
    while d.textlength(t,font=f)>930: size-=4; f=font(size)
    x=540-d.textlength(t,font=f)/2; sh=Image.new("RGBA",im.size,(0,0,0,0)); ImageDraw.Draw(sh).text((x,y+6),t,font=f,fill=(0,0,0,210),stroke_width=16,stroke_fill=(0,0,0,210))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); ImageDraw.Draw(im).text((x,y),t,font=f,fill=fill,stroke_width=stroke,stroke_fill=(20,10,40,255))
def blank(): return Image.new("RGBA",(1080,1920),(0,0,0,0))
def strip(im,y,mark):
    """The seven days; mark {date: colour}."""
    d=ImageDraw.Draw(im); w,g=116,14; x0=(1080-7*w-6*g)//2
    for k,(n_,v) in enumerate(zip(range(25,32),"शुक्र शनि रवि सोम मंगल बुध गुरु".split())):
        x=x0+k*(w+g); c=mark.get(n_); big=10 if c else 0
        if c:
            gl=blank(); ImageDraw.Draw(gl).rounded_rectangle((x-18,y-18,x+w+18,y+168),30,fill=c[:3]+(170,)); im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(20))); d=ImageDraw.Draw(im)
        d.rounded_rectangle((x-big//2,y-big,x+w+big//2,y+150+big),22,fill=c or (18,20,52,205),outline=(255,214,90,255 if c else 120),width=3)
        ink=(30,14,40,255) if c else (235,235,250,255)
        for t,yy,s in ((str(n_),y+8,62),(v,y+88,38)):
            f=font(s); d.text((x+w/2-d.textlength(t,font=f)/2,yy),t,font=f,fill=ink)
badge=blank(); d=ImageDraw.Draw(badge); f=font(46); t="कुंभ राशि  |  25 से 31 दिसंबर 2026"; w=d.textlength(t,font=f); d.rounded_rectangle((540-w/2-34,150,540+w/2+34,232),41,fill=(18,14,48,190),outline=(255,214,90,220),width=3); d.text((540-w/2,157),t,font=f,fill=GOLD); badge.save("badge.png")
layers=[]
grad=np.zeros((1920,1080,4),np.uint8); a=np.clip((np.arange(1920)-1000)/420,0,1)*np.clip((1920-np.arange(1920))/300+.55,0,1); grad[:,:,3]=(a*135)[:,None]; Image.fromarray(grad).save("grad.png")
PP=[parts(i) for i in range(7)]; print([[round(a-T[i],2) for a,b in p] for i,p in enumerate(PP)]); ST=[T[l] if k==0 else round(PP[l][k][0]*25)/25 for l,k,*_ in SHOTS]+[D]; N=len(SHOTS)
for i in range(7):
    for k,(c,(a,b)) in enumerate(zip(CAP[i],PP[i])):
        y=[s[5] for s in SHOTS if s[0]==i and s[1]<=k][-1]; g=c.startswith("*"); big=i==0 and k==0
        im=blank(); text(im,c.lstrip("*"),y-(15 if g else 0),150 if big else (108 if g else 94),GOLD if g or big else WHITE); im.save(f"c{i}{k}.png"); layers.append((f"c{i}{k}.png",a,b))
gold,amber=(255,206,70,255),(255,140,70,255)
def at(l,k): return ST[[(s[0],s[1]) for s in SHOTS].index((l,k))]
for a,b in ((0,at(0,3)),(T[1],at(1,2)),(T[2],T[4]),(T[5],D)): layers.append(("badge.png",a,b))
for k,(y,m,a,b) in enumerate([(1080,{x:(120,190,255,255) for x in range(25,32)},PP[2][1][0],PP[2][4][0]),(1160,{28:gold},PP[3][0][0]+.1,PP[3][3][0]),(1130,{28:gold},PP[3][3][0],T[4]),(1130,{30:amber,31:amber},T[4]+.1,T[5]),(400,{26:gold},T[5]+.1,T[6])]):
    im=blank(); strip(im,y,m); im.save(f"d{k}.png"); layers.append((f"d{k}.png",a,b))
LET="गू गे गो सा सी सू से सो दा".split()
_b=font(112).getbbox('गोसीसूदा'); LY=int((158-(_b[3]-_b[1]))/2-_b[1])+14
def letters(n_,head):
    im=blank(); d=ImageDraw.Draw(im); w,h,g=168,158,12
    pl=blank(); ImageDraw.Draw(pl).rounded_rectangle((40,940,944,1396),36,fill=(8,8,34,165)); im.alpha_composite(pl); d=ImageDraw.Draw(im)
    f=font(58); d.text((492-d.textlength(head,font=f)/2,952),head,font=f,fill=WHITE)
    for k,l in enumerate(LET[:n_]):
        r=k//5; c=k%5; m=5 if r==0 else 4; x=492-(m*w+(m-1)*g)/2+c*(w+g); y=1048+r*(h+g)
        d.rounded_rectangle((x,y,x+w,y+h),26,fill=(255,206,70,255),outline=(255,244,190,255),width=4); f=font(112); d.text((x+w/2-d.textlength(l,font=f)/2,y-14+LY),l,font=f,fill=(40,14,60,255))
    return im
for tag,head,a,b in (("p","इन अक्षरों से नाम है? राशि कुंभ",.25,T[1]),("q","आपका नाम इनमें से किससे?",T[6]+.1,D)):
    for k in range(1,10): letters(k,head).save(f"L{tag}{k}.png"); layers.append((f"L{tag}{k}.png",a+(k-1)*.08,a+k*.08 if k<9 else b))
blank().save("blank.png")
def shot(i):
    l,k,pic,kind,zoom,_=SHOTS[i]; dur=round(ST[i+1]-ST[i],2); subprocess.run([sys.executable,S+"tools/alive.py",pic,str(dur),str(kind),f"s{i}.mp4",zoom],check=True); return dur
if "keep" not in sys.argv:
    with ThreadPoolExecutor(4) as p: print("shots",list(p.map(shot,range(N))))
fx=np.zeros((n,2)); vo=np.zeros(n)
def add(x,at,g):
    i=int(max(0,at)*SR); x=np.stack([x,x],1) if x.ndim==1 else x; x=x[:max(0,n-i)]; fx[i:i+len(x)]+=x*g
def hit(s=1.6):
    x=np.arange(int(s*SR))/SR; return np.sin(2*np.pi*np.cumsum(48*(1+2.2*np.exp(-x*26)))/SR)*np.exp(-x*4.2)
add(hit(.9),0,.35); add(sfx.bell(4,f=520),1.0,.25); add(hit(),at(0,3),.8); add(sfx.wind(T[2]-at(0,3))*sfx.env(T[2]-at(0,3),[(0,0),(.6,1),(T[2]-at(0,3)-.5,1),(T[2]-at(0,3),0)])[:,None],at(0,3),.35)
add(sfx.bell(2.5,f=390),at(0,5),.18); add(hit(),T[2],.8); add(sfx.bell(4,f=620),T[2],.35); add(sfx.shimmer(3),at(2,3),.35); add(hit(2),T[3],1.2); add(sfx.bell(4,f=780),T[3],.35); add(sfx.shimmer(3.2),PP[3][1][0],.3); add(sfx.bell(3,f=930),PP[3][4][0],.2)
add(hit(2),T[4],1.0); add(sfx.bell(3,f=620),PP[5][3][0],.25); add(hit(2),PP[6][2][0],1.1); add(sfx.bell(5,f=460),PP[6][2][0],.5)
for t in ST[1:N]: add(sfx.puff(.5),t-.18,.16)
music_bed.make_upbeat("bed.wav",D+.5,seed=11); b,r=sf.read("bed.wav"); b=b if b.ndim>1 else np.stack([b,b],1); x=np.arange(n)/SR*r
bed=np.stack([np.interp(x,np.arange(len(b)),b[:,c]) for c in (0,1)],1); bed/=np.abs(bed).max(); bed*=np.interp(np.arange(n)/SR,[0,1.3,D-1.2,D],[.25,.45,1,0])[:,None]
bed*=np.interp(np.arange(n)/SR,[0,PP[2][4][0]-.1,PP[2][4][0]+.1,T[3]-.05,T[3]+.05,D],[1,1,.15,.15,1.25,1.1])[:,None]
for i,v in enumerate(voice): j=int((T[i]+LEAD)*SR); vo[j:j+len(v)]+=v[:n-j]
sm=np.convolve(np.abs(vo),np.ones(9600)/9600,"same"); duck=1-.55*np.clip(sm/.05,0,1)
m=vo[:,None]*1.25+(fx*.5+bed*.17)*duck[:,None]; m=np.tanh(m*1.1); sf.write("mix.wav",m/np.abs(m).max()*.9,SR)
inp=[];g=""
for i in range(N): inp+=["-i",f"s{i}.mp4"]; g+=f"[{i}:v]fps=25,settb=1/25,setsar=1,format=yuv420p[v{i}];"
g+="".join(f"[v{i}]" for i in range(N))+f"concat=n={N}:v=1:a=0,eq=saturation=1.07:contrast=1.04[a];[a][{N}:v]overlay[z0];"; inp+=["-i","grad.png"]
for k,(p,a,b) in enumerate(layers): inp+=["-i",p]; g+=f"[z{k}][{N+1+k}:v]overlay=enable='between(t,{a:.3f},{b-.001:.3f})'[z{k+1}];"
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-i","mix.wav","-filter_complex",g+f"[z{len(layers)}]format=yuv420p[o];[{N+1+len(layers)}:a]loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.78:level=false,aresample=48000[s]","-map","[o]","-map","[s]","-t",str(D),"-c:v","libx264","-crf","19","-preset","fast","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
