V=[f"v-q-simran-{i}.wav" for i in range(4)]; WORK="wq"; CAPY=1240; TEMPO=1.04; PAD={0:.25,1:3.0,3:.6}; SEED=17; CUT={1:[0,.66,1.49,2.15,2.80]}
CAP=[["ये पक्षी","आगे ही नहीं...","*पीछे की तरफ़ भी","*उड़ सकता है!"],["*कौन है ये?","","","",""],["","","इसका दिल, 1 मिनट में","*1200 बार तक धड़के!"],["*अब आपकी बारी!","दुनिया का","*सबसे बड़ा पक्षी?","","कमेंट में लिखिए!"]]
SAY=[["ये पक्षी","आगे ही नहीं","पीछे की तरफ़ भी","उड़ सकता है"],["कौन है ये","बाज़","तोता","हमिंगबर्ड","या कबूतर"],["सही जवाब है","हमिंगबर्ड","इसका दिल एक मिनट में","बारह सौ बार तक धड़क सकता है"],["अब आपकी बारी","दुनिया का","सबसे बड़ा पक्षी कौन सा है","शुतुरमुर्ग या एमू","कमेंट में लिखिए"]]
SHOTS=[(0,0,"d-pix.mp4",2.5,.5,.10),(1,0,"d-pix.mp4",0,.5,.08),(1,1,"c-hawk-0.mp4",1,.5,.06),(1,2,"c-parrot-0.mp4",1,.5,.06),(1,3,"c-hum-2.mp4",5,.20,.05),(1,4,"c-pigeon-0.mp4",1,.45,.05),(1,4,"d-pix.mp4",0,.5,.20,.75),
       (2,0,"d-pix.mp4",3.4,.5,.0),(2,1,"c-hum-0.mp4",3.4,.5,.08),(2,2,"c-hum-2.mp4",1,.20,.08),(2,3,"c-hum-4.mp4",2,.75,.10),(3,0,"c-clouds-3.mp4",0,.5,.12),(3,2,"c-hawk-1.mp4",.3,.42,.05),(3,3,"c-ostrich-2.mp4",1,.5,.05),(3,3,"c-emu-1.mp4",2,.5,.05,.85),(3,4,"c-ostrich-0.mp4",0,.5,.08)]
