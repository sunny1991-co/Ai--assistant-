"""The moon that wanes and grows again, lit as in the sky of India (waning: left side bright, growing: right side), own drawing.
python chand.py OUT.mp4 SECONDS '{"from":0,"to":180,"title":"घटता चाँद","sub":"15 दिन","x":0.62}'     0 = full moon, 180 = no moon, 360 = full again"""
import sys,json,math,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
OUT,SEC,J=sys.argv[1],float(sys.argv[2]),json.loads(sys.argv[3]); FPS=30; W,H=1920,1080; B="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"; F=lambda z:ImageFont.truetype(B,z)
R=330; cx,cy=int(W*J.get("x",.64)),int(H*J.get("y",.46)); r=np.random.default_rng(11); n=2*R+8; yy,xx=np.mgrid[0:n,0:n].astype(np.float32); X=(xx-n/2)/R; Y=(yy-n/2)/R; Q=X*X+Y*Y; Z=np.sqrt(np.clip(1-Q,0,1)); disc=np.clip((1-np.sqrt(Q))*R+.5,0,1)
def noise(k,s): return cv2.GaussianBlur(cv2.resize(np.random.default_rng(s).normal(0,1,(k,k)).astype(np.float32),(n,n),interpolation=cv2.INTER_CUBIC),(0,0),1.2)
wx,wy=noise(9,1)*.05,noise(9,2)*.05; wx+=noise(28,5)*.018; wy+=noise(28,6)*.018
# the dark plains where they lie on the real near side: (right, down, size, size, depth)
SEA=[(-.30,-.46,.25,.21,1),(-.55,-.02,.26,.38,.95),(.21,-.43,.17,.15,1),(.36,-.14,.21,.17,1),(.60,-.27,.10,.08,1),(.62,.10,.14,.17,.85),(.42,.20,.10,.11,.75),(-.22,.36,.17,.14,.85),(-.50,.40,.09,.09,.8),(.05,-.66,.42,.035,.6),(-.12,-.02,.12,.12,.55)]
sea=np.zeros((n,n),np.float32)
for a,b,c,d,k in SEA: sea=np.maximum(sea,k*np.clip(1.35-np.hypot((X+wx-a)/c,(Y+wy-b)/d),0,.5)*2)
sea=cv2.GaussianBlur(sea,(0,0),5); alb=.90-.36*sea+noise(40,3)*.018+noise(120,4)*.022
hgt=noise(70,7)*.25+noise(200,8)*.18
for _ in range(620):                           # craters, small ones many
    a=r.uniform(0,2*math.pi); q=math.sqrt(r.uniform(0,.97)); x,y=q*math.cos(a),q*math.sin(a); s=.008*(r.pareto(1.9)+1); s=min(s,.07)
    if sea[int((y+1)*R),int((x+1)*R)]>.4 and r.random()<.75: continue
    f=max(.25,math.sqrt(1-q*q)); u=(X-x)*math.cos(a)+(Y-y)*math.sin(a); v=-(X-x)*math.sin(a)+(Y-y)*math.cos(a); d=np.hypot(u/f,v)/s; hgt+=s*70*(np.exp(-((d-1)/.25)**2)*.5-np.exp(-(d/.75)**4)*.8)
for x,y,k in ((-.10,.68,1),(-.34,-.16,.7),(-.62,-.13,.45),(-.66,-.40,.4)):       # bright young craters with rays
    d=np.hypot(X-x,Y-y); an=np.arctan2(Y-y,X-x); ray=np.clip(np.cos(an*7+x*9)+np.cos(an*11+2)*.8,0,2)/2; alb+=k*(.16*np.exp(-(d/.05)**2)+.075*ray*np.exp(-d/.32))
gx=cv2.Sobel(hgt,cv2.CV_32F,1,0,ksize=3)*.045; gy=cv2.Sobel(hgt,cv2.CV_32F,0,1,ksize=3)*.045
T=np.array([1,.965,.88],np.float32)
sky=np.zeros((H,W,3),np.float32); g=np.linspace(0,1,H,dtype=np.float32)[:,None,None]; sky[:]=np.array([7,11,30])*(1-g)+np.array([24,30,64])*g
ST=[(int(r.integers(0,W)),int(r.integers(0,H)),r.uniform(.25,1)**2,r.uniform(0,6)) for _ in range(420)]; YY,XX=np.mgrid[0:H,0:W].astype(np.float32); D=np.hypot(XX-cx,YY-cy)
P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE); N=int(SEC*FPS); ss=lambda q:q*q*(3-2*q)
def text(d,e):
    d.text((110-40*(1-e),420),J["title"],font=F(J.get("tz",104)),fill=(255,214,110,int(255*e)),anchor="lm",stroke_width=7,stroke_fill=(10,12,24,int(255*e)))
    for i,s in enumerate(J.get("sub","").split("|")): d.text((110-40*(1-e),532+i*76),s,font=F(58),fill=(255,255,255,int(255*e)),anchor="lm",stroke_width=5,stroke_fill=(10,12,24,int(255*e)))
for j in range(N):
    q=ss(min(1,max(0,(j/N-.06)/.84))); p=math.radians(J["from"]+(J["to"]-J["from"])*q); L=(-math.sin(p),0,math.cos(p)); lam=np.clip((X-gx)*L[0]+(Y-gy)*L[1]+Z*L[2],0,1)*(1/np.maximum(.35,np.sqrt(1+gx*gx+gy*gy))); lit=lam**.62*alb; share=(1+math.cos(p))/2
    im=sky.copy()
    for x,y,b,f in ST:
        if D[y,x]>R+6: im[y:y+2,x:x+2]+=190*b*(.75+.25*math.sin(j*.09+f))
    im+=(np.exp(-np.clip(D-R,0,None)/120)*46*share)[...,None]*np.array([.85,.9,1]); m=(lit*250)[...,None]*T+(alb*Z**.4*11)[...,None]*np.array([.6,.75,1.15]); y0,x0=cy-n//2,cx-n//2; a=disc[...,None]; u=im[y0:y0+n,x0:x0+n]; im[y0:y0+n,x0:x0+n]=u*(1-a)+(m+u*.92)*a
    im=im.clip(0,255).astype(np.uint8); z=1+.05*j/N; im=cv2.warpAffine(im,np.float32([[z,0,cx*(1-z)],[0,z,cy*(1-z)]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    if J.get("title"): V=Image.fromarray(im).convert("RGBA"); o=Image.new("RGBA",(W,H),(0,0,0,0)); text(ImageDraw.Draw(o),ss(min(1,max(0,(j-8)/12)))); V.alpha_composite(o); im=np.asarray(V.convert("RGB"))
    P.stdin.write(im.tobytes())
P.stdin.close(); P.wait()
