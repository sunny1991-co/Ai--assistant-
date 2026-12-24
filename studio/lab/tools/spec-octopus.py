V=[f"v-q-simran-{i}.wav" for i in range(4)]; WORK="wq"; CAPY=1240; TEMPO=1.04; PAD={0:.3,1:3.0,3:.6}; SEED=11
CAP=[["इस जीव के एक नहीं","*तीन दिल होते हैं!","और खून...","*नीला!"],["*कौन है ये?","","","",""],["","","दो दिल गलफड़ों के लिए","*तीसरा पूरे शरीर के लिए"],["*अब असली एग्ज़ाम वाला सवाल","इसके नीले खून में","*कौन सी धातु होती है?","","कमेंट में लिखिए!"]]
SAY=[["इस जीव के एक नहीं","तीन दिल होते हैं","और खून","नीला"],["कौन है ये","डॉल्फ़िन","कछुआ","ऑक्टोपस","या मगरमच्छ"],["सही जवाब है","ऑक्टोपस","दो दिल गलफड़ों के लिए","और तीसरा पूरे शरीर के लिए"],["अब असली एग्ज़ाम वाला सवाल","इसके नीले खून में","कौन सी धातु होती है","लोहा या तांबा","कमेंट में लिखिए"]]
SHOTS=[(0,0,"c-sea-0.mp4",0,.5,.10),(0,1,"c-ocean-0.mp4",0,.5,.12),(0,2,"c-blue-1.mp4",4,.5,.10),(1,0,"c-ocean-0.mp4",4,.4,.08),(1,1,"c-dolphin-0.mp4",1,.60,.05),(1,2,"c-turtle-1.mp4",3,.62,.05),(1,3,"c-gills-2.mp4",.5,.45,.05),(1,4,"c-croc-3.mp4",0,.85,.05),(1,4,"c-sea-0.mp4",4,.5,.15,.67),
       (2,0,"c-gills-1.mp4",.4,.32,.05),(2,2,"c-gills-4.mp4",.5,.62,.05),(2,3,"c-octo2-3.mp4",.5,.5,.08),(3,0,"c-blue-2.mp4",4.4,.5,.05),(3,3,"c-blue-1.mp4",12,.5,.10)]
def CARDS(c):
    import math,subprocess
    from PIL import ImageFont
    LF=[x for x in subprocess.check_output(["fc-list",":","file"],text=True).replace(": ","").split("\n") if x.endswith(("DejaVuSans-Bold.ttf","NotoSans-Bold.ttf","LiberationSans-Bold.ttf"))][0]; lat=lambda s:ImageFont.truetype(LF,s)
    I,D_,F,L,W,T,P=c["Image"],c["ImageDraw"],c["ImageFilter"],c["layers"],c["W"],c["T"],c["P"]; k=[0]
    def put(im,a,b): k[0]+=1; p=f"{W}/x{k[0]}.png"; im.save(p); L.append((p,a,b))
    def heart(im,cx,cy,s,col):
        pts=[(cx+s*16*math.sin(t)**3/16,cy-s*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16) for t in [i*math.pi/90 for i in range(180)]]
        g=c["blank"](); D_.Draw(g).polygon(pts,fill=(*col,255)); im.alpha_composite(g.filter(F.GaussianBlur(36))); im.alpha_composite(g); d=D_.Draw(im); d.line(pts+pts[:1],fill=(255,255,255,255),width=8); d.ellipse((cx-s*.62,cy-s*.55,cx-s*.30,cy-s*.23),fill=(255,255,255,190))
    RED,BLUE=(240,40,70),(30,110,255)
    def hearts(a,b,spec):
        t=a; i=0
        while t<b-.05:
            e=min(b,t+(.16 if i%2==0 else .34)); im=c["blank"]()
            for cx,cy,s,col in spec: heart(im,cx,cy,s*(1.13 if i%2==0 else 1),col)
            put(im,t,e); t=e; i+=1
    three=lambda col:[(540,560,170,col),(270,860,150,col),(810,860,150,col)]
    a0=P[0][1][0]; hearts(0,a0,[(540,700,190,RED)]); hearts(a0,P[0][2][0],three(RED)); hearts(P[0][2][0],P[0][3][0],three(RED)); hearts(P[0][3][0],T[1],three(BLUE))
    O=["डॉल्फ़िन","कछुआ","ऑक्टोपस","मगरमच्छ"]
    def opts(n,right=None):
        im=c["blank"](); d=D_.Draw(im); f=c["font"](66); fb=lat(56)
        for i in range(n):
            x=60+(i%2)*450; y=1200+(i//2)*170; on=right==i; d.rounded_rectangle((x,y,x+430,y+145),30,fill=(24,170,80,255) if on else (14,18,52,235) if right is None else (14,18,52,150),outline=(255,255,255,255) if on or right is None else (255,255,255,120),width=6)
            d.ellipse((x+18,y+33,x+98,y+113),fill=(255,222,60,255)); d.text((x+58,y+73),"ABCD"[i],font=fb,anchor="mm",fill=(14,18,52,255)); d.text((x+118,y+80),O[i],font=f,anchor="lm",fill=(255,255,255,255) if on or right is None else (255,255,255,130))
        return im
    end=T[2]
    for i in range(1,5): put(opts(i),P[1][i][0],P[1][i+1][0] if i<4 else end)
    im=c["blank"](); c["text"](im,"3 दिल + नीला खून = ?",330,104,c["GOLD"],cx=540); put(im,P[1][1][0],end)
    for i in range(3):
        a=end-3+i; im=c["blank"](); d=D_.Draw(im); d.ellipse((370,600,710,940),fill=(14,18,52,215),outline=(255,222,60,255),width=18); f=lat(210); t=str(3-i); d.text((540,770),t,font=f,anchor="mm",fill=(255,255,255,255)); put(im,a,a+1)
    put(opts(4,2),T[2],P[2][2][0])
    for q,(t,s) in enumerate((("सही जवाब...",110),("ऑक्टोपस!",170))): im=c["blank"](); c["text"](im,t,930 if q else 980,s,c["GOLD"] if q else c["WHITE"],cx=540); put(im,P[2][q][0],P[2][q+1][0])
    hearts(P[2][2][0],P[2][3][0],[(330,430,130,BLUE),(750,430,130,BLUE)]); hearts(P[2][3][0],T[3],[(540,440,190,BLUE)])
    im=c["blank"](); d=D_.Draw(im); f=c["font"](92); fs=lat(64)
    for i,(t,s,col) in enumerate((("लोहा","Fe",(110,120,135,255)),("तांबा","Cu",(200,104,44,255)))):
        x=70+i*480; d.rounded_rectangle((x,640,x+460,980),44,fill=col,outline=(255,255,255,255),width=8); d.text((x+230-d.textlength(t,font=f)/2,680),t,font=f,fill=(255,255,255,255)); d.text((x+230,900),s,font=fs,anchor="mm",fill=(255,255,255,230))
    put(im,P[3][3][0],T[4])
def SFX(c):
    a,P,T=c["add"],c["P"],c["T"]; a(c["hit"](),0,.9); a(c["hit"](),P[0][1][0],1.0); a(c["hit"](),P[0][3][0],1.0); a(c["sfx"].shimmer(1.5),P[0][3][0],.25)
    for i in range(1,5): a(c["ding"](),P[1][i][0],.22)
    for i in range(6): a(c["tick"](),T[2]-3+i*.5,.5)
    a(c["ding"](),T[2]+.02,.6); a(c["hit"](),P[2][1][0],1.0); a(c["hit"](),P[3][0][0],.9); a(c["ding"](),P[3][3][0],.3)
