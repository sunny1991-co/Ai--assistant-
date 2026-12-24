"""mesh3.py TAKE.wav OUT [keep]: the weekly one-sign Short on one untouched voice take."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed,bal_hanuman as bh
TAKE,OUT=sys.argv[1:3]; SR=48000; LEAD=0; NL=7
"""The voice is ONE take, untouched (owner: it must not sound like a machine); only the long breath after हरि ॐ is shorter.
Caption starts are the word times of the take (tools/words.py)."""
A0,A1=1.38,2.13; mv=lambda x:round(x if x<A0 else x-(A1-A0),3)
RAW=[[("हरि ॐ!",0),("*मेष राशि के यजमान",2.68),("ज़रा ध्यान दीजिए",4.65),("*सोमवार की रात",6.12),("एक बार आसमान की ओर",7.10),("*ज़रूर देखिएगा!",8.88)],
[("*क्यों?",10.28),("अरे, क्योंकि",11.0),("*मंगल, बृहस्पति, चंद्रमा",11.86),("*तीनों एक साथ आ रहे हैं",14.3),("वो भी आपकी",16.5),("*बुद्धि के घर में!",17.28)],
[("अब ये घर किसका है?",18.98),("*पढ़ाई का",20.4),("*संतान का",21.42),("*और नई सोच का",22.42)],
[("तो जो काम",24.95),("कब से मन में है",25.62),("पर शुरू नहीं हो पाया...",26.74),("*सोमवार को उसका",28.30),("*श्रीगणेश कर दीजिए!",29.40)],
[("*पर हाँ!",31.8),("बुधवार और गुरुवार",32.72),("जल्दबाज़ी में किसी को",34.5),("*ज़ुबान मत दीजिएगा",35.98)],
[("*और नए साल का पहला दिन?",37.78),("उस दिन चंद्रमा होंगे",40.1),("*आपके जीवनसाथी के घर में!",41.62)],
[("तो बताइए",44.45),("नए साल की पहली मिठाई",45.55),("*किसे खिलाएँगे?",47.08),("नीचे लिख दीजिए",48.3),("*कल्याण हो!",50.1),("*जय बजरंगबली!",51.05)]]
CAP=[[c for c,_ in l] for l in RAW]
SHOTS=[(0,0,"p/mesh-a.jpg",7,"1.14,1.0",1412),(0,3,"p/mesh-l.jpg",7,"1.0,1.06",1370),(0,5,"p/mesh-l.jpg",7,"1.22,1.28",1370),(1,0,"p/mesh-b.jpg",8,"1.0,1.06",1370),(1,2,"p/mesh-g.jpg",7,"1.0,1.12",1370),(1,4,"p/mesh-g.jpg",7,"1.3,1.42",1370),(2,0,"p/mesh-m.jpg",8,"1.0,1.06",1370),(2,2,"p/mesh-m.jpg",8,"1.25,1.33",1370),(2,3,"p/mesh-h.jpg",8,"1.0,1.10",1370),
(3,0,"p/mesh-n.jpg",8,"1.0,1.08",1370),(3,3,"p/mesh-n.jpg",8,"1.28,1.38",1370),(4,0,"p/mesh-i.jpg",8,"1.25,1.18",1370),(4,1,"p/mesh-i.jpg",8,"1.0,1.10",1370),(5,0,"p/mesh-o.jpg",8,"1.0,1.06",1370),(5,1,"p/mesh-j.jpg",8,"1.0,1.06",1370),(5,2,"p/mesh-j.jpg",8,"1.28,1.38",1370),(6,0,"p/mesh-d.jpg",8,"1.0,1.10",1412),(6,3,"p/mesh-d.jpg",8,"1.22,1.28",1412),(6,4,"p/mesh-k.jpg",6,"1.0,1.10",1412)]
subprocess.run(["ffmpeg","-v","error","-y","-i",TAKE,"-af",f"aresample={SR},highpass=f=70","-ac","1","take.wav"],check=True); x,_=sf.read("take.wav")
i,j=int(A0*SR),int(A1*SR); k=int(.03*SR); f=np.linspace(0,1,k); x=np.concatenate([x[:i-k],x[i-k:i]*(1-f)+x[j-k:j]*f,x[j:]])
x=np.stack([x,.0*x])[0]; d1,d2=int(.045*SR),int(.085*SR); y=x.copy(); y[d1:]+=.08*x[:-d1]; y[d2:]+=.05*x[:-d2]   # the quiet courtyard the owner heard and chose
x=y; voice=[x/(np.sqrt(np.mean(x[np.abs(x)>.02]**2))+1e-9)*.13]
D=round((len(x)/SR+.75)*25)/25; n=int(D*SR); T=[0]+[mv(l[0][1]) for l in RAW[1:]]+[D]; print("seconds",D)
flat=[mv(b) for l in RAW for _,b in l]+[D-.45]; it=iter(range(len(flat))); PP=[[(flat[q],flat[q+1]) for q in (next(it) for _ in l)] for l in RAW]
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
    for k,(n_,v) in enumerate(zip((26,27,28,29,30,31,1),"शनि रवि सोम मंगल बुध गुरु शुक्र".split())):
        x=x0+k*(w+g); c=mark.get(n_); big=10 if c else 0
        if c:
            gl=blank(); ImageDraw.Draw(gl).rounded_rectangle((x-18,y-18,x+w+18,y+168),30,fill=c[:3]+(170,)); im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(20))); d=ImageDraw.Draw(im)
        d.rounded_rectangle((x-big//2,y-big,x+w+big//2,y+150+big),22,fill=c or (18,20,52,205),outline=(255,214,90,255 if c else 120),width=3)
        ink=(30,14,40,255) if c else (235,235,250,255)
        for t,yy,s in ((str(n_),y+8,62),(v,y+88,38)):
            f=font(s); d.text((x+w/2-d.textlength(t,font=f)/2,yy),t,font=f,fill=ink)
badge=blank(); d=ImageDraw.Draw(badge); f=font(46); t="मेष राशि  |  26 दिसंबर से 1 जनवरी"; w=d.textlength(t,font=f); d.rounded_rectangle((540-w/2-34,150,540+w/2+34,232),41,fill=(18,14,48,190),outline=(255,214,90,220),width=3); d.text((540-w/2,157),t,font=f,fill=GOLD); badge.save("badge.png")
layers=[]
grad=np.zeros((1920,1080,4),np.uint8); a=np.clip((np.arange(1920)-1000)/420,0,1)*np.clip((1920-np.arange(1920))/300+.55,0,1); grad[:,:,3]=(a*135)[:,None]; Image.fromarray(grad).save("grad.png")
print([[round(a-T[i],2) for a,b in p] for i,p in enumerate(PP)]); ST=[T[l] if k==0 else round(PP[l][k][0]*25)/25 for l,k,*_ in SHOTS]+[D]; N=len(SHOTS)
for i in range(NL):
    for k,(c,(a,b)) in enumerate(zip(CAP[i],PP[i])):
        y=[s[5] for s in SHOTS if s[0]==i and s[1]<=k][-1]; g=c.startswith("*"); big=i==0 and k==0
        im=blank(); text(im,c.lstrip("*"),y-(15 if g else 0),150 if big else (108 if g else 94),GOLD if g or big else WHITE); im.save(f"c{i}{k}.png"); layers.append((f"c{i}{k}.png",a,b))
gold,amber=(255,206,70,255),(255,140,70,255)
def at(l,k): return ST[[(s[0],s[1]) for s in SHOTS].index((l,k))]
layers.append(("badge.png",0,D))
for k,(y,m,a,b) in enumerate([(1150,{28:gold},T[1]+.05,T[2]),(1150,{28:gold},T[3]+.05,T[4]),(1150,{30:amber,31:amber},PP[4][1][0],T[5]),(1150,{1:gold},T[5]+.05,T[6])]):
    im=blank(); strip(im,y,m); im.save(f"d{k}.png"); layers.append((f"d{k}.png",a,b))
LET="चू चे चो ला ली लू ले लो अ".split()
_b=font(112).getbbox('चोलीलूअ'); LY=int((158-(_b[3]-_b[1]))/2-_b[1])+14
def letters(n_,head):
    im=blank(); d=ImageDraw.Draw(im); w,h,g=168,158,12
    pl=blank(); ImageDraw.Draw(pl).rounded_rectangle((40,940,944,1396),36,fill=(8,8,34,165)); im.alpha_composite(pl); d=ImageDraw.Draw(im)
    f=font(58); d.text((492-d.textlength(head,font=f)/2,952),head,font=f,fill=WHITE)
    for k,l in enumerate(LET[:n_]):
        r=k//5; c=k%5; m=5 if r==0 else 4; x=492-(m*w+(m-1)*g)/2+c*(w+g); y=1048+r*(h+g)
        d.rounded_rectangle((x,y,x+w,y+h),26,fill=(255,206,70,255),outline=(255,244,190,255),width=4); f=font(112); d.text((x+w/2-d.textlength(l,font=f)/2,y-14+LY),l,font=f,fill=(40,14,60,255))
    return im
for tag,head,a,b in (("p","इन अक्षरों से नाम है? राशि मेष",.35,PP[0][3][0]),("q","आपका नाम इनमें से किससे?",T[6]+.1,PP[6][3][0])):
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
add(hit(.9),0,.6); add(sfx.bell(4,f=520),.8,.25)
add(hit(1.2),PP[0][2][0],.9); add(sfx.shimmer(2.5),PP[0][2][0],.3); add(hit(),T[1],.7)
for k in (1,2,3): add(sfx.bell(3,f=560+k*90),PP[2][k][0],.3)
add(hit(2),PP[1][3][0],1.0); add(hit(),PP[3][3][0],1.0); add(sfx.bell(4,f=780),PP[3][3][0],.35); add(hit(2),T[4],1.2); add(sfx.shimmer(3),T[5],.35); add(sfx.bell(5,f=520),PP[5][1][0],.4); add(hit(2),PP[6][3][0],1.1); add(sfx.bell(5,f=460),PP[6][3][0],.5)
for t in ST[1:N]: add(sfx.puff(.5),t-.18,.16)
music_bed.make_upbeat("bed.wav",D+.5,seed=11); b,r=sf.read("bed.wav"); b=b if b.ndim>1 else np.stack([b,b],1); x=np.arange(n)/SR*r
bed=np.stack([np.interp(x,np.arange(len(b)),b[:,c]) for c in (0,1)],1); bed/=np.abs(bed).max(); bed*=np.interp(np.arange(n)/SR,[0,1.3,D-1.2,D],[.45,.6,1,0])[:,None]
bed*=np.interp(np.arange(n)/SR,[0,T[4]-.1,T[4],PP[4][1][0]-.05,PP[4][1][0]+.05,D],[1,1,.2,.2,1.15,1.1])[:,None]
for i,v in enumerate(voice): j=int((T[i]+LEAD)*SR); vo[j:j+len(v)]+=v[:n-j]
sm=np.convolve(np.abs(vo),np.ones(9600)/9600,"same"); duck=1-.55*np.clip(sm/.05,0,1)
m=vo[:,None]*1.25+(fx*.5+bed*.17)*duck[:,None]; m=np.tanh(m*1.1); sf.write("mix.wav",m/np.abs(m).max()*.9,SR)
inp=[];g=""
for i in range(N): inp+=["-i",f"s{i}.mp4"]; g+=f"[{i}:v]fps=25,settb=1/25,setsar=1,format=yuv420p[v{i}];"
g+="".join(f"[v{i}]" for i in range(N))+f"concat=n={N}:v=1:a=0,eq=saturation=1.07:contrast=1.03:gamma=1.14[a];[a][{N}:v]overlay[z0];"; inp+=["-i","grad.png"]
for k,(p,a,b) in enumerate(layers): inp+=["-i",p]; g+=f"[z{k}][{N+1+k}:v]overlay=enable='between(t,{a-.006:.3f},{b-.007:.3f})'[z{k+1}];"
subprocess.run(["ffmpeg","-v","error","-y",*inp,"-i","mix.wav","-filter_complex",g+f"[z{len(layers)}]format=yuv420p[o];[{N+1+len(layers)}:a]loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.78:level=false,aresample=48000[s]","-map","[o]","-map","[s]","-t",str(D),"-c:v","libx264","-crf","19","-preset","fast","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
