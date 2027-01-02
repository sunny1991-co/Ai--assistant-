"""The day as the way of the sun over the sky, with its good and bad times (own drawing).
python din.py OUT.mp4 SECONDS '{"rise":7.233,"set":17.6,"from":9,"to":11.2,"bars":[[7.233,19.33,"g",""],[9.817,11.117,"r","राहुकाल"],[12.07,12.77,"y","अभिजित"]],"title":"9:49 से 11:07","sub":"नया काम नहीं","col":"r"}'"""
import sys,json,math,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT,SEC,J=sys.argv[1],float(sys.argv[2]),json.loads(sys.argv[3]); FPS=30; W,H=1920,1080; B="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"; F=lambda z:ImageFont.truetype(B,z)
C={"g":(110,190,120),"r":(214,84,66),"y":(255,206,96)}; R,E=J["rise"],J["set"]; A,Z=6.0,20.5; X=lambda t:150+(t-A)/(Z-A)*1620
def Y(t): return 640-430*math.sin(math.pi*(t-R)/(E-R)) if R<=t<=E else 640+170*min(1,(R-t if t<R else t-E)/1.6)
rng=np.random.default_rng(7); ST=[(rng.integers(0,W),rng.integers(0,600),rng.uniform(.5,1.8)) for _ in range(220)]
def lerp(a,b,k): return tuple(a[i]+(b[i]-a[i])*k for i in range(3))
KEY=[(5.5,(14,20,52),(52,40,84)),(R,(48,74,128),(238,150,92)),(9,(74,138,204),(196,214,226)),(13,(62,132,210),(188,214,234)),(16.3,(84,120,184),(240,190,130)),(E,(52,52,110),(236,120,72)),(19,(16,20,56),(58,42,86)),(21,(10,14,40),(28,28,64))]
def sky(t):
    for (a,p,q),(b,r,s) in zip(KEY,KEY[1:]):
        if a<=t<=b: k=(t-a)/(b-a); return lerp(p,r,k),lerp(q,s,k)
    return KEY[-1][1:]
hills=Image.new("L",(W,H),0); d=ImageDraw.Draw(hills); d.polygon([(0,H)]+[(x,690+26*math.sin(x*.0061)+17*math.sin(x*.0139+1)) for x in range(0,W+8,8)]+[(W,H)],fill=255); HL=np.array(hills)[...,None]/255.
g=np.linspace(0,1,690); yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def fmt(t): m=round(t*60); h=m//60; return f"{(h-1)%12+1}:{m%60:02d}"
P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE); N=int(SEC*FPS)
for j in range(N):
    q=min(1,j/(N*.62)); q=q*q*(3-2*q); t=J["from"]+(J["to"]-J["from"])*q; a,b=sky(t); im=np.zeros((H,W,3),np.float32); k=np.clip(yy/690,0,1)[...,None]; im[:]=np.array(a)*(1-k)+np.array(b)*k
    n=max(0,min(1,(R-t)*1.4 if t<12 else (t-E)*1.1))
    sx,sy=X(t),Y(t); r2=np.hypot(xx-sx,yy-sy); up=1-n; im+=(np.exp(-r2/210)*150*up)[...,None]*np.array([1,.82,.5]); im=im*(1-np.clip(41-r2,0,1)[...,None]*up)+np.array([255,240,190])*(np.clip(41-r2,0,1)*up)[...,None]
    if n>0:
        for x,y,z in ST: im[y:y+2,x:x+2]+=170*n*(.7+.3*math.sin(j*.12*z+x))
    im=im*(1-HL)+HL*np.array(lerp((30,46,44),(16,22,38),n)); V=Image.fromarray(im.clip(0,255).astype(np.uint8)).convert("RGBA"); o=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(o)
    pts=[(X(R+(E-R)*i/80),Y(R+(E-R)*i/80)) for i in range(81)]
    for i in range(0,80,2): d.line((*pts[i],*pts[i+1]),fill=(255,255,255,120),width=4)
    by=800; d.rounded_rectangle((150,by,1770,by+34),17,fill=(255,255,255,46))
    for u,v,c,w in J["bars"]:
        al=255 if t>=u or J.get("all") else 120; d.rounded_rectangle((X(u),by-(8 if c!="g" else 0),X(v),by+34+(8 if c!="g" else 0)),14,fill=(*C[c],al))
        if w: d.text(((X(u)+X(v))/2,by+78),w,font=F(44),fill=(*C[c],al),anchor="mm",stroke_width=4,stroke_fill=(10,12,24,al))
    d.line((sx,by-26,sx,by+60),fill=(255,255,255,255),width=6); d.ellipse((sx-13,by-46,sx+13,by-20),fill=(255,255,255,255)); d.text((min(max(sx,230),1690),by-84),fmt(t),font=F(60),fill=(255,255,255,255),anchor="mm",stroke_width=5,stroke_fill=(10,12,24,255))
    e=min(1,max(0,(j-6)/12)); e=e*e*(3-2*e); c=C[J.get("col","y")]; R_=J.get("right"); an="rm" if R_ else "lm"; x0=1810+40*(1-e) if R_ else 110-40*(1-e); d.text((x0,150),J["title"],font=F(J.get("tz",118)),fill=(*c,int(255*e)),anchor=an,stroke_width=7,stroke_fill=(10,12,24,int(255*e)))
    for i,s in enumerate(J.get("sub","").split("|")): d.text((x0,262+i*76),s,font=F(58),fill=(255,255,255,int(255*e)),anchor=an,stroke_width=5,stroke_fill=(10,12,24,int(255*e)))
    V.alpha_composite(o); P.stdin.write(np.asarray(V.convert("RGB")).tobytes())
P.stdin.close(); P.wait()
