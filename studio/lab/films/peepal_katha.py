"""The long Peepal legend, 1920x1080. python peepal_katha.py WORK plan | shots k/n | join
WORK: clips/kNN.mp4 (sharpened, 16 pictures a second), big/, shots/, mix.wav. A clip that is not there yet: its picture of day/p, only to look at cuts ("still")."""
import sys,os,json,subprocess,hashlib,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent; LAB=H.parent; WORK=Path(sys.argv[1]); CMD=sys.argv[2]; W,HH,FPS=1920,1080,30
T=json.loads((LAB/"scripts/kumbh/peepal-katha-times.json").read_text()); D=415.0; OK=json.loads((LAB/"scripts/clip-clean-seconds.json").read_text())
# line: [(clip, share of the line)]   what is said is what is seen
P={0:[("k01",.55),("k60",.45)],1:[("k61",.55),("k44",.45)],2:[("k63",.5),("k02",.5)],3:[("k03",.45),("k32",.55)],4:[("k04",1)],5:[("k05",.45),("k08",.55)],6:[("k06",.5),("k07",.5)],7:[("k09",1)],8:[("k10",.6),("k11",.4)],9:[("k03",1)],10:[("k62",1)],
11:[("k12",.35),("k13",.35),("k14",.3)],12:[("k15",1)],13:[("k16",.55),("k17",.45)],14:[("k17",1)],15:[("k60",1)],16:[("k18",1)],17:[("k19",1)],18:[("k20",.5),("k21",.5)],19:[("k22",1)],20:[("k09",.42),("k23",.58)],21:[("k19",1)],22:[("k24",.5),("k25",.5)],23:[("k26",.5),("k27",.5)],24:[("k28",1)],25:[("k29",1)],
26:[("k28",.35),("k30",.65)],27:[("k31",1)],28:[("k32",1)],29:[("k01",.4),("k15",.6)],30:[("k33",.5),("k15",.5)],31:[("k63",.3),("k64",.3),("k44",.4)],32:[("k34",1)],33:[("k02",1)],34:[("k35",1)],35:[("k36",1)],36:[("k37",.6),("k32",.4)],37:[("k63",.55),("k36",.45)],38:[("k64",1)],39:[("k38",.38),("k02",.24),("k39",.38)],40:[("k40",.6),("k47",.4)],
41:[("k61",1)],42:[("k61",.3),("k41",.25),("k42",.45)],43:[("k43",.5),("k44",.5)],44:[("k35",.22),("k45",.33),("k61",.18),("k45",.27)],45:[("k46",.5),("k47",.5)],46:[("k48",1)],47:[("k49",1)],48:[("k49",1)],49:[("k66",.34),("k50",.3),("k51",.36)],50:[("k48",.5),("k01",.5)],51:[("k52",.62),("k32",.38)],52:[("k65",.6),("k36",.4)],53:[("k60",1)],54:[("k53",.5),("k51",.5)],55:[("k36",1)],56:[("k66",.3),("k53",.35),("k54",.35)],57:[("k27",.5),("k54",.5)],
58:[("k55",.62),("k59",.38)],59:[("k56",.5),("k03",.2),("k32",.3)],60:[("k42",.3),("k46",.3),("k58",.4)],61:[("k57",1)],62:[("k59",1)]}
# words on the picture: (line, from, to as share of the line, text; *gold*)
C=[(0,.5,1,"फिर भी काम *रुके हुए?*"),(1,.5,1,"*3 गलतियाँ*"),(2,.35,.62,"कितने शनिवार?"),(2,.62,1,"किस दिन *नहीं?*"),(3,.62,1,"पीपल ही *क्यों?*"),(5,0,.35,"महर्षि *दधीचि*"),(12,.45,1,"नाम पड़ा *पिप्पलाद*"),(14,0,1,"मेरे साथ ही *ऐसा क्यों?*"),(16,.35,1,"*शनि की दशा*"),(19,.55,1,"माँगो!"),(25,.6,1,"उसने *माफ़ कर दिया*"),(27,.3,1,"शनिदेव का *वचन*"),(30,.4,1,"आपका *पीपल* कौन बना? नीचे लिखिए"),
(31,.42,.62,"कितने शनिवार?"),(31,.62,.8,"किस दिन *नहीं?*"),(33,0,1,"शनिवार, *सूरज ढलने के बाद*"),(34,.25,1,"*सरसों का तेल*, काले तिल"),(35,.5,1,"*ॐ शं शनैश्चराय नमः*"),(36,.1,.5,"सात *परिक्रमा*"),(37,.3,.68,"कोई *पक्की गिनती नहीं*"),(37,.7,1,"*7 शनिवार* का संकल्प"),(38,.35,1,"*रविवार* और सूर्योदय से पहले नहीं"),(39,.4,.62,"मंदिर का *पीपल*"),(40,0,.5,"दीवार या छत पर *नहीं*"),
(42,0,.3,"गलती 1: *जड़ से सटाकर*"),(42,.65,1,"*एक हाथ* दूर"),(43,0,.35,"गलती 2: *तुरंत चल देना*"),(43,.55,.8,"*दो मिनट* बैठिए"),(44,.32,.6,"गलती 3: *जड़ में तेल*"),(45,.35,1,"एक लोटा पानी, *एक पौधा*"),(46,0,1,"*कुंभ राशि*"),(47,.45,1,"साढ़ेसाती का *आख़िरी दौर*"),(48,0,.5,"*3 जून 2027*"),(50,.6,1,"नीचे लिखिए: *कुंभ*"),(51,.2,1,"*6 फरवरी:* शनि अमावस्या"),(52,0,1,"*27 फरवरी, 27 मार्च*"),(53,.6,1,"इससे *मिलता क्या है?*"),(55,.4,1,"दीया *आपकी जगह काम नहीं करेगा*"),(58,.55,1,"वृक्षों में *मैं पीपल हूँ*"),(59,.5,.75,"क़रीब *2,300 साल*"),(60,0,.3,"*एक दीया*"),(60,.3,.55,"*एक लोटा पानी*"),(60,.55,1,"*एक माफ़ी*"),(62,0,1,"*जय शनिदेव*")]
def te(i): return T[i+1][0] if i+1<len(T) else D
SH=[]                                                   # (from, to, clip)
for i,(t,_) in enumerate(T):
    a=t; z=te(i); s=sum(x for _,x in P[i])
    for c,x in P[i]: b=a+(z-t)*x/s; SH.append([round(a*FPS),round(b*FPS),c]); a=b
