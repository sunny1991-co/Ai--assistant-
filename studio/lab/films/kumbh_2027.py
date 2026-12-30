"""Film 1 of कुंभ भाग्य दीप: the whole year 2027.  python kumbh_2027.py WORKDIR plan|shots [k/n]|join     lines.json, voice.wav, music.wav, c/ (free clips), g/ (own wheels), m/ (own people scenes)
A shot: (clip, share of the line, start in the clip, (zoom from,to), (centre x,y), {tag, sub, sp})"""
import json,sys,os,subprocess,hashlib,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
os.chdir(sys.argv[1]); LN=json.load(open("lines.json")); FPS=30; W,H=1920,1080; BF="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"; F=lambda z:ImageFont.truetype(BF,z); G=(255,214,120)
def s(c,w=1,q=0,z=(1.0,1.07),p=(.5,.5),**o): return (c,w,q,z,p,o)
I=(1.0,1.09); O=(1.1,1.0); C=(1.0,1.0)
SH={
0:[s("stars1",2.6,0,(1.0,1.1)),s("saturn4",3,2.5,(1.15,1.3),(.42,.5),tag="3 जून 2027",sub="सुबह 5:28"),s("saturn1",3,0,O),s("kb3",3.4,0,I)],
1:[s("g:a3jun",5.6,0,C),s("dawn2",4,0,I)],
}
SH[2]=[s("sky3-0",2.6,0,I),s("clock",3.2,0,(1.25,1.35),(.3,.5),tag="20 अक्टूबर",sub="ये तारीख़ याद रखिए"),s("saturn3",3,4.5,I),s("sky3-1",2.6,0,O)]
SH[3]=[s("g:y0",4.6,0,C),s("g:y139",3.4,0,C)]
SH[4]=[s("astro",3,0,I,tag="चंद्र राशि: कुंभ",sub="नाम अक्षर  ग, स, द"),s("ghat5",3.4,0,I),s("zodiac-1",3.2,0,O)]
SH[5]=[s("ghat4",2.4,0,(1.08,1.18)),s("g:ss1",5,0,C)]
SH[6]=[s("kb3",3.6,0,I),s("rain",2.7,0,O)]
SH[7]=[s("g:ss2",2.8,0,C),s("kb11",3.3,0,I)]
SH[8]=[s("g:ss3",3.4,0,C),s("kb10",2.7,0,I),s("jar-0",2.2,0,O)]
SH[9]=[s("saturn3",3.4,4.5,I),s("dungeon-2",0),s("temple3",3,3.2,O),s("diya2",3.8,0,I)]
SH[10]=[s("road-2",2.7,0,I),s("rail",2.7,0,O)]
SH[11]=[s("door-0",2.6,2.4,(1.3,1.42),(.5,.45),tag="पहला दरवाज़ा",sub="जनवरी से 2 जून"),s("ghat2",2.7,0,I)]
SH[12]=[s("g:guru6",6.2,0,C),s("jup2",3.4,0,I),s("pen",3.6,0,O)]
SH[13]=[s("kb10",3,.2,(1.15,1.3)),s("bills-2",3,0,O),s("jar-0",3.4,3.5,I),s("road-0",3.5,0,I)]
SH[14]=[s("kb5",3.6,0,I),s("exam-2",2.8,5.1,I),s("exam-0",2.8,0,O)]
SH[15]=[s("incense",3,3,O,tag="6 फरवरी, शनिवार",sub="शनि अमावस्या, मौनी अमावस्या"),s("lampflower",2.8,3.6,I),s("kb1",3.6,.4,I),s("kb7",3.6,0,I),s("diya1",1.8,2,(1.1,1.2))]
SH[16]=[s("sun1",2.6,0,I),s("g:sun1",4,0,C),s("bazaar",2.4,0,I)]
SH[17]=[s("g:mars7",4.8,0,C),s("mars2",2.2,0,I),s("kb12",3.6,0,I),s("ghat6",2,0,O)]
SH[18]=[s("saturn4",2.7,2.5,(1.2,1.45),tag="3 जून",big=1)]
SH[19]=[s("g:b3jun",5.8,0,C),s("saturn1",2.4,4,I),s("bridge-1",2.4,1.1,O)]
SH[20]=[s("book",2.6,0,I),s("g:h36",6,0,C)]
SH[21]=[s("aarti1",3,0,I,tag="4 जून",sub="शनि जयंती"),s("diya4",2.6,0,O),s("diya2",2.7,4,I)]
SH[22]=[s("g:guru7",7,0,C),s("jup1",3.2,5,(1.3,1.5))]
SH[23]=[s("g:joda",4.2,0,C),s("g:y4m",4.6,0,C),s("dawn2",3,4,O)]
SH[24]=[s("kb11",2.8,1.2,(1.12,1.25)),s("kb2",3.9,1,(1.1,1.22)),s("kb8",4.2,0,I)]
SH[25]=[s("wedding-0",2.6,0,I),s("shopin-0",2.4,0,O),s("shopin-2",2.3,0,I)]
SH[26]=[s("saturn2",2.8,0,I),s("bridge-1",2.4,1.1,(1.2,1.3),(.4,.5)),s("sewing-2",0),s("chai2",2.8,2,O)]
SH[27]=[s("saturn4",3.2,4,O,tag="9 अगस्त",sub="शनि की उल्टी चाल"),s("rain",2.8,4,I),s("kb4",3.4,0,I),s("dawn3",3.2,0,I)]
SH[28]=[s("stars1",3.3,6,(1.02,1.14),tag="20 अक्टूबर",big=1)]
SH[29]=[s("g:okt",6,0,C),s("saturn3",2.6,3,O),s("sky3-2",2.6,0,I)]
SH[30]=[s("g:feb28",6.4,0,C),s("ghat3",2.4,0,I),s("dawn1",2.6,2,O)]
SH[31]=[s("exam-0",2.8,3.5,I),s("pen",2.8,3,O)]
SH[32]=[s("sign-0",3.2,1.6,I),s("kb12",3,1.2,(1.1,1.22)),s("bills-0",2.6,.5,I),s("incense",2.4,0,O)]
SH[33]=[s("jar-0",3.6,1.5,(1.15,1.3)),s("kb10",2.3,.9,(1.05,1.2)),s("moonc",2.5,2,O)]
SH[34]=[s("g:mars10",4.2,0,C),s("office-0",2.4,.5,I),s("g:mars11",4.2,0,C),s("kb2",3.4,2,(1.25,1.12))]
SH[35]=[s("g:guru8",4,0,C),s("book",2.3,3,O),s("sign-0",2.6,0,O)]
SH[36]=[s("zodiac-0",2.6,2,(1.12,1.0)),s("market1",2.9,1,I),s("street",3,0,I)]
SH[37]=[s("office-1",0),s("kb11",3.6,.6,I,tag="नौकरी"),s("pen",3.4,1.5,I),s("office-0",3.4,3,I)]
SH[38]=[s("kb2",3.6,.5,O,tag="दुकान, धंधा"),s("sign-0",2.6,4,I),s("ghat1",0),s("mumbai",3,2.4,O),s("bills-2",3.4,4,I)]
SH[39]=[s("kb4",3.6,.3,I,tag="घर सँभालने वाली"),s("village",2.6,0,O),s("g:venus1",3.6,0,C),s("venus",2,1,I),s("kb4",3.4,1.6,(1.25,1.12),(.6,.6))]
SH[40]=[s("kb5",3.4,.5,I,tag="विद्यार्थी"),s("sky3-1",2.8,3,I),s("exam-2",0),s("kb5",3,1.8,(1.25,1.35),(.55,.55))]
SH[41]=[s("train",2.4,0,O),s("kb14",3.6,0,I),s("kb6",3.6,0,I)]
SH[42]=[s("temple1",2.6,0,I,tag="एक पुरानी कथा"),s("temple3",2.7,0,O)]
SH[43]=[s("jup2",1.8,3,O),s("mars1",1.6,0,I),s("dungeon-2",2,.2,I),s("saturn1",2.2,5,I)]
SH[44]=[s("dungeon-0",5.8,1,(1.1,1.5))]
SH[45]=[s("door-0",2.6,2.6,(1.4,1.2),(.5,.45)),s("saturn1",2.6,2,I),s("diya1",2,0,O),s("lampflower",2.4,3.6,I)]
SH[46]=[s("aarti1",3.4,3,O),s("diya4",3.4,3,I)]
SH[47]=[s("lampflower",2.4,5,O),s("kb9",3,0,I),s("kb1",2.6,1.4,(1.3,1.15),(.5,.6))]
SH[48]=[s("g:mars8",4.4,0,C),s("mumbai",2.4,0,I),s("doctor-0",0),s("jalebi",2.2,5,O),s("doctor-1",0),s("sky3-2",0),s("moonc",2.6,0,I),s("ghat7",3,0,I)]
SH[49]=[s("g:rahu",3.6,0,C),s("kb3",3,.6,(1.2,1.08)),s("sleep-0",3,0,I),s("pen",3.4,4,I)]
SH[50]=[s("eclipse-2",3,0,I,tag="2 अगस्त",sub="सोमवार, सूर्य ग्रहण"),s("eclipse-0",3.2,0,(1.1,1.25),(.35,.45)),s("shiva2",2.2,0,I),s("diya2",2.6,2,I)]
SH[51]=[s("temple1",2.4,3,O,tag="3 छोटे उपाय"),s("diya4",2.4,5,I)]
SH[52]=[s("kb9",3.8,.1,I,up=1,tag="1. हनुमान चालीसा"),s("diya1",2.9,4,O)]
SH[53]=[s("kb13",3.8,0,I,up=1,tag="2. मेहनत का पैसा"),s("market2",2.8,0,O),s("kb13",3,2,(1.3,1.18),(.5,.45)),s("saturn3",2.6,5.5,I),s("diya2",2.8,1,O)]
SH[54]=[s("kb14",5.4,0,I,up=1,tag="3. बुज़ुर्ग का साथ")]
SH[55]=[s("g:yend",9.7,0,C)]
SH[56]=[s("road-2",2.6,4,I),s("bridge-2",2.7,0,O)]
SH[57]=[s("ghat5",2.6,5,I,tag="आपकी सीख?",sub="नीचे लिखिए"),s("kb6",2.4,.8,(1.1,1.2)),s("ghat4",2.4,5,(1.2,1.1)),s("lampflower",2.2,5.6,I)]
SH[58]=[s("diya1",2,1,I),s("dawn2",2,5,O)]
END=2.6                                                                    # the last picture stays after the last word
def path(c):
    if c[:2]=="g:": return f"g/{c[2:]}.mp4"
    if c[:2]=="kb": return f"m/{c}.mp4"
    return f"c/c-{c}.mp4" if os.path.exists(f"c/c-{c}.mp4") else f"c/c-{c}-0.mp4"
