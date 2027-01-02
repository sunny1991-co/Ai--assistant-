"""diag.py KIND SECONDS OUT : top view of a small lift. KIND 1: the wheelchair goes in, cannot turn. KIND 2: the mirror shows the way behind, it reverses out."""
import sys,subprocess,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
K,D,OUT=int(sys.argv[1]),float(sys.argv[2]),sys.argv[3]; FPS=30; N=round(D*FPS); W,H=1080,1920
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM)
ease=lambda x:(lambda t:t*t*(3-2*t))(min(1,max(0,x)))
L,R,T,B=270,810,330,950      # the lift car
def base():
    y=np.linspace(0,1,H)[:,None,None]; im=(np.array([26,34,66])*(1-y)+np.array([10,12,28])*y)*np.ones((H,W,1)); im=Image.fromarray(im.astype(np.uint8)).convert("RGBA"); d=ImageDraw.Draw(im)
    for x in range(0,W,90): d.line((x,B+40,x,H),fill=(34,40,70,255),width=2)
    for yy in range(B+40,H,90): d.line((0,yy,W,yy),fill=(34,40,70,255),width=2)
    g=Image.new("RGBA",(W,H)); ImageDraw.Draw(g).rounded_rectangle((L-40,T-40,R+40,B+40),30,fill=(90,150,255,120)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(50))); d=ImageDraw.Draw(im)
    d.rounded_rectangle((L-30,T-30,R+30,B+22),20,fill=(150,160,180,255)); d.rectangle((L,T,R,B+24),fill=(226,230,238,255))
    for x in range(L,R,108): d.line((x,T,x,B),fill=(205,210,222,255),width=3)
    for yy in range(T,B,104): d.line((L,yy,R,yy),fill=(205,210,222,255),width=3)
    return im
