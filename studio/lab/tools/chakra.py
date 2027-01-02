"""The wheel of the twelve signs seen from ONE sign: the planet really travels from house to house (own drawing, nothing borrowed).
python chakra.py OUT.mp4 SECONDS LAGNA(0-11) '{"moves":[["शनि",11,0]],"rest":[["गुरु",3]],"title":"3 जून 2027","sub":"शनि: दूसरे से तीसरे भाव में","to":0}'   signs 0=मेष..11=मीन"""
import sys,json,math,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT,SEC,LG,J=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),json.loads(sys.argv[4]); FPS=30; W,H=2560,1440; CX,CY,R1,R2=1660,720,290,640
SG="मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split(); HM=["आप ख़ुद","धन, वाणी","साहस, भाई-बहन","घर, माता","संतान, पढ़ाई","क़र्ज़, होड़","जीवनसाथी","छिपी बातें","भाग्य, यात्रा","काम-काज","आमदनी","ख़र्च, नींद"]
PC={"शनि":(96,112,168),"गुरु":(214,164,84),"मंगल":(205,84,58),"सूर्य":(255,190,70),"शुक्र":(236,226,206),"बुध":(120,190,140),"राहु":(110,96,120),"चंद्र":(226,230,240)}
B="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"; import os
B=os.environ.get("FONTB",B); F=lambda z:ImageFont.truetype(B,z)
ang=lambda s:-math.pi/2-((s-LG)%12)*math.pi/6                         # own sign on top, the houses run to the left as in the sky
def text(d,xy,t,f,c,an="mm",sh=True):
    if sh: d.text((xy[0]+3,xy[1]+4),t,font=f,fill=(0,0,0,170),anchor=an)
    d.text(xy,t,font=f,fill=c,anchor=an)
rng=np.random.default_rng(5); y,x=np.mgrid[0:H,0:W].astype(np.float32); q=np.hypot(x-CX,y-CY)/1500; bg=np.stack([10+22*np.exp(-q*2.2),12+26*np.exp(-q*2.2),34+58*np.exp(-q*2)],-1)
for _ in range(900):
    a,b=rng.integers(0,W),rng.integers(0,H); v=rng.uniform(40,190); bg[b:b+2,a:a+2]+=v*np.array([.9,.92,1])
base=Image.fromarray(bg.clip(0,255).astype(np.uint8)).convert("RGBA"); G=(232,188,96)
def wedge(s,col,al):
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); a=math.degrees(ang(s)); d.pieslice((CX-R2,CY-R2,CX+R2,CY+R2),a-15,a+15,fill=(*col,al)); d.ellipse((CX-R1,CY-R1,CX+R1,CY+R1),fill=(0,0,0,0)); return im
base.alpha_composite(wedge(LG,G,70)); d=ImageDraw.Draw(base)
for r,w in ((R2,5),(R1,4),(R2+16,2)): d.ellipse((CX-r,CY-r,CX+r,CY+r),outline=(*G,255),width=w)
for s in range(12):
    a=ang(s)+math.pi/12; d.line((CX+R1*math.cos(a),CY+R1*math.sin(a),CX+R2*math.cos(a),CY+R2*math.sin(a)),fill=(*G,170),width=3)
    a=ang(s); h=(s-LG)%12; e=R2-58-34*abs(math.cos(a)); text(d,(CX+e*math.cos(a),CY+e*math.sin(a)),SG[s],F(50),(255,240,205,255)); e=R1+38; text(d,(CX+e*math.cos(a),CY+e*math.sin(a)),str(h+1),F(34),(150,165,215,255))
hub=None
for h9 in J.get("hi",[]): base.alpha_composite(wedge((LG+h9-1)%12,(255,206,110),95))
if J.get("hi"):
    d=ImageDraw.Draw(base)
    for h9 in J["hi"]:
        a=ang((LG+h9-1)%12); e=(R1+R2)/2-28; text(d,(CX+e*math.cos(a),CY+e*math.sin(a)+16),str(h9),F(96),(255,232,170,255))
def ball(n):
    z=112; im=np.zeros((z*2,z*2,4),np.float32); yy,xx=np.mgrid[-1:1:z*2j,-1:1:z*2j]; r=np.hypot(xx,yy); c=np.array(PC[n],np.float32); m=r<.46; nz=np.sqrt(np.clip(.46**2-r**2,0,1))/.46; l=np.clip(.25+.95*(nz*.62-xx/.46*.5-yy/.46*.5),.12,1.35)
    band=1+.10*np.sin(yy*46+np.sin(xx*7)) if n in("शनि","गुरु") else 1; im[...,:3]=(c*(l*band)[...,None]); im[...,3]=np.clip((.46-r)*z,0,1); gl=np.exp(-((r-.4)/.24)**2)*.42*(r>=.44); im[...,:3][~m]=c*1.25; im[...,3]=np.maximum(im[...,3],gl)
    I=Image.fromarray(np.concatenate([im[...,:3].clip(0,255),im[...,3:]*255],-1).astype(np.uint8),"RGBA")
    if n=="शनि":
        k=Image.new("RGBA",I.size,(0,0,0,0)); dd=ImageDraw.Draw(k); dd.ellipse((16,z-26,2*z-16,z+26),outline=(222,206,164,235),width=9); k=k.rotate(18,resample=Image.BICUBIC); top=np.array(k); ff=Image.fromarray(top); J2=Image.new("RGBA",I.size,(0,0,0,0)); J2.alpha_composite(ff); J2.alpha_composite(I); half=np.array(ff); hy=np.arange(z*2)[:,None]+(np.arange(z*2)[None]-z)*math.tan(math.radians(18)); half[hy<z]=0; J2.alpha_composite(Image.fromarray(half)); I=J2
    return I
