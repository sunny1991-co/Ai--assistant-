"""A bicycle that really rides: rider on green (motion clip or picture) + wheels turned by us + street moved by us, wheel turn = way / radius (owner, 30 Dec: 'cycle sahi nahi chal rahi').
python ride.py CONF.json OUT.mp4    CONF: {"clip": mp4 or picture, "wheels": [[cx,cy,rim inside radius,tyre outside radius],..] in clip pixels, "street": [pictures], "seconds": 4, "scale": rider size, "x": rider middle 0..1, "ground": y of the tyre's lowest point 0..1, "speed": wheel turns a second, "zoom": [from,to]}"""
import cv2,json,math,subprocess,sys,numpy as np
J=json.load(open(sys.argv[1])); W,H,FPS=1920,1080,48; D=J["seconds"]; N=round(D*FPS)
def frames(p):
    if not p.endswith(".mp4"): return [cv2.imread(p)]
    c=cv2.VideoCapture(p); r=[]
    while True:
        ok,f=c.read()
        if not ok: return r
        r.append(f)
def key(f):
    """green -> clear; takes the green edge out of the colours"""
    g=f.astype(np.float32); b_,g_,r_=g[...,0],g[...,1],g[...,2]; d=g_-np.maximum(b_,r_); a=1-np.clip((d-18)/52,0,1); g[...,1]=np.minimum(g_,np.maximum(b_,r_)+6); 
    br=np.clip((g[...,2]-g[...,0]-25)/40,0,1); g[...,1]*=1-.09*br; g*=(1-.07*br)[...,None]      # skin and trousers warmer, as in the other shots
    B,G,R_=g[...,0],g[...,1],g[...,2]; sk=np.clip((R_-150)/40,0,1)*np.clip((R_-B-55)/30,0,1)*np.clip((.70-G/np.maximum(R_,1))/.06,0,1); g*=1-sk[...,None]*np.float32([.27,.19,.25])      # skin brown as in the other shots, not orange
    return g,a
def spokes(h,w,cx,cy,r,ang,n=32):
    """thin crossing spokes, hub and a valve, so that the eye sees the turn"""
    k=2; m=np.zeros((h*k,w*k,4),np.uint8); c=lambda x,y:(int(round(x*k*8)),int(round(y*k*8))); th=max(2,int(r/70*k))
    for i in range(n):
        a=ang+2*math.pi*i/n; o=a+(.33 if i%2 else -.33); hb=r*.085
        cv2.line(m,c(cx+hb*math.cos(o),cy+hb*math.sin(o)),c(cx+r*math.cos(a),cy+r*math.sin(a)),(58,58,62,235),th,cv2.LINE_AA,3)
    x,y=cx+r*.955*math.cos(ang+.1),cy+r*.955*math.sin(ang+.1); cv2.circle(m,c(x,y),int(r*.028*k*8),(30,30,30,255),-1,cv2.LINE_AA,3)
    a=ang+1.2; cv2.ellipse(m,c(cx+r*.66*math.cos(a),cy+r*.66*math.sin(a)),(int(r*.075*k*8),int(r*.04*k*8)),math.degrees(a),0,360,(40,110,225,255),-1,cv2.LINE_AA,3)      # the red reflector in the spokes
    cv2.circle(m,c(cx,cy),int(r*.085*k*8),(45,45,48,255),-1,cv2.LINE_AA,3); cv2.circle(m,c(cx,cy),int(r*.04*k*8),(150,150,155,255),-1,cv2.LINE_AA,3)
    return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA)
F=frames(J["clip"]); fh,fw=F[0].shape[:2]; S=J.get("scale",1)*H/fh; bw,bh=round(fw*S),round(fh*S)
WH=[[v*S for v in w] for w in J["wheels"]]; R=np.mean([w[3] for w in WH]); lo=max(w[1]+w[3] for w in WH); mx=np.mean([w[0] for w in WH]); X0=J.get("x",.5)*W-mx; Y0=J.get("ground",.9)*H-lo
strip=[]
for p in J["street"]:
    im=cv2.imread(p); h,w=im.shape[:2]; cut=J.get("cut",.0); cut=cut[len(strip)] if isinstance(cut,list) else cut; im=im[:,int(cut*w):int((1-cut)*w)]; k=H*J.get("street_scale",1.12)/h; im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC); strip.append(im)
    if J.get("road"):       # the edge of the road (0..1 of each picture) and its colour the same in all pictures
        ry=J["road"][len(strip)-1]*im.shape[0]; dy=J["road"][0]*im.shape[0]-ry; im=cv2.warpAffine(im,np.float32([[1,0,0],[0,1,dy]]),(im.shape[1],im.shape[0]),borderMode=cv2.BORDER_REPLICATE); y=int(J["road"][0]*im.shape[0])+4
        if len(strip)>1:
            g=strip[0][y+20:].reshape(-1,3).mean(0)/im[y+20:].reshape(-1,3).mean(0); im[y:]=np.clip(im[y:]*g,0,255).astype(np.uint8)
        strip[-1]=im