def chair():
    """Wheelchair from above, facing up, 330x400."""
    im=Image.new("RGBA",(440,520),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((48,150,92,430),20,fill=(25,28,38,255)); d.rounded_rectangle((348,150,392,430),20,fill=(25,28,38,255))
    d.rounded_rectangle((100,190,340,410),30,fill=(40,110,235,255)); d.rounded_rectangle((100,392,340,432),18,fill=(22,64,150,255))
    d.rounded_rectangle((130,70,200,250),30,fill=(52,60,90,255)); d.rounded_rectangle((240,70,310,250),30,fill=(52,60,90,255)); d.rounded_rectangle((128,48,202,104),20,fill=(240,240,245,255)); d.rounded_rectangle((238,48,312,104),20,fill=(240,240,245,255))
    d.rounded_rectangle((92,250,348,372),56,fill=(255,170,50,255)); d.rounded_rectangle((78,196,122,330),20,fill=(240,190,150,255)); d.rounded_rectangle((318,196,362,330),20,fill=(240,190,150,255))
    d.ellipse((160,240,280,362),fill=(40,28,24,255)); d.ellipse((204,232,236,262),fill=(240,190,150,255)); return im
CH=chair(); BASE=base()
def put(im,cx,cy,ang,s=1.0):
    c=CH.resize((int(440*s),int(520*s)),Image.LANCZOS).rotate(ang,expand=True,resample=Image.BICUBIC); sh=Image.new("RGBA",c.size,(0,0,0,110)); sh.putalpha(c.split()[3].point(lambda v:v*110//255)); sh=sh.filter(ImageFilter.GaussianBlur(10))
    p=(int(cx-c.width/2),int(cy-c.height/2)); im.alpha_composite(sh,(p[0]+10,p[1]+16)); im.alpha_composite(c,p)
def mirror(im,g):
    d=ImageDraw.Draw(im)
    if g>0:
        l=Image.new("RGBA",(W,H)); ImageDraw.Draw(l).rectangle((L+30,T-34,R-30,T+20),fill=(90,230,255,int(230*g))); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(26))); d=ImageDraw.Draw(im)
    d.rectangle((L+30,T-24,R-30,T+8),fill=(170,238,255,255),outline=(255,255,255,255),width=4)
def label(im,t,cx,y,s,fill=(255,255,255,255),bg=(16,18,40,225)):
    d=ImageDraw.Draw(im); f=font(s); w=d.textlength(t,font=f); d.rounded_rectangle((cx-w/2-26,y,cx+w/2+26,y+s*1.55),24,fill=bg); d.text((cx-w/2,y+s*.02),t,font=f,fill=fill)
def cross(im,cx,cy,a):
    l=Image.new("RGBA",(W,H)); d=ImageDraw.Draw(l); r=110
    for q in ((cx-r,cy-r,cx+r,cy+r),(cx-r,cy+r,cx+r,cy-r)): d.line(q,fill=(255,50,60,int(255*a)),width=44)
    im.alpha_composite(l.filter(ImageFilter.GaussianBlur(14))); im.alpha_composite(l)
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
CY=T+318; S_=1.12
for n in range(N):
    u=n/N; im=BASE.copy()
    if K==1:
        mirror(im,0); a=ease(u/.26); cy=1330*(1-a)+CY*a; w=(u-.38)/.27; ang=0
        if 0<w<1: ang=24*math.sin(w*2*math.pi)
        back=ease((u-.76)/.24); cy+=back*300; put(im,540,cy,ang,S_)
        if .02<u<.36: label(im,"छोटी लिफ़्ट",540,206,64,(255,222,60,255))
        for c,x in ((.445,L),(.58,R)):
            q=1-abs(u-c)/.07
            if q>0: cross(im,x,CY-120,min(1,q*2))
        if .40<u<.72: label(im,"घूमने की जगह नहीं!",540,206,64,(255,120,110,255))
        if u>.80:
            d=ImageDraw.Draw(im); y=1010+int(40*math.sin(u*60)); [d.polygon([(x-60,y),(x+60,y),(x,y+80)],fill=(255,222,60,255)) for x in (170,910)]; label(im,"उल्टा निकलना पड़ेगा",540,206,64,(255,222,60,255))
    else:
        g=ease(u/.12); mirror(im,g*(.7+.3*math.sin(u*40))); label(im,"शीशा",540,190,72,(120,238,255,255))
        d=ImageDraw.Draw(im); sd=ease((u-.52)/.12); bx=620+300*sd; by=1190                                     # a child standing behind, outside
        d.ellipse((bx-52+4,by-52+8,bx+56,by+60),fill=(0,0,0,90)); d.rounded_rectangle((bx-70,by-34,bx+70,by+44),36,fill=(235,70,110,255)); d.ellipse((bx-42,by-44,bx+42,by+40),fill=(40,28,24,255))
        go=ease((u-.62)/.38)*.8; mv=ease((u-.44)/.14); 
        if mv>0: d.rectangle((0,0,0,0))
        put(im,540,CY+go*420,0,S_)
        a=ease((u-.10)/.14); b=ease((u-.24)/.16); eye=(540,CY-30+go*420); hitp=(585,T); 
        if a>0:
            l=Image.new("RGBA",(W,H)); q=ImageDraw.Draw(l); e=(eye[0]+(hitp[0]-eye[0])*a,eye[1]+(hitp[1]-eye[1])*a); q.line((*eye,*e),fill=(60,240,130,255),width=14)
            if b>0: e=(hitp[0]+(660-hitp[0])*b,hitp[1]+(by-40-hitp[1])*b); q.line((*hitp,*e),fill=(60,240,130,255),width=14)
            im.alpha_composite(l.filter(ImageFilter.GaussianBlur(12))); im.alpha_composite(l)
        if b>.95 and u<.60: d=ImageDraw.Draw(im); r=90+10*math.sin(u*50); d.ellipse((bx-r,by-r,bx+r,by+r),outline=(60,240,130,255),width=10); label(im,"पीछे बच्चा दिखा!",285,1130,54,(120,255,170,255))
    p.stdin.write(im.convert("RGB").tobytes())
p.stdin.close(); p.wait()