RM=(R1+R2)/2-14
def put(im,n,a,rm=RM):            # on the sides further in, so that the name of the sign stays free
    b=BL[n]; a+=TW.get(n,0); rm-=34*abs(math.cos(a)); X,Y=CX+rm*math.cos(a),CY+rm*math.sin(a); im.alpha_composite(b,(int(X-b.width/2),int(Y-b.height/2))); low=math.sin(ang(END[n]))>.4; up=low or TW.get(n,0)*math.cos(a)<-.09; side=bool(J.get("ray")) and END[n]==J["ray"][0]; text(ImageDraw.Draw(im),(X+88,Y) if side else (X+(28*math.cos(a)*(abs(math.cos(a))>.2) if low else 0),Y+(-70 if up else 68)),n,F(36),(255,255,255,255))
M=J["moves"]; BL={n:ball(n) for n in {m[0] for m in M}|{r[0] for r in J.get("rest",[])}}
END={**{m[0]:m[2] for m in M},**dict(tuple(r) for r in J.get("rest",[]))}   # in the lower houses the planet's name stands above it, away from the sign's name
_e=[(m[0],m[2]) for m in M]+[tuple(r) for r in J.get("rest",[])]; TW={}      # two planets in one house stand side by side
for n,s in _e:
    g9=[x for x,y in _e if y==s]
    if len(g9)>1: TW[n]=(g9.index(n)-(len(g9)-1)/2)*math.radians(13.5)
for n,s in J.get("rest",[]): put(base,n,ang(s))
dd=ImageDraw.Draw(base); text(dd,(330,520),J["title"],F(J.get("tz",104)),(*G,255),"lm")
for k,t in enumerate(J["sub"].split("|")): text(dd,(334,650+k*84),t,F(56),(240,243,255,255),"lm")
to=J.get("to"); hot=np.array(wedge(to,(255,214,120),120)) if to is not None else None; bA=np.array(base.convert("RGB")).astype(np.float32)
NM="पहला दूसरा तीसरा चौथा पाँचवाँ छठा सातवाँ आठवाँ नौवाँ दसवाँ ग्यारहवाँ बारहवाँ".split()
def hubs(a,b):
    q=Image.new("RGBA",(W,H),(0,0,0,0)); e=ImageDraw.Draw(q); text(e,(CX,CY-46),a,F(92 if len(a)<8 else 74),(*G,255)); text(e,(CX,CY+62),b,F(44),(228,233,248,255)); return np.array(q).astype(np.float32)
HA=hubs(SG[LG],"आपकी राशि"); HB=hubs(NM[(to-LG)%12]+" भाव",HM[(to-LG)%12]) if to is not None else None
CLEAR=Image.new("RGBA",(W,H),(0,0,0,0)); DISC=CLEAR.copy(); ImageDraw.Draw(DISC).ellipse((CX-R1+34,CY-150,CX+R1-34,CY+130),fill=(24,26,70,235)); DISC=DISC.filter(ImageFilter.GaussianBlur(16))
def lay(im,h,g): al=h[...,3:]/255.*g; return im*(1-al)+h[...,:3]*al
P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE); N=int(SEC*FPS); es=lambda u:u*u*(3-2*u)
for i in range(N):
    t=i/N; u=es(min(1,max(0,(t-.16)/.5))); im=bA
    if hot is not None:
        g=min(1,max(0,(t-.56)/.12))*(.75+.25*math.sin(i/FPS*4)); al=hot[...,3:]/255.*g; im=im*(1-al)+hot[...,:3]*al
    im=Image.fromarray(im.clip(0,255).astype(np.uint8)).convert("RGBA")
    if J.get("ray"):                                             # the look of a planet: a band of light to the own sign
        g=min(1,max(0,(t-J.get("rt",.55))/.18))
        if g>0:
            q=Image.new("RGBA",(W,H),(0,0,0,0)); e=ImageDraw.Draw(q); a=ang(J["ray"][0]); b=ang(J["ray"][1]); p0=(CX+RM*math.cos(a),CY+RM*math.sin(a)); p1=(CX+(RM+60)*math.cos(b),CY+(RM+60)*math.sin(b)); p1=(p0[0]+(p1[0]-p0[0])*g,p0[1]+(p1[1]-p0[1])*g)
            for w9,al9 in((90,22),(56,38),(24,80),(7,200)): e2=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(e2).line((*p0,*p1),fill=(255,214,120,al9),width=w9); q.alpha_composite(e2)
            im.alpha_composite(q)
    k=min(1,max(0,(t-.5)/.1)) if HB is not None else 0
    for hh9,gg9 in((HA,1-k),(HB,k)):
        if gg9>0: q=hh9.copy(); q[...,3]*=gg9; im.alpha_composite(DISC if J.get("ray") else CLEAR); im.alpha_composite(Image.fromarray(q.clip(0,255).astype(np.uint8),"RGBA"))
    for n,s0,s1 in M:
        dl=((s1-s0+6)%12)-6; put(im,n,ang(s0)-dl*math.pi/6*u)
    z=.75*(1+.07*es(t)); fx,fy=1280+30*es(t),720; A=np.float32([[z,0,960-fx*z],[0,z,540-fy*z]]); P.stdin.write(cv2.warpAffine(np.array(im.convert("RGB")),A,(1920,1080),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE).tobytes())
P.stdin.close(); P.wait(); print("ok",OUT)