for a,b in zip(range(len(strip)),range(1,len(strip))): pass
def pole(st,x):
    """an old wooden electric pole hides the joint of two pictures"""
    w=int(H*.022); yb=int(J["road"][0]*st.shape[0]) if J.get("road") else int(.93*st.shape[0]); p=np.zeros((*st.shape[:2],4),np.uint8)
    p[:yb,x-w:x+w]=(58,86,112,255); p[:yb,x+w//3:x+w]=(44,66,90,255); p[:yb,x-w:x-w+5]=(18,26,36,255); p[:yb,x+w-5:x+w]=(18,26,36,255); p[yb-5:yb,x-w:x+w]=(18,26,36,255)
    for k in range(14): yy=int(yb*(k*.071+.03)); cv2.line(p,(x-w//2+(k*7)%w,yy),(x-w//2+(k*7)%w,yy+int(yb*.04)),(30,46,64,255),3,cv2.LINE_AA)
    a=p[...,3:]/255.; st[:]=(st*(1-a)+p[...,:3]*a).astype(np.uint8)
X=np.cumsum([q.shape[1] for q in strip])[:-1]; st=np.concatenate(strip,1); 
if J.get("road"): [pole(st,int(x)) for x in X]
oy=st.shape[0]-H; st=st[oy:]            # keep the road
v=2*math.pi*R*J.get("speed",.75); print("wheel radius",round(R),"px; way",round(v*D),"px; street",st.shape[1],"px"); assert st.shape[1]>v*D+W*1.05,"street too short"
z0,z1=J.get("zoom",[1.0,1.06]); out=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p",sys.argv[2]],stdin=subprocess.PIPE)
LAY={}
def layer(i):
    if i in LAY: return LAY[i]
    LAY.clear(); c,a=key(cv2.resize(F[i],(bw,bh),interpolation=cv2.INTER_CUBIC)); inside=np.zeros((bh,bw),np.float32)
    for w in WH: cv2.circle(inside,(int(w[0]),int(w[1])),int(w[2]),1,-1,cv2.LINE_AA)
    hard=(a>.5).astype(np.uint8); e=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n)); t=J.get("thick",max(5,int(R/13)|1)); thick=cv2.dilate(cv2.morphologyEx(hard,cv2.MORPH_OPEN,e(t)),e(3)).astype(np.float32)      # frame, legs, chain guard stay, painted spokes go
    a=np.where(inside>.5,np.minimum(a,cv2.GaussianBlur(thick,(0,0),.8)),a)
    for x1,y1,x2,y2,th in J.get("rods",[]): m=np.zeros((bh,bw),np.uint8); cv2.line(m,(int(x1*S),int(y1*S)),(int(x2*S),int(y2*S)),255,max(2,int(th*S)),cv2.LINE_AA); m=m[...,None]/255.; c=c*(1-m)+np.float32([24,24,26])*m; a=np.maximum(a,m[...,0].astype(np.float32))
    LAY[i]=(c,a); return LAY[i]
for n in range(N):
    t=n/FPS; way=v*t; q=int(t*16*J.get("play",1)+1e-6); i=(q%len(F) if J.get("loop") else min(len(F)-1,q)) if len(F)>1 else 0; c,a=layer(i)
    M=np.float32([[1,0,-way],[0,1,0]]); bg=cv2.warpAffine(st[:, :int(way)+W+4] if True else st,M,(W,H),flags=cv2.INTER_LINEAR).astype(np.float32); bl=max(3,int(v/FPS*.5)|1); bg=cv2.blur(bg,(bl,1))
    bob=1.2*math.sin(2*math.pi*t*1.7); y0=Y0+bob*.0
    sh=np.zeros((H,W),np.float32); 
    for w in WH: cv2.ellipse(sh,(int(X0+w[0]),int(J.get("ground",.9)*H)),(int(R*1.05),int(R*.09)),0,0,360,1,-1)
    cv2.ellipse(sh,(int(X0+mx),int(J.get("ground",.9)*H+R*.04)),(int(R*2.0),int(R*.1)),0,0,360,.7,-1); sh=cv2.GaussianBlur(np.minimum(sh,1),(0,0),6)[...,None]*.38; bg=bg*(1-sh)+np.float32([28,44,72])*sh
    lay=np.dstack([c*a[...,None],a]); 
    for w in WH:
        q=w[2]+4; x1,y1=int(w[0]-q),int(w[1]-q); n2=int(2*q); s=spokes(n2,n2,w[0]-x1,w[1]-y1,w[2]+1,way/R).astype(np.float32); sa=s[...,3:]/255; sc=s[...,:3]*sa      # spokes lie behind the frame
        X1,Y1=max(0,x1),max(0,y1); part=lay[Y1:y1+n2,X1:x1+n2]; s_=np.dstack([sc,sa])[Y1-y1:Y1-y1+part.shape[0],X1-x1:X1-x1+part.shape[1]]; part[:]=part+s_*(1-part[...,3:])
    L=cv2.warpAffine(lay,np.float32([[1,0,X0],[0,1,y0]]),(W,H),flags=cv2.INTER_LINEAR); im=L[...,:3]+bg*(1-L[...,3:])
    z=z0+(z1-z0)*(3*(t/D)**2-2*(t/D)**3); im=cv2.warpAffine(im,np.float32([[z,0,W*(1-z)*J.get("x",.5)],[0,z,H*(1-z)*.75]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); out.stdin.write(np.clip(im,0,255).astype(np.uint8).tobytes())
out.stdin.close(); out.wait(); print("built",sys.argv[2])