def plan():
    out=[]
    for k,(n,a,t,d) in enumerate(LN):
        L=[x for x in SH[k] if x[1]>0]; T=sum(x[1] for x in L); a=max(0,a-.12) if k else 0; e=(LN[k+1][1]-.12) if k+1<len(LN) else a+d+END; u=a
        for x in L: v=u+(e-a)*x[1]/T; out.append((k,round(u*FPS),round(v*FPS),x)); u=v
    return out
assert not [x for x in LN if any("a"<=c.lower()<="z" for c in x[2])],"Latin letters in the words: they come out as empty boxes"
def chunks(k):                                                             # words on the screen: at most eight, cut at commas and stops
    t=LN[k][2]; w=t.split(); parts=[];cur=[]
    for x in w:
        cur.append(x)
        if x[-1] in "।?," and (len(cur)>=3 or x[-1] in "।?") or len(cur)>=7: parts.append(cur);cur=[]
    if cur: parts.append(cur)
    q=[]
    for p in parts:                                                        # no single word alone
        if q and len(p)==1 and len(q[-1])<8: q[-1]=q[-1]+p
        else: q.append(p)
    ln=lambda p:sum(len(x) for x in p)+(3 if p[-1][-1] in "।?" else 1); T=sum(map(ln,q)); a,d=LN[k][1],LN[k][3]-.25; r=[]; u=a
    for p in q: v=u+d*ln(p)/T; r.append((u,v," ".join(p))); u=v
    return r
