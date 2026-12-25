"""reel.py NAME OUT [PICDIR]: builds one of three Shorts (krodh, ungli, kanha) from takes, pictures p/N.jpg (or clips/N.mp4), own music and sounds."""
import sys,subprocess,os,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed as mb,talk
NAME,OUT=sys.argv[1:3]; P=sys.argv[3] if len(sys.argv)>3 else "p"; SR=48000; FPS=30; rng=np.random.default_rng(5)
def wav(f):
    subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-af",f"aresample={SR},highpass=f=65","-ac","1","tmp.wav"],check=True); return sf.read("tmp.wav")[0]
tone=lambda f,s,d,h=(1,.3,.1),a=.006:(lambda t:sum(g*np.sin(2*np.pi*f*(k+1)*t) for k,g in enumerate(h))*np.exp(-t*d)*np.minimum(1,t/a))(np.arange(int(s*SR))/SR)
def flute(f,s): x=mb._flute(rng,f,s,.5); return np.interp(np.arange(int(len(x)*SR/mb.RATE))*mb.RATE/SR,np.arange(len(x)),x)
def boom(s=1.8,f=48): t=np.arange(int(s*SR))/SR; return np.sin(2*np.pi*np.cumsum(f*(1+2.2*np.exp(-t*24)))/SR)*np.exp(-t*3)
def crack(): t=np.arange(int(.12*SR))/SR; return (rng.standard_normal(len(t))*np.exp(-t*260)+.9*np.sin(2*np.pi*1500*t)*np.exp(-t*120)+.7*np.sin(2*np.pi*420*t)*np.exp(-t*70))
def pop(): t=np.arange(int(.18*SR))/SR; return np.sin(2*np.pi*np.cumsum(350+900*np.minimum(1,t/.06))/SR)*np.exp(-t*22)
def whoosh(s=.5): x=sfx.bp(sfx.n(s),300,3500); return x*np.sin(np.pi*np.arange(len(x))/len(x))**2
fxs=[]; add=lambda s,t,g:fxs.append((s,t,g)); segs=[]; END=None; warm=False
if NAME=="krodh":                                    # (start, end in the take, silence before it)
    x=wav("krodh-1.wav"); CUT=[(.33,3.86,.28),(4.55,6.6,.14),(7.13,11.72,.12),(12.43,13.42,.32),(13.75,17.05,.12),(17.79,18.93,.8),(19.6,20.98,.12),(24.48,26.42,.45),(27.73,30.5,.2)]
    A=[]; t=0
    for a,b,g in CUT: t+=g; A.append(t); segs.append((x[int(a*SR):int(b*SR)],t)); t+=b-a
    D=t+1.5; U=lambda k,o=0:A[k]+o
    CAP=[(U(0),U(0,1.45),"मेरा त्रिशूल...",0),(U(0,1.45),U(1,-.1),"किसने उठाया?",1),(U(1),U(2,-.1),"पहले आवाज़ नीची कीजिए, स्वामी",0),(U(2),U(2,1.05),"देवी!",1),(U(2,1.05),U(2,2.7),"मेरे त्रिशूल को",0),(U(2,2.7),U(3,-.1),"हाथ लगाने का साहस किसका हुआ?",0),(U(3),U(4,-.05),"आपके बेटे का",1),
         (U(4),U(4,1.45),"और डाँटने से पहले...",0),(U(4,1.45),U(4,3.5),"ज़रा पीछे तो देखिए",1),(U(5),U(6),"एक चूहे को...",0),(U(6),U(6,1.8),"ठंड से बचाने के लिए...",1),(U(7),U(8),"जहाँ इतनी दया हो...",0),(U(8),U(8,2.95),"वहाँ मेरा क्रोध कैसे टिकेगा!",1),(U(8,2.95),D,"जहाँ दया, वहीं महादेव",1)]
    SH=[(0,"k1",(1.28,1.5),.5,.3),(U(0,1.45),"k2",(1.0,1.14),.5,.35),(U(1,-.12),"k3",(1.0,1.14),.5,.3),(U(2,-.1),"k1",(1.0,1.2),.5,.3),(U(2,2.7),"k4",(1.0,1.12),.5,.3),(U(3,-.1),"k3",(1.35,1.6),.5,.18),(U(4,1.45),"k4",(1.3,1.5),.95,.3),(U(5,-.7),"k5",(1.0,1.2),.5,.45),(U(6,.2),"k5",(1.5,1.7),.55,.62),(U(7,-.35),"k6",(1.0,1.16),.5,.35),(U(8,2.3),"k7",(1.12,1.0),.5,.35)]
    if os.environ.get("LOOK")=="v":                      # 25 Dec: the look the owner approved
        SH=[(0,"v1",(1.12,1.36),.52,.34),(U(0,1.45),"v2",(1.0,1.16),.55,.4),(U(1,-.12),"v3",(1.0,1.2),.48,.22),(U(2,-.1),"v1",(1.0,1.26),.52,.34),(U(2,2.7),"v4",(1.0,1.14),.5,.42),(U(3,-.1),"v3",(1.42,1.7),.47,.27),(U(4,1.45),"v4",(1.3,1.5),.78,.45),(U(5,-.7),"v5",(1.0,1.16),.55,.45),(U(6,.2),"v5b",(1.0,1.2),.5,.45),(U(7,-.35),"v6",(1.0,1.18),.52,.42),(U(8,2.3),"v7",(1.1,1.0),.5,.4)]
        CAP=[(*c,1600) if c[0]>=U(8,2.9) or c[2].startswith("वहाँ मेरा") else (*c,1420) if c[2].startswith(("एक चूहे","ठंड से")) else c for c in CAP]
    add(sfx.thunder(),.0,.75); add(boom(),.05,.6); add(sfx.thunder(),U(2,-.1),.65); add(boom(),U(2),.6); add(boom(),U(3),.4); w=sfx.wind(12)
    for k in range(2): add(w*np.linspace(1,1-.0*k,len(w))[:,None]*(np.arange(len(w))<max(1,(U(5,-.7)-k*11)*SR))[:,None] if U(5,-.7)>k*11 else w[:1],k*11,.22)
    t=.3
    while t<U(5,-.8): add(tone(65.4,1.2,3.2,(1,.5,.35,.2)),t,.16); add(tone(98 if int(t/.9)%4==3 else 65.4,.7,5,(1,.5,.3)),t+.45,.09); t+=.62
    add(sfx.bell(5,f=392),U(5,-.7),.28); t=U(5,-.7)
    for f,d in ((523.3,.8),(587.3,.5),(659.3,1.2),(784,.8),(659.3,.7),(587.3,.7),(523.3,1.4),(659.3,.7),(784,.9),(880,1.4),(784,1.0),(1046.5,2.2)):
        if t<D-.6: add(flute(f,d*1.35),t,.10); add(tone(f/4,2.2,1.6),t,.05); t+=d
    add(sfx.shimmer(3),U(8,2.2),.3)
    pz=lambda f:tone(f,.3,14,(1,.5,.2))                      # the comic beat: the storm stops, mother has spoken
    for q_,f_ in enumerate((392,311.1,261.6)): add(pz(f_),U(3,.95)+.09*q_,.22)
    for q_ in (0,.16,.42): add(np.sin(2*np.pi*np.cumsum(2600+900*np.sin(np.pi*np.arange(int(.09*SR))/(.09*SR)))/SR)*np.hanning(int(.09*SR)),U(5,-.35)+q_,.10)   # the mouse
    for q_ in range(9): add(pz((523.3,659.3,784,659.3)[q_%4]),U(5,-.6)+q_*.36,.10)