def CARDS(c):
    import math,subprocess
    from PIL import ImageFont
    LF=[x for x in subprocess.check_output(["fc-list",":","file"],text=True).replace(": ","").split("\n") if x.endswith(("DejaVuSans-Bold.ttf","NotoSans-Bold.ttf","LiberationSans-Bold.ttf"))][0]; lat=lambda s:ImageFont.truetype(LF,s)
    D_,L,W,T,P=c["ImageDraw"],c["layers"],c["W"],c["T"],c["P"]; k=[0]
    def put(im,a,b): k[0]+=1; p=f"{W}/x{k[0]}.png"; im.save(p); L.append((p,a,b))
    def arrow(d,x,y,left,col,s=1.0):
        q=-1 if left else 1; d.line((x-q*150*s,y,x+q*60*s,y),fill=(12,16,40,255),width=int(74*s)); d.polygon([(x+q*170*s,y),(x+q*40*s,y-104*s),(x+q*40*s,y+104*s)],fill=(12,16,40,255)); d.line((x-q*138*s,y,x+q*60*s,y),fill=col,width=int(50*s)); d.polygon([(x+q*146*s,y),(x+q*50*s,y-78*s),(x+q*50*s,y+78*s)],fill=col)
    im=c["blank"](); c["text"](im,"?",300,330,c["WHITE"],cx=540); put(im,0,T[1])
    t=P[0][1][0]; i=0                               # forward arrow, then the backward one, jumping
    im=c["blank"](); arrow(D_.Draw(im),540,1080,True,(255,255,255,255)); put(im,t,P[0][2][0])
    t=P[0][2][0]
    while t<T[1]-.04:
        e=min(T[1],t+.2); im=c["blank"](); arrow(D_.Draw(im),540+(26 if i%2 else 0),1080,False,(255,222,60,255),1.15); put(im,t,e); t=e; i+=1
    O=["बाज़","तोता","हमिंगबर्ड","कबूतर"]
    def opts(n,right=None):
        im=c["blank"](); d=D_.Draw(im); f=c["font"](66); fb=lat(56)
        for i in range(n):
            x=60+(i%2)*450; y=1200+(i//2)*170; on=right==i; d.rounded_rectangle((x,y,x+430,y+145),30,fill=(24,170,80,255) if on else (14,18,52,235) if right is None else (14,18,52,150),outline=(255,255,255,255) if on or right is None else (255,255,255,120),width=6)
            d.ellipse((x+18,y+33,x+98,y+113),fill=(255,222,60,255)); d.text((x+58,y+73),"ABCD"[i],font=fb,anchor="mm",fill=(14,18,52,255)); d.text((x+118,y+80),O[i],font=f,anchor="lm",fill=(255,255,255,255) if on or right is None else (255,255,255,130))
        return im
    end=T[2]
    for i in range(1,5): put(opts(i),P[1][i][0],P[1][i+1][0] if i<4 else end)
    im=c["blank"](); c["text"](im,"पीछे उड़ने वाला पक्षी?",330,100,c["GOLD"],cx=540); put(im,P[1][1][0],end)
    for i in range(3):
        a=end-3+i; im=c["blank"](); d=D_.Draw(im); d.ellipse((370,600,710,940),fill=(14,18,52,215),outline=(255,222,60,255),width=18); d.text((540,770),str(3-i),font=lat(210),anchor="mm",fill=(255,255,255,255)); put(im,a,a+1)
    put(opts(4,2),T[2],P[2][2][0])
    for q,(t,s) in enumerate((("सही जवाब...",110),("हमिंगबर्ड!",170))): im=c["blank"](); c["text"](im,t,330,s,c["GOLD"] if q else c["WHITE"],cx=540); put(im,P[2][q][0],P[2][q+1][0])
    def heart(im,cx,cy,s):
        pts=[(cx+s*math.sin(t)**3,cy-s*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16) for t in [i*math.pi/90 for i in range(180)]]; d=D_.Draw(im); d.polygon(pts,fill=(240,40,70,255)); d.line(pts+pts[:1],fill=(255,255,255,255),width=8)
    t=P[2][2][0]; i=0
    while t<T[3]-.04: e=min(T[3],t+.1); im=c["blank"](); heart(im,860,420,118 if i%2 else 96); put(im,t,e); t=e; i+=1
    im=c["blank"](); d=D_.Draw(im); f=c["font"](74)
    for i,(t,col) in enumerate((("शुतुरमुर्ग",(176,96,30,255)),("एमू",(40,90,150,255)))):
        x=60+i*490; d.rounded_rectangle((x,1190,x+470,1400),44,fill=col,outline=(255,255,255,255),width=8); d.text((x+235,1300),t,font=f,anchor="mm",fill=(255,255,255,255))
    put(im,P[3][3][0],P[3][4][0])
def SFX(c):
    a,P,T=c["add"],c["P"],c["T"]; a(c["hit"](),0,.9); a(c["tick"](),P[0][1][0],.5); a(c["hit"](),P[0][2][0],1.0); a(c["sfx"].puff(.5),P[0][2][0],.4)
    for i in range(1,5): a(c["ding"](),P[1][i][0],.22)
    for i in range(6): a(c["tick"](),T[2]-3+i*.5,.5)
    a(c["ding"](),T[2]+.02,.6); a(c["hit"](),P[2][1][0],1.0); a(c["sfx"].shimmer(1.5),P[2][1][0],.25)
    t=P[2][2][0]
    while t<T[3]-.3: a(c["hit"](.25),t,.45); t+=.4
    a(c["hit"](),P[3][0][0],.9); a(c["ding"](),P[3][3][0],.3)
