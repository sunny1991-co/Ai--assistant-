"""A clock in the night or day sky that really shows the time said (own drawing): python ghadi.py OUT.mp4 SECONDS FROM TO night|day [arc]   times as hours, 23.2 = 23:12; arc paints the span red"""
import sys,math,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT,SEC,A,B,SKY=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]; ARC=len(sys.argv)>6; W,H=1920,1080; Z=2; FB="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"; N=int(SEC*30); C=700; R=400
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); k=(yy/H)[...,None]; a,b=((np.array([8,12,40.]),np.array([44,40,92.])) if SKY=="night" else (np.array([64,120,190.]),np.array([236,206,160.]))); bg=a*(1-k)+b*k; bg+=(np.exp(-np.hypot(xx-1290,yy-520)/420)*46)[...,None]*np.array([1,.86,.55])
rng=np.random.default_rng(3)
if SKY=="night":
    for _ in range(420): x,y=rng.integers(0,W-3),rng.integers(0,H-3); bg[y:y+2,x:x+2]+=rng.uniform(40,170)
BG=Image.fromarray(bg.clip(0,255).astype(np.uint8)).convert("RGBA"); q=C*2*Z//2
F=Image.new("RGBA",(q*2,q*2),(0,0,0,0)); d=ImageDraw.Draw(F); c=q; r=R*Z; f=ImageFont.truetype(FB,62*Z)
sh=Image.new("RGBA",F.size,(0,0,0,0)); ImageDraw.Draw(sh).ellipse((c-r-20,c-r+14,c+r+44,c+r+70),fill=(0,0,0,150)); F.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
d.ellipse((c-r-34,c-r-34,c+r+34,c+r+34),fill=(120,84,34,255)); d.ellipse((c-r-24,c-r-24,c+r+24,c+r+24),fill=(222,178,92,255)); d.ellipse((c-r-6,c-r-6,c+r+6,c+r+6),fill=(120,84,34,255)); d.ellipse((c-r,c-r,c+r,c+r),fill=(250,243,226,255))
P=lambda ang,l:(c+l*math.sin(ang),c-l*math.cos(ang))
for i in range(60): t=i*math.pi/30; d.line((*P(t,r-14),*P(t,r-(50 if i%5==0 else 30))),fill=(70,50,34,255),width=10 if i%5==0 else 4)
for i in range(1,13): d.text(P(i*math.pi/6,r-118),str(i),font=f,fill=(48,34,28,255),anchor="mm")
def hand(d,ang,l,w,col):
    s,co=math.sin(ang),math.cos(ang); p=[(-w,l*-.14),(w,l*-.14),(w*.55,l*.9),(0,l),(-w*.55,l*.9)]; d.polygon([(c+x*co+y*s,c+x*s-y*co) for x,y in p],fill=col)
V=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
for j in range(N):
    e=min(1,j/(N*.6)); e=e*e*(3-2*e); t=A+(B-A)*e; I=F.copy()
    if ARC:
        o=Image.new("RGBA",F.size,(0,0,0,0)); dd=ImageDraw.Draw(o); s=(A%12)*30-90; dd.pieslice((c-r*.62,c-r*.62,c+r*.62,c+r*.62),s,s+(t-A)*30,fill=(206,48,40,130)); I.alpha_composite(o)
    d=ImageDraw.Draw(I); hand(d,(t%12)*math.pi/6,r*.52,17,(40,28,26,255)); hand(d,(t%1)*2*math.pi,r*.8,12,(40,28,26,255)); hand(d,(j/30)*math.pi/30*1.0,r*.84,4,(196,44,36,255)); d.ellipse((c-24,c-24,c+24,c+24),fill=(222,178,92,255))
    I=I.resize((int(q*2/Z),)*2,Image.LANCZOS); M=BG.copy(); M.alpha_composite(I,(1290-I.width//2,520-I.height//2) if 520-I.height//2>=0 else (1290-I.width//2,0),(0,max(0,I.height//2-520))); V.stdin.write(np.asarray(M.convert("RGB")).tobytes())
V.stdin.close(); V.wait()