S2=[]
for x in SH:                                            # the same drawing twice running: one longer view
    if S2 and S2[-1][2]==x[2] and x[1]-S2[-1][0]<7.5*FPS: S2[-1][1]=x[1]
    else: S2.append(x)
SH=S2
def has(c): return (WORK/"clips"/f"{c}.mp4").exists()
F="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
def cap(s,z=88):
    while 1:
        f=ImageFont.truetype(F,z); L=[(p,i%2) for i,p in enumerate(s.split("*")) if p]; w=sum(f.getlength(p) for p,_ in L)
        if w<1500: break
        z-=4
    im=Image.new("RGBA",(int(w)+60,int(z*1.8))); d=ImageDraw.Draw(im)
    for o in (1,0):
        x=30
        for p,g in L: d.text((x,12+7*o),p,font=f,fill=(0,0,0,130) if o else (255,214,90) if g else (255,255,255),stroke_width=9 if o else 7,stroke_fill=(0,0,0,110) if o else (16,10,10)); x+=f.getlength(p)
    return np.array(im).astype(np.float32)
CA=[]
for i,a,b,s in C: t,z=T[i][0],te(i); CA.append((round((t+(z-t)*a)*FPS),round((t+(z-t)*b)*FPS)-3,s))
MOVE=[((1.0,1.07),(.5,.5),(.5,.48)),((1.09,1.09),(.455,.5),(.545,.5)),((1.12,1.01),(.5,.48),(.5,.5)),((1.09,1.09),(.545,.5),(.455,.5))]; AGAIN=[((1.22,1.32),(.46,.47),(.48,.47)),((1.34,1.2),(.54,.47),(.52,.48)),((1.25,1.25),(.44,.47),(.55,.47))]
def frames(c):
    if not has(c):
        im=cv2.imdecode(np.fromfile(LAB/f"day/p/{c}.webp",np.uint8),1) if (LAB/f"day/p/{c}.webp").exists() else np.full((720,1280,3),60,np.uint8); return [cv2.resize(im,(W,HH))]*122
    p=WORK/"clips"/f"{c}.mp4"; o=WORK/"big"/f"{c}.mp4"; o.parent.mkdir(exist_ok=True)
    if not o.exists() or o.stat().st_mtime<p.stat().st_mtime: sys.path.insert(0,str(LAB/"tools")); import between; between.go(str(p),str(o)+".t.mp4",W,HH); os.replace(str(o)+".t.mp4",o)
    v=cv2.VideoCapture(str(o)); L=[]
    while 1:
        ok,f=v.read()
        if not ok: return L
        L.append(f)