elif NAME=="razai":                                    # 25 Dec, the week's trend: Kanha and Radha quarrel over the quilt, both speak for themselves (owner)
    x=wav("v2/razai-1.wav"); CUT=[(.26,2.09,.12),(2.47,3.02,.1),(3.37,4.42,.12),(5.12,6.89,.14),(7.34,7.95,.16),(8.15,8.86,.12),(9.46,10.34,.1),(10.75,11.3,1.75),(11.71,12.84,.2),(13.51,15.07,.22),(15.78,16.9,.22),(17.05,18.04,.1),(18.94,19.59,.3),(20.31,21.24,.2),(21.92,23.52,.4)]
    A=[]; t=0
    for a,b,g in CUT: t+=g; A.append(t); segs.append((x[int(a*SR):int(b*SR)],t)); t+=b-a
    D=t+1.0; U=lambda k,o=0:A[k]+o; t2,t3,t4,t5,t6=U(3,-.08),U(4,-.1),U(7,-.3),U(12,-.18),U(14,-.2)
    CAP=[(0,U(0,.62),"कान्हा!",0),(U(0,.62),U(1,-.03),"मेरी रज़ाई वापस करो!",0),(U(1),U(2,-.03),"रज़ाई?",1),(U(2),t2,"कौन सी रज़ाई?",1),(U(3),U(3,.52),"यही!",0),(U(3,.52),t3,"जो तुमने ओढ़ रखी है!",0),(U(4),U(5,-.03),"ठंड लगी है?",1),(U(5),t4-1.27,"तो पकड़ो मुझे!",1),(U(7),U(8,-.03),"अरे...",1),(U(8),U(9,-.05),"रो मत, राधे",1),(U(9),U(10,-.05),"तो मेरी रज़ाई दो",0),(U(10),U(11,-.02),"आधी तुम्हारी,",1),(U(11),t5,"आधी मेरी!",1),(U(12),U(13,-.03),"ठीक है...",0),(U(13),t6,"पर बस आज!",0),(U(14),D,"कल तो पूरी मेरी!",1)]
    KB={"kanha":(0,.08,.62,.7)}; RB={"radha":(.45,.12,1,.72)}
    SH=[(0,"1a",(1.0,1.05),.75,.42,.05,1.0,RB),(U(1,-.06),"1b",(1.06,1.14),.15,.4,1.1,1.0,{"kanha":(0,.05,.9,.7)}),(t2,"2",(1.04,1.04),.55,.42,.1,1.0,{"radha":(0,.15,.45,.62,1.5)}),(t3,"3",(1.0,1.0),.4,.45,.1,1.0,KB),(t4-1.25,"4b",(1.0,1.06),.6,.4,.75,1.0),(t4,"4a",(1.0,1.06),.35,.4,.3,1.0,KB),(U(9,-.1),"4b",(1.1,1.16),.6,.3,2.4,.4,{"radha":(.2,.1,1,.75)}),(U(10,-.1),"4c",(1.0,1.05),.3,.4,.35,.72,{"kanha":(0,.05,.85,.7)}),(t5,"5",(1.0,1.1),.5,.4,.1,1.0,{"radha":(.45,.15,1,.75,.5,.8)}),(t6,"6",(1.0,1.12),.5,.35,.2,1.0,{"kanha":(0,0,1,.75)})]
    def slide(f0,f1,s,g=6): u=np.arange(int(s*SR))/SR; f=f0*(f1/f0)**(u/s)*(1+.03*np.sin(2*np.pi*g*u)); ph=2*np.pi*np.cumsum(f)/SR; return (np.sin(ph)+.35*np.sin(2*ph)+.15*np.sin(3*ph))*np.minimum(1,u/.02)*np.minimum(1,(s-u)/.05)      # toy trumpet
    t=.0; k=0; mel=[784,659.3,784,880,784,659.3,587.3,659.3]
    while t<t4-1.3: add(tone(mel[k%8],.35,11,(1,.35,.12)),t,.13); add(tone(98 if k%4<2 else 130.8,.3,13,(1,.5)),t,.19) if k%2==0 else add(crack()*.5,t,.10); t+=.2; k+=1
    t=t3+.5
    while t<t4-1.3: add(pop(),t,.2); t+=.265
    for q in (t2,t3): add(whoosh(.45),q-.15,.4)
    add(slide(660,250,.6,5),t4-1.3,.12); t=t4+.5; k=0
    while t<t5-.3: add(tone((392,329.6,293.7,329.6)[k%4],1.1,3,(1,.35)),t,.12); t+=.55; k+=1
    t=t5; k=0
    while t<D-.9: add(tone((98,146.8,130.8,146.8)[k//4%4],.7,5,(1,.5,.2)),t,.2); add(tone(82 if k%2==0 else 164,.22,16,(1,.4)),t,.22); add(crack()*.4,t+.17,.08); add(tone((784,987.8,1174.7,987.8)[k%4],.6,7,(1,.3)),t,.07); t+=.34; k+=1
    t=t5
    for f,d in ((587.3,.34),(659.3,.34),(784,.68),(880,.34),(784,.34),(987.8,1.02),(880,.34),(784,.34),(987.8,.9)):
        if t<D-.4: add(flute(f,d*1.5),t,.24); add(tone(f/4,1.4,3),t,.12)
        t+=d
    add(sfx.shimmer(3),t5,.35); add(whoosh(.4),t5-.15,.3); add(pop(),t6+.05,.4); add(tone(1568,.9,6,(1,.3)),D-.85,.24)
elif NAME=="baat":                                   # father and daughter speak for themselves, no narrator
    x=wav("baat-1.wav"); CUT=[(0,.76,.3),(1.32,2.3,.2),(2.7,3.25,.45),(3.6,6.38,.25),(6.9,7.24,2.4),(8.04,9.68,.45),(10.25,11.05,.5),(11.72,12.3,4.1),(13.14,14.42,.35),(14.98,15.61,.4),(16.2,16.7,.4),(17.23,19.83,.25),(20.4,21.68,.55),(22.18,23.4,.35),(24.35,26.45,.7)]
    A=[]; t=0
    for a,b,g in CUT: t+=g; A.append(t); segs.append((x[int(a*SR):int(b*SR)],t)); t+=b-a
    D=t+2.4; U=lambda k,o=0:A[k]+o; E=lambda k:A[k]+CUT[k][1]-CUT[k][0]
    CAP=[(0,U(2,-.1),"पापा का सबसे प्यारा झूठ",1,250),(U(0),U(1,-.05),"ले बेटा...",0),(U(1),U(2,-.1),"रोटी तू खा ले",0),(U(2),U(3,-.05),"मैं?",0),(U(3),E(3)+.25,"मैं तो काम पर पेट भर के खा आया!",1),(E(3)+.5,U(4,-.15),"उसी रात...",0),(U(4),U(5,-.05),"चलो...",0),(U(5),U(6,-.1),"बेटी के नए जूते तो आ गए",1),(U(6),E(6)+.4,"भूख का क्या है",0),(U(7,-1.75),U(7,-.1),"20 साल बाद",1),
         (U(7),U(8,-.05),"पापा...",0),(U(8),U(9,-.1),"आज ये रोटी आप खाओ",0),(U(9),U(10,-.1),"और तू, बेटा?",0),(U(10),U(11,-.05),"मैं?",0),(U(11),U(12,-.1),"मैं तो काम पर पेट भर के खा आई!",1),(U(12),U(13,-.05),"झूठी!",0),(U(13),U(14,-.15),"ये झूठ तो मेरा है",0),(U(14),E(14)+.3,"सीखा भी तो आपसे ही है, पापा",1),(E(14)+.3,D,"पापा के लिए कमेंट में एक दिल",0)]
    SH=[(0,"p2",(1.25,1.38),.3,.42),(U(2,-.15),"p2",(1.95,2.1),.24,.29),(E(3)+.45,"p3",(1.0,1.25),.45,.4),(U(4,-.2),"p4",(1.35,1.5),.55,.52),(U(5,.9),"p5",(1.45,1.6),.1,.72),(U(6,-.15),"p4",(2.0,2.15),.6,.56),(E(6)+.5,"p6",(1.05,1.2),.5,.4),(U(7,-1.8),"p7",(1.0,1.1),.5,.4),(U(7,-.15),"p8",(1.25,1.32),.6,.45),(U(9,-.15),"p8",(2.0,2.1),.13,.36),(U(10,-.15),"p8",(2.0,2.15),.99,.42),(U(12,-.2),"p9",(1.75,1.85),.18,.28),(U(14,-.25),"p9",(1.7,1.8),.8,.33),(E(14)+.3,"p9",(1.2,1.0),.5,.4)]
    A1=[220,329.6,261.6,392,349.2,329.6,293.7,246.9]; C1=[261.6,392,329.6,523.3,440,392,349.2,392]; t=.0; k=0; turn=U(10)
    while t<D-1.2:
        s=A1 if t<turn else C1; add(tone(s[k%8],3.2,1.5,(1,.35,.15),.008),t,.075)
        if k%4==0: add(tone(s[k%8]/2,4.2,1.1,(1,.3),.01),t,.07)
        t+=.86 if t<turn else .7; k+=1
    add(sfx.wind(7),E(3)+.4,.10); add(sfx.shimmer(3),U(7,-1.8),.25); add(sfx.shimmer(3),U(14,.2),.25); add(boom(1.6,46),U(2),.2)
elif NAME=="dimaag":                                 # the brain and the finger quarrel; b3, b4 = inside the joint
    x=wav("dimaag-1.wav"); CUT=[(.24,.6,.55),(.96,2.44,.15),(2.93,3.64,.25),(3.87,5.52,.12),(6.13,7.15,.3),(7.73,9.98,.25),(9.98,12.78,0),(12.78,13.96,.1),(14.54,15.32,.4),(15.63,16.52,.15),(17.04,18.08,.35),(18.08,19.8,0),(20.3,21.3,.35),(21.75,24.75,.3)]
    A=[]; t=0
    for a,b,g in CUT: t+=g; A.append(t); segs.append((x[int(a*SR):int(b*SR)],t)); t+=b-a
    D=t+1.0; U=lambda k,o=0:A[k]+o; CH=U(7,.66)
    CAP=[(0,U(0),"चट!",1),(U(0),U(1),"अरे!",1),(U(1),U(2,-.05),"ये चट की आवाज़ किसने की?",0),(U(2),U(3),"मैंने!",1),(U(3),U(4,-.05),"पर हड्डी नहीं टूटी, दिमाग जी!",0),(U(4),U(5,-.05),"तो फिर आवाज़ आई कहाँ से?",0),(U(5),U(6),"मेरे जोड़ में चिकना पानी भरा है",0),(U(6),U(6,1.35),"मुझे खींचो, तो उसमें",0),(U(6,1.35),U(7),"गैस का बुलबुला बन जाता है",1),(CH-.1,U(8,-.05),"चट!",1),(U(8),U(10,-.05),"तो फिर से बजा के दिखा!",0),(U(10),U(11),"अभी नहीं!",0),(U(11),U(12,-.05),"करीब 20 मिनट लगेंगे",1),(U(12),U(13,-.05),"20 मिनट?",1),(U(13),U(13,.6),"दोस्तो!",0),(U(13,.6),U(13,1.85),"तुम्हारी कौन सी उँगली",0),(U(13,1.85),D,"सबसे ज़ोर से बजती है?",1)]
    CAP=[(*c,1490) for c in CAP]
    SH=[(0,"c1",(1.35,1.2),.5,.25),(U(2,-.12),"c2",(1.05,1.18),.5,.25),(U(4,-.12),"c3",(1.1,1.2),.5,.25),(U(5,-.1),"c2",(1.25,1.32),.5,.25),(U(5,.95),"b3",(1.0,1.2),.5,.5),(U(6,1.3),"b4",(1.0,1.25),.5,.5),(U(8,-.2),"c3",(1.25,1.35),.5,.25),(U(10,-.15),"c2",(1.1,1.25),.5,.25),(U(12,-.15),"c1",(1.3,1.45),.5,.25),(U(13,-.12),"c4",(1.12,1.26),.5,.3)]
    add(crack(),.02,.95); add(boom(.9),.02,.35); add(crack(),CH,.85); add(pop(),U(6,1.5),.8); add(sfx.shimmer(2),U(6,1.4),.18); add(whoosh(.8),U(5,.6),.45); add(crack(),D-.75,.7)
    for s in SH[1:]: add(whoosh(.3),s[0]-.13,.13)
    t=0; k=0; N=[130.8,164.8,196,164.8,146.8,174.6,220,174.6]
    while t<D-.4: add(tone(N[k%8],.28,13,(1,.5,.2)),t,.12); (k%2) and add(crack()*.4,t,.09); (k%4==2) and add(tone(N[k%8]*4,.2,18,(1,.3)),t,.05); t+=.235; k+=1
elif NAME=="ungli":
    CUTS=[[(0,.98),(1.36,2.32),(2.8,3.55),(3.9,4.8)],[(0,2.05)],[(0,3.0),(3.33,3.74),(4.08,4.83)],[(0,6.45)],[(0,1.64),(1.98,4.24)],[(0,.9),(1.26,2.42),(2.64,4.05)],[(0,3.35)]]; A=[]; t=.05
    for i,c in enumerate(CUTS):
        x=wav(f"v-k-shubh-{i}.wav"); row=[]
        for j,(a,b) in enumerate(c):
            t+=(.42 if (i,j)==(0,1) else .16) if j else (.0 if i==0 else .2); row.append(t); segs.append((x[int(a*SR):int(b*SR)],t)); t+=b-a
        A.append(row)
    D=t+.9; U=lambda i,j=0,o=0:A[i][j]+o; ck=U(0,1,-.27); bub=U(3,0,5.3)
    CAP=[(0,ck,"उँगली चटकाई...",0),(ck,U(0,2,-.05),"चट! ये आवाज़ आई",1),(U(0,2),U(1,0,-.05),"पर ये हड्डी की नहीं है!",1),(U(1),U(2,0,-.05),"चलो, उँगली के अंदर",0),(U(2),U(2,0,1.45),"यहाँ दो हड्डियाँ मिलती हैं",0),(U(2,0,1.45),U(2,1),"बीच में भरा होता है",0),(U(2,1),U(3,0,-.05),"एक चिकना पानी",1),
         (U(3),U(3,0,1.7),"उँगली खिंचती है",0),(U(3,0,1.7),U(3,0,3.2),"हड्डियाँ थोड़ी दूर होती हैं",0),(U(3,0,3.2),U(3,0,4.7),"और पानी में अचानक...",0),(U(3,0,4.7),U(4,0,-.05),"गैस का बुलबुला!",1),(U(4),U(4,1),"MRI में देखा गया",0),(U(4,1),U(5,0,-.05),"आवाज़ ठीक उसी पल आती है",1),(U(5),U(5,2),"इसीलिए तुरंत दोबारा नहीं चटकती",0),(U(5,2),U(6,0,-.05),"करीब 20 मिनट लग सकते हैं",1),(U(6),U(6,0,2.6),"तुम्हारी कौन सी उँगली?",1),(U(6,0,2.6),D,"कमेंट में बताओ",0)]
    SH=[(0,"b1",(1.0,1.1),.5,.45),(ck,"b1",(1.5,1.6),.5,.45),(U(0,2,-.1),"b2",(1.0,1.12),.5,.4),(U(1,0,.6),"b2",(1.3,2.7),.45,.3),(U(2,0,-.05),"b3",(1.0,1.15),.5,.5),(U(2,1,-.05),"b3",(1.55,1.75),.5,.5),(U(3,0,-.05),"b3",(1.15,1.0),.5,.5),(bub-.35,"b4",(1.0,1.18),.5,.5),(U(4,0,-.05),"b5",(1.0,1.12),.5,.4),(U(4,1,-.05),"b4",(1.45,1.6),.5,.5),(U(5,0,-.05),"b1",(1.05,1.15),.5,.45),(U(5,2,-.05),"b2",(1.12,1.2),.5,.4),(U(6,0,-.05),"b1",(1.25,1.0),.5,.45)]
    add(crack(),ck,1.5); add(boom(1.),ck,.3); add(whoosh(.9),U(1,0,.6),.5); add(pop(),bub-.3,.8); add(crack(),bub-.3,.5); add(sfx.shimmer(2),bub-.2,.15); add(crack(),U(4,1,.05),1.1); add(crack(),U(6,0,2.3),.8)
    for s in SH[2:]: add(whoosh(.35),s[0]-.15,.12)
    t=0; k=0; N=[110,110,130.8,98]
    while t<D-.4:
        f=N[(k//8)%4]; add(tone(f,.5,7,(1,.4,.2)),t,.10); 
        if k%2: add(tone(f*(4 if k%4==1 else 6),.4,11,(1,.2)),t,.045)
        t+=.27; k+=1
else:
    D=12.6; t2,t3,t4=2.9,5.3,8.2
    CAP=[(0.0,1.45,"सर्दी में खिंचा-तानी!",0),(1.45,t2,"कान्हा! रज़ाई छोड़ो!",1),(t2,t3,"पकड़ सको तो पकड़ लो!",1),(t3,t3+1.4,"राधा रूठ गईं...",0),(t3+1.4,t4,"अब क्या करें कान्हा?",0),(t4,t4+2.1,"चलो, आधी-आधी!",1),(t4+2.1,D,"कमेंट में लिखो: राधे राधे",0)]
    SH=[(0,"g1",(1.0,1.12),.5,.4),(1.45,"g1",(1.3,1.36),.5,.36),(t2,"g2",(1.0,1.18),.5,.4),(t3,"g3",(1.0,1.1),.5,.4),(t3+1.4,"g3",(1.3,1.42),.5,.35),(t4,"g4",(1.22,1.0),.5,.4)]
    G=[392,440,493.9,587.3,659.3,784]; t=0; k=0
    mel=[(784,.24),(659.3,.24),(784,.24),(880,.48),(784,.24),(659.3,.24),(587.3,.48),(659.3,.24),(784,.24)]
    while t<t3-.1: f,d=mel[k%len(mel)]; add(flute(f,d*1.5),t,.22); add(tone(f/2,.3,12,(1,.4)),t,.10); t+=d; k+=1
    t=0
    while t<t3-.1: add(tone(98,.3,14,(1,.5)),t,.22); add(crack()*.5,t+.24,.12); t+=.48
    t=t3+.1
    for f in (587.3,523.3,493.9,440): add(flute(f,.95),t,.18); t+=.62
    add(sfx.wind(3),t3,.12); t=t4
    for f,d in ((587.3,.4),(659.3,.4),(784,.8),(880,.4),(784,.4),(987.8,1.2),(784,1.4)): add(flute(f,d*1.5),t,.2); add(tone(f/4,2,2),t,.12); t+=d
    add(whoosh(.5),1.4,.3); add(whoosh(.7),t2-.1,.5); add(sfx.shimmer(3),t4,.35); add(sfx.bell(4,f=784),t4,.12)
D=round(D*FPS)/FPS; n=int(D*SR); T=[max(0,round(s[0]*FPS)/FPS) for s in SH]+[D]; assert all(b-a>.3 for a,b in zip(T,T[1:])),T; print("seconds",round(D,2),[round(t,1) for t in T])
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
def text(t,y,size,fill):
    im=Image.new("RGBA",(1080,1920)); f=ImageFont.truetype(F,size,layout_engine=ImageFont.Layout.RAQM); d=ImageDraw.Draw(im)
    while d.textlength(t,font=f)>940: size-=3; f=ImageFont.truetype(F,size,layout_engine=ImageFont.Layout.RAQM)
    X=540-d.textlength(t,font=f)/2; ImageDraw.Draw(im).text((X,y+6),t,font=f,fill=(0,0,0,220),stroke_width=16,stroke_fill=(0,0,0,220)); im=im.filter(ImageFilter.GaussianBlur(12)); ImageDraw.Draw(im).text((X,y),t,font=f,fill=fill,stroke_width=7,stroke_fill=(20,10,5,255)); return im
layers=[]
for i,(a,b,c,g,*y) in enumerate(CAP): text(c,y[0] if y else 1350,116 if g else 100,(255,214,90,255) if g else (255,255,255,255)).save(f"c{i}.png"); layers.append((f"c{i}.png",a,min(b,D)))
SAY={"razai":["कान्हा मेरी रज़ाई वापस करो","रज़ाई","कौन सी रज़ाई","यही जो तुमने ओढ़ रखी है","ठंड लगी है","तो पकड़ो मुझे","हा हा","अरे","रो मत राधे","तो मेरी रज़ाई दो","आधी तुम्हारी","आधी मेरी","ठीक है","पर बस आज","कल तो पूरी मेरी"],"dimaag":["अरे","ये चट की आवाज़ किसने की","मैंने","पर हड्डी नहीं टूटी दिमाग जी","तो फिर आवाज़ आई कहाँ से","मेरे जोड़ में एक चिकना पानी भरा है","मुझे खींचो तो उसमें गैस का बुलबुला बन जाता है","और चट","अच्छा","तो फिर से बजा के दिखा","अभी नहीं","अब करीब बीस मिनट लगेंगे","बीस मिनट","दोस्तो तुम्हारी कौन सी उँगली सबसे ज़ोर से बजती है"],"krodh":["मेरा त्रिशूल किसने उठाया","पहले आवाज़ नीची कीजिए स्वामी","देवी मेरे त्रिशूल को हाथ लगाने का साहस किसका हुआ","आपके बेटे का","और डाँटने से पहले ज़रा पीछे तो देखिए","एक चूहे को","ठंड से बचाने के लिए","जहाँ इतनी दया हो","वहाँ मेरा क्रोध कैसे टिकेगा"],"baat":["ले बेटा","रोटी तू खा ले","मैं","अरे मैं तो काम पर पेट भर के खा आया","चलो","बेटी के नए जूते तो आ गए","भूख का क्या है","पापा","आज ये रोटी आप खाओ","और तू बेटा","मैं","अरे मैं तो काम पर पेट भर के खा आई","झूठी","ये झूठ तो मेरा है","सीखा भी तो आपसे ही है पापा"]}
WHO={}; TALK=talk.F; TALKERS={"razai":{"radha":[0,3,9,12,13],"kanha":[1,2,4,5,6,7,8,10,11,14]},"dimaag":{"dimaag":[0,1,4,8,9,12,13],"ungli":[2,3,5,6,7,10,11]},"krodh":{"shiv":[0,2,5,6,7,8],"parvati":[1,3,4]},"baat":{"papa":[0,1,2,3,4,5,6,9,12,13],"beti":[7,8,10,11,14]}}
def shot(i):
    if os.environ.get('ONLY') and str(i) not in os.environ['ONLY'].split(): return      # keep the other shots of the last run
    _,p,(z0,z1),cx,cy,*real=SH[i]; fr=round(T[i+1]*FPS)-round(T[i]*FPS); clip=f"clips/{p}.mp4"; live=TALK.get(p) if WHO or NAME in("kanha","razai") else None
    if os.path.exists(clip) and max(z0,z1)<1.25: L=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',clip])); src=["-i",clip]; pre=f"setpts=PTS*{max(1,fr/FPS/L)+.02},minterpolate=fps=30:mi_mode=blend,"; d=1
    else: src=["-i",f"{P}/{p}.jpg"]; pre=""; d=fr
    if live: f0=round(T[i]*FPS); talk.render(f"{P}/{p}.jpg",live,{k:v[:,f0:f0+fr] for k,v in WHO.items()},fr,f"a{i}.mp4",t0=f0/FPS,seed=40+i); src=["-i",f"a{i}.mp4"]; pre=""; d=1
    if real:                                             # a real clip: from second q0, at speed sp; who speaks in it: {name: part of the picture where the face stays}
        import lips; q0,sp,*who=real; live=None; L=fr/FPS*sp
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{q0:.3f}","-t",f"{L+.12:.3f}","-i",f"clips/{p}.mp4","-vf",f"setpts=(PTS-STARTPTS)/{sp},tpad=stop_mode=clone:stop_duration=1,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=1108:1920:flags=lanczos,crop=1080:1920,unsharp=5:5:.6,setsar=1","-frames:v",str(fr),"-an","-c:v","libx264","-crf","13","-preset","veryfast","-pix_fmt","yuv420p",f"q{i}.mp4"],check=True); cur=f"q{i}.mp4"; f0=round(T[i]*FPS)
        for k,(w_,box) in enumerate((who[0] if who else {}).items()): lips.say(cur,f"q{i}_{k}.mp4",box[:4],WHO[w_][0][f0:f0+fr]*(box[4] if len(box)>4 else 1),keep=box[5] if len(box)>5 else 0); cur=f"q{i}_{k}.mp4"
        src=["-i",cur]; pre=""; d=1
    sh=f"+18*sin(on*2.3)*exp(-on/7)" if (NAME=="krodh" and i in(0,3,5)) or (NAME=="ungli" and i in(1,7,9)) else ""
    subprocess.run(["ffmpeg","-v","error","-y",*src,"-vf",pre+f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,zoompan=z='{z0}+({z1}-{z0})*on/{fr}':x='(iw-iw/zoom)*{cx}{sh}':y='(ih-ih/zoom)*{cy}':d={d}:s=1080x1920:fps=30,unsharp=5:5:.45,setsar=1","-frames:v",str(fr),"-an","-c:v","libx264","-crf","16","-preset","veryfast","-pix_fmt","yuv420p",f"s{i}.mp4"],check=True)
if NAME in TALKERS:
    nf=round(D*FPS)+2
    for who,idx in TALKERS[NAME].items():
        v=np.zeros(n+SR)
        for k_ in idx: s_,t_=segs[k_]; i_=int(t_*SR); v[i_:i_+len(s_)]+=s_[:max(0,len(v)-i_)]
        WHO[who]=talk.visemes(v,SR,nf,[(segs[k_][1],segs[k_][1]+len(segs[k_][0])/SR,SAY[NAME][k_]) for k_ in idx])
with ThreadPoolExecutor(4) as p: list(p.map(shot,range(len(SH))))
fx=np.zeros((n,2)); vo=np.zeros(n)
for s,t,g in fxs: s=np.stack([s,s],1) if s.ndim==1 else s; i=int(max(0,t)*SR); s=s[:max(0,n-i)]; fx[i:i+len(s)]+=s*g
k=int(.008*SR)
for s,t in segs: s=s.copy(); s[:k]*=np.linspace(0,1,k); s[-k:]*=np.linspace(1,0,k); i=int(t*SR); s=s[:max(0,n-i)]; vo[i:i+len(s)]+=s
if segs: vo=vo/(np.sqrt(np.mean(vo[np.abs(vo)>.02]**2))+1e-9)*.14
sm=np.convolve(np.abs(vo),np.ones(4800)/4800,"same"); m=fx*(1-.5*np.clip(sm/.05,0,1))[:,None]+vo[:,None]; m=np.tanh(m*1.4)/1.4; q=int(.5*SR); m[-q:]*=np.linspace(1,0,q)[:,None]; sf.write("mix.wav",m,SR)
open("l.txt","w").write("".join(f"file 's{i}.mp4'\n" for i in range(len(SH)))); subprocess.run("ffmpeg -v error -y -f concat -safe 0 -i l.txt -c copy v.mp4",shell=True,check=True)
cmd=["ffmpeg","-v","error","-y","-i","v.mp4","-i","mix.wav"]; fc=[]; cur="0:v"
for i,(f,a,b) in enumerate(layers): cmd+=["-i",f]; fc.append(f"[{cur}][{i+2}:v]overlay=enable='between(t,{a:.3f},{b-.001:.3f})'[o{i}]"); cur=f"o{i}"
fc.append("[1:a]acompressor=threshold=0.35:ratio=6:attack=0.3:release=60,lowpass=f=13000,loudnorm=I=-15:TP=-2.5:LRA=11,aresample=192000,alimiter=limit=0.66:level=false:attack=1:release=40,aresample=48000[a]"); cmd+=["-filter_complex",";".join(fc),"-map",f"[{cur}]","-map","[a]","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",f"{D:.3f}",OUT]; subprocess.run(cmd,check=True)