def wrap(t,m=21):                                                          # beside the wheel the words stand in two or three short rows
    r=[""]
    for w in t.split(): r[-1:]=[(r[-1]+" "+w).strip()] if len(r[-1])+len(w)<m else [r[-1],w]
    return "\n".join(r)
def textim(t,z,col,st=5):
    f=F(z); b=ImageDraw.Draw(Image.new('L',(8,8))).multiline_textbbox((0,0),t,font=f,stroke_width=st,spacing=14); im=Image.new("RGBA",(b[2]-b[0]+24,b[3]-b[1]+24),(0,0,0,0)); d=ImageDraw.Draw(im); d.text((12-b[0]+3,12-b[1]+4),t,font=f,fill=(0,0,0,150),stroke_width=st,stroke_fill=(0,0,0,150),spacing=14); d.text((12-b[0],12-b[1]),t,font=f,fill=col,stroke_width=st,stroke_fill=(12,10,24),spacing=14); return im
def grade(im,c):
    if c[:2]=="g:": return im
    if c[:3]=="pee": h=cv2.cvtColor(im,cv2.COLOR_RGB2HSV).astype(np.float32); h[...,1]*=1.9; h[...,2]*=1.25; im=cv2.cvtColor(h.clip(0,255).astype(np.uint8),cv2.COLOR_HSV2RGB)
    x=im.astype(np.float32)/255; x=x*(1.0-.10*x+.10) ; x[...,0]*=1.03; x[...,2]*=.97; return x
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); VG=(1-.28*np.clip(np.hypot((xx-960)/1100,(yy-540)/640)-.55,0,1))[...,None]; SHD=(1-.38*np.clip((yy-830)/250,0,1))[...,None]
def render(i,p):
    k,f0,f1,(c,w,q,z,ce,o)=p; n=f1-f0; src=path(c); key=hashlib.md5(json.dumps((["w2"] if c[:2]=="g:" else [])+[p[0],f0,f1,c,q,z,ce,o,LN[k][2],os.path.getmtime(src)],ensure_ascii=False).encode()).hexdigest()[:10]; dst=f"s/{i:03d}-{key}.mp4"
    if os.path.exists(dst): return
    for x in Path("s").glob(f"{i:03d}-*"): x.unlink()
    m=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height:format=duration","-of","json",src])); sw,sh=m["streams"][0]["width"],m["streams"][0]["height"]; dur=float(m["format"]["duration"]); av=dur-q-.08; need=n/FPS; sp=o.get("sp",1.0)
    if c[:2]=="g:": sp=max(1.0,dur/need) if dur>need else dur/need-.002      # the wheel always plays whole
    elif av/sp<need: sp=av/need
    if sp<.45: print("TOO SLOW",i,c,round(sp,2))
    sc=max(W/sw,H/sh); a,b=int(np.ceil(sw*sc/2)*2),int(np.ceil(sh*sc/2)*2); fl=f"setpts=PTS/{sp:.4f},"+("minterpolate=fps=30:mi_mode=blend," if sp<.8 else "fps=30,")+f"scale={a}:{b}:flags=lanczos"
    D=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-ss",str(q),"-i",src,"-vf",fl,"-frames:v",str(n+2),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE); E=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-g","30",dst+".t.mp4"],stdin=subprocess.PIPE)
    wh=c[:2]=="g:" and c[2]!="y"; CP=[(int(u*FPS),int(v*FPS),textim(wrap(t) if wh else t,46 if wh else 56,(255,255,255))) for u,v,t in chunks(k)]; tg=[]
    if o.get("tag"):
        if o.get("big"): tg=[(textim(o["tag"],190,G,8),None,430)]
        else: tg=[(textim(o["tag"],112 if len(o["tag"])>2 else 170,G,7),110,250)]+([(textim(o["sub"],58,(255,255,255)),114,390 if len(o["tag"])>2 else 420)] if o.get("sub") else [])
    if o.get("up"): tg=[(a_,b_,y_-195) for a_,b_,y_ in tg]                      # above the heads
    fr=None
    for j in range(n):
        b0=D.stdout.read(a*b*3)
        if len(b0)==a*b*3: fr=np.frombuffer(b0,np.uint8).reshape(b,a,3)
        t=j/max(1,n-1); zz=z[0]+(z[1]-z[0])*t; cx,cy=ce[0]*a,ce[1]*b; hw,hh=W/2/zz,H/2/zz; cx=min(max(cx,hw),a-hw); cy=min(max(cy,hh),b-hh)
        im=cv2.warpAffine(fr,np.float32([[zz,0,W/2-cx*zz],[0,zz,H/2-cy*zz]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        if c[:2]!="g:": im=(grade(im,c)*VG*SHD*255).clip(0,255).astype(np.uint8)
        P=None; g=f0+j
        for u,v,tx in CP:
            if u<=g<v: P=Image.fromarray(im); P.paste(tx,(196,815-tx.height//2) if wh else ((W-tx.width)//2,975-tx.height//2),tx); break
        for tx,x0,y0 in tg:
            e=min(1,max(0,(j-4)/9)); e=e*e*(3-2*e); P=P or Image.fromarray(im)
            if e>0: al=tx if e>=1 else Image.fromarray((np.array(tx)*np.array([1,1,1,e])).astype(np.uint8),"RGBA"); P.paste(al,((W-tx.width)//2 if x0 is None else int(x0-46*(1-e)),y0),al)
        E.stdin.write((np.asarray(P) if P else im).tobytes())
    E.stdin.close(); E.wait(); D.kill(); os.replace(dst+".t.mp4",dst)
if __name__=="__main__":
    P=plan(); os.makedirs("s",exist_ok=True); mode=sys.argv[2]
    if mode=="plan":
        ds=[(b-a)/FPS for _,a,b,_ in P]; miss=sorted({x[0] for *_,x in P if not os.path.exists(path(x[0]))}); print(len(P),"shots, mean %.1f, longest %.1f"%(np.mean(ds),max(ds)),"end",P[-1][2]/FPS); print("missing",miss)
        for k,a,b,x in P:
            if (b-a)/FPS>5.2 and x[0][:2]!="g:": print("long",k,x[0],round((b-a)/FPS,1))
        for (k,_,_,x),(k2,_,_,y) in zip(P,P[1:]):
            if x[0]==y[0]: print("same twice",k,k2,x[0])
        from collections import Counter; print(Counter(x[0] for *_,x in P).most_common(16))
        print("longest words",max((len(t),t) for k in range(len(LN)) for *_,t in chunks(k)))
    if mode=="shots":
        a,n=map(int,(sys.argv[3] if len(sys.argv)>3 else "0/1").split("/")); lim=[int(x) for x in sys.argv[4].split("-")] if len(sys.argv)>4 else (0,len(P))
        for i,p in enumerate(P):
            if i%n==a and lim[0]<=i<lim[1] and os.path.exists(path(p[3][0])): render(i,p)
        print("done",a,flush=True)
    if mode=="join":
        fs=[sorted(Path("s").glob(f"{i:03d}-*.mp4")) for i in range(len(P))]; assert all(fs),[i for i,x in enumerate(fs) if not x]; Path("l.txt").write_text("".join(f"file '{x[0]}'\n" for x in fs)); D=P[-1][2]/FPS
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","concat","-safe","0","-i","l.txt","-i","mix.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-t",str(D),"-movflags","+faststart","film.mp4"],check=True); print("film",D)
