"""The morning sky with the moon and one bright planet where they really stand (own drawing, places from ephem, Delhi): python subah.py OUT.mp4 SECONDS "2027/1/3 00:30:00" Venus [label]   time in UTC"""
import sys,math,subprocess,numpy as np,ephem
from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT,SEC,T,PL=sys.argv[1],float(sys.argv[2]),sys.argv[3],sys.argv[4]; LAB=sys.argv[5] if len(sys.argv)>5 else ""; W,H=1920,1080; N=int(SEC*30); FB="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
o=ephem.Observer(); o.lat,o.lon="28.61","77.21"; o.date=T; g=lambda b:(b.compute(o),(math.degrees(b.az),math.degrees(b.alt)))[1]
m=ephem.Moon(); M=g(m); V=g(getattr(ephem,PL)()); S=g(ephem.Sun()); ph=m.phase/100; AZ=(M[0]+V[0])/2; PX=46.0                         # pixels for one degree; the horizon line at y=930 stands for 6 degrees (roofs)
XY=lambda a:(960+(a[0]-AZ)*math.cos(math.radians(a[1]))*PX,930-(a[1]-6)*PX*.78)
mx,my=XY(M); vx,vy=XY(V); sx,sy=XY(S); print("moon",round(mx),round(my),"planet",round(vx),round(vy),"lit",round(ph,2))
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); k=np.clip(yy/930,0,1)[...,None]; bg=np.array([9,16,46.])*(1-k)**1.2+np.array([38,58,112.])*k*(1-k)*2+np.array([232,138,84.])*k**5; rng=np.random.default_rng(11)
for _ in range(260):
    x,y=rng.integers(0,W-3),rng.integers(0,620); bg[y:y+2,x:x+2]+=rng.uniform(20,130)*(1-y/700)
BASE=np.clip(bg,0,255)
R=62*3; q=R+20; a=math.atan2(sy-my,sx-mx); yy2,xx2=np.mgrid[-q:q,-q:q].astype(np.float32)/R; u=xx2*math.cos(a)+yy2*math.sin(a); v=-xx2*math.sin(a)+yy2*math.cos(a); inn=u*u+v*v<1; lit=inn&(u>(1-2*ph)*np.sqrt(np.clip(1-v*v,0,1)))
al=np.where(inn,255,0).astype(np.uint8); mo=np.zeros((*al.shape,4),np.uint8); mo[...,:3]=np.where(lit[...,None],(255,246,220),(48,56,96));      # no star shines through the dark part
mo[~inn,:3]=(48,56,96); mo[...,3]=al; MO=Image.fromarray(mo,"RGBA").resize((2*q//3,)*2,Image.LANCZOS)
RO=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(RO); x=-20
while x<W: w=int(rng.integers(130,260)); h=int(rng.integers(70,190)); d.rectangle((x,1080-h-30,x+w,1080),fill=(9,11,24,255)); (rng.random()<.5) and d.rectangle((x+w*.3,1080-h-74,x+w*.3+46,1080-h-30),fill=(9,11,24,255)); x+=w
RO=RO.filter(ImageFilter.GaussianBlur(1.2)); f=ImageFont.truetype(FB,50); E=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
gm=np.exp(-np.hypot(xx-mx,yy-my)/120)[...,None]*np.array([60,58,50.]); rv=np.hypot(xx-vx,yy-vy); dx,dy=np.abs(xx-vx),np.abs(yy-vy); gv=(np.exp(-rv/13)*260+np.exp(-rv/70)*70+np.exp(-dx/60)*np.exp(-dy/2.2)*150+np.exp(-dy/60)*np.exp(-dx/2.2)*150)[...,None]*np.array([1,.98,.9])
for j in range(N):
    t=j/30; tw=1+.10*math.sin(t*5.1)+.06*math.sin(t*8.7+1); im=Image.fromarray((BASE+gm+gv*tw).clip(0,255).astype(np.uint8)).convert("RGBA"); im.alpha_composite(MO,(int(mx-MO.width/2),int(my-MO.height/2))); im.alpha_composite(RO)
    e=min(1,max(0,(t-1)/.5))
    if e>0 and LAB:
        L=Image.new("RGBA",(W,H),(0,0,0,0)); dd=ImageDraw.Draw(L)
        for tx,(px,py) in (("चाँद",(mx,my)),(LAB,(vx,vy))): dd.text((px,py+118),tx,font=f,fill=(255,236,180,int(255*e)),anchor="mm",stroke_width=3,stroke_fill=(8,10,26,int(220*e)))
        im.alpha_composite(L)
    z=1+.07*j/N; w,h=W/z,H/z; cy=560; im=im.convert("RGB").resize((W,H),Image.BICUBIC,box=(X0:=(W-w)/2,Y0:=min(max(0,cy-h/2),H-h),X0+w,Y0+h)); E.stdin.write(np.asarray(im).tobytes())
E.stdin.close(); E.wait()
