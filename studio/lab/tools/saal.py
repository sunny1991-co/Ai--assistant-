"""The year as a road of twelve months: coloured stretches grow one after the other, dates stand on it.  python saal.py OUT.mp4 SECONDS '{"title":"2027","seg":[[0,5,"क़र्ज़ हल्का",[214,164,84],0.05]],"pins":[[5.08,"3 जून",0.4]]}'   months 0..12, last number = when (share of the time)"""
import sys,json,subprocess,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
OUT,SEC,J=sys.argv[1],float(sys.argv[2]),json.loads(sys.argv[3]); W,H=1920,1080; F=lambda z:ImageFont.truetype(os.environ.get("FONTB","/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),z)
rng=np.random.default_rng(9); y,x=np.mgrid[0:H,0:W].astype(np.float32); q=np.hypot(x-960,y-430)/1100; bg=np.stack([12+26*np.exp(-q*2),13+26*np.exp(-q*2),34+58*np.exp(-q*1.8)],-1)
for _ in range(500): a,b=rng.integers(0,W),rng.integers(0,H); bg[b,a]+=rng.uniform(60,190)
B=Image.fromarray(bg.clip(0,255).astype(np.uint8)); G=(232,188,96); M="जन फर मार्च अप्रै मई जून जुला अग सित अक्टू नव दिस".split(); X=lambda m:130+m*(1660/12); Y0,Y1=470,590
def T(d,p,t,f,c,a="mm"): d.text((p[0]+3,p[1]+4),t,font=f,fill=(0,0,0),anchor=a); d.text(p,t,font=f,fill=c,anchor=a)
d=ImageDraw.Draw(B); T(d,(960,190),J["title"],F(J.get("tz",96)),G); d.rounded_rectangle((X(0),Y0,X(12),Y1),26,fill=(28,32,66),outline=G,width=3)
for i,m in enumerate(M): T(d,(X(i+.5),Y1+44),m,F(36),(200,208,236))
P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE); N=int(SEC*30); es=lambda u:u*u*(3-2*u); cl=lambda u:min(1,max(0,u))
for i in range(N):
    t=i/N; im=B.copy(); d=ImageDraw.Draw(im)
    for a,b,w,c,at in J.get("seg",[]):
        g=es(cl((t-at)/.13)); 
        if g>0:
            e=a+(b-a)*g; d.rounded_rectangle((X(a)+4,Y0+5,max(X(e)-4,X(a)+30),Y1-5),20,fill=tuple(c))
            if g>.75: T(d,(X((a+b)/2),(Y0+Y1)/2),w,F(J.get("sz",44)),(255,255,255))
    for m,w,at in J.get("pins",[]):
        g=es(cl((t-at)/.09))
        if g>0: yy=Y0-8-60*(1-g); d.polygon([(X(m),yy),(X(m)-20,yy-40),(X(m)+20,yy-40)],fill=(255,226,140)); T(d,(X(m),yy-84),w,F(62),(255,236,180))
    for a in J.get("run",[]):                                      # a light that runs along the year
        u=a[0]+(a[1]-a[0])*es(cl(t*1.05)); d.ellipse((X(u)-13,(Y0+Y1)/2-13,X(u)+13,(Y0+Y1)/2+13),fill=(255,246,210))
    z=1+.05*t; w,h=int(W/z),int(H/z); im=im.crop(((W-w)//2,(H-h)//2,(W-w)//2+w,(H-h)//2+h)).resize((W,H),Image.BILINEAR); P.stdin.write(im.tobytes())
P.stdin.close(); P.wait(); print("ok",OUT)