n={}; CAM=[]; a=b=0
for f0,f1,c in SH:
    k=n.get(c,0); n[c]=k+1
    if k: CAM.append((AGAIN[b%3],k)); b+=1
    else: CAM.append((MOVE[a%4],0)); a+=1
if CMD=="plan":
    u={}
    for x in SH: u[x[2]]=u.get(x[2],0)+1
    print(len(SH),"shots; clips there",sum(has(c) for c in u),"of",len(u),"; missing",[c for c in u if not has(c)]); print("often",{c:k for c,k in u.items() if k>2})
    for f0,f1,c in SH:
        d=(f1-f0)/FPS; g=min(4.03,OK.get(c,4.03))
        if d>6.5 or d<1.2 or d/g>1.7: print(f"{f0/FPS:.1f}s {c} {d:.1f}s clean {g}")
if CMD=="shots":
    k,m=map(int,sys.argv[3].split("/")); cv2.setNumThreads(1); (WORK/"shots").mkdir(exist_ok=True)
    for i,((f0,f1,c),(((z0,z1),p0,p1),use)) in enumerate(zip(SH,CAM)):
        if i%m!=k: continue
        N=f1-f0; cs=[x for x in CA if x[0]<f1 and x[1]>f0]; mt=os.path.getmtime(WORK/"clips"/f"{c}.mp4") if has(c) else 0
        dst=WORK/"shots"/f"{i:03d}-{hashlib.md5(json.dumps([f0,f1,c,z0,z1,p0,p1,cs,mt,OK.get(c),'v1']).encode()).hexdigest()[:10]}.mp4"
        if dst.exists(): continue
        for x in (WORK/"shots").glob(f"{i:03d}-*"): x.unlink()
        L=frames(c); e=min(len(L)-1,round(OK.get(c,9)*FPS)); sp=min(1,e/max(1,N-1)); sw=sp<.6; sp=.62 if sw else sp; q0=(e-N) if use%2 and e>N+6 else 0; G=[(x,y,cap(s)) for x,y,s in cs]
        E=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{HH}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-g","30",str(dst)+".t.mp4"],stdin=subprocess.PIPE)
        for j in range(N):
            x=q0+j*sp
            if sw: x%=2*e; x=x if x<=e else 2*e-x
            A=int(x); t=x-A; im=L[A] if t<.04 or A>=e else cv2.addWeighted(L[A],1-t,L[A+1],t,0)
            u=j/max(1,N-1); z=z0+(z1-z0)*u; hw,hh=W/2/z,HH/2/z; cx=min(max((p0[0]+(p1[0]-p0[0])*u)*W,hw),W-hw); cy=min(max((p0[1]+(p1[1]-p0[1])*u)*HH,hh),HH-hh)
            im=cv2.warpAffine(im,np.float32([[z,0,W/2-cx*z],[0,z,HH/2-cy*z]]),(W,HH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); fr=f0+j
            for a,b,g in G:
                if a<=fr<b:
                    al=min(1,(fr-a+1)/6,(b-fr)/5); y=int(935-g.shape[0]/2+12*(1-al)); x0=(W-g.shape[1])//2; r=im[y:y+g.shape[0],x0:x0+g.shape[1]].astype(np.float32); m_=g[...,3:]/255*al; im[y:y+g.shape[0],x0:x0+g.shape[1]]=(r*(1-m_)+g[...,2::-1]*m_).astype(np.uint8)
            E.stdin.write(im.tobytes())
        E.stdin.close(); E.wait(); os.replace(str(dst)+".t.mp4",dst)
if CMD=="join":
    L=sorted((WORK/"shots").glob("*.mp4")); assert len(L)==len(SH),(len(L),len(SH)); (WORK/"l.txt").write_text("".join(f"file '{x.resolve()}'\n" for x in L))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(WORK/"l.txt"),"-i",str(WORK/"mix.wav"),"-map","0:v","-map","1:a","-vf",f"fade=t=out:st={D-1.2}:d=1.2","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-t",str(D),"-movflags","+faststart",str(WORK/"peepal-katha.mp4")],check=True)
