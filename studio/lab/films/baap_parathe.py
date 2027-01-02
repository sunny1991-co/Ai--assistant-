# parathas from clip q8 laid into the open lunch box of q17 and q23, following the box
import cv2,numpy as np,subprocess
def fr(p):
    c=cv2.VideoCapture(p);F=[]
    while 1:
        o,f=c.read()
        if not o: return F
        F.append(f)
K=4; src=cv2.resize(fr("clips/q8.mp4")[0],None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC)
poly=np.array([(203,536),(203,526),(212,520),(228,521),(241,523),(243,515),(252,513),(264,514),(280,521),(300,526),(322,527),(332,532),(328,539),(318,543),(302,544),(301,548),(285,549),(262,547),(246,545),(246,541),(215,541)],float)
m=np.zeros(src.shape[:2],np.float32); cv2.fillPoly(m,[np.int32(poly*K)],1.); hsv=cv2.cvtColor(src,cv2.COLOR_BGR2HSV); warm=cv2.GaussianBlur(((hsv[...,1]>62)&(hsv[...,0]<28)).astype(np.float32),(0,0),3); m*=np.clip(warm*3-.6,0,1); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((21,21))); m*=cv2.GaussianBlur(cv2.fillPoly(np.zeros_like(m),[np.int32(poly*K)],1.),(0,0),2)
# target quad for the source quad, inside of the box, box region to follow, light
SQ=np.float32([(203,513),(332,513),(332,549),(203,549)])
D={"q17":(np.float32([(180,614),(282,611),(279,640),(188,646)]),[(172,629),(190,618),(250,613),(284,632),(283,637),(192,647)],(160,570,290,682),.93),
   "q23":(np.float32([(183,682),(302,668),(314,711),(196,727)]),[(180,700),(247,672),(313,690),(253,717),(238,717)],(168,665,320,752),.9)}
O=[]
for n,(tq,ins,(x0,y0,x1,y1),lum) in D.items():
    F=fr(f"old/{n}-khali.mp4"); H,W=F[0].shape[:2]; g0=cv2.cvtColor(F[0],cv2.COLOR_BGR2GRAY); k=np.zeros_like(g0); k[y0:y1,x0:x1]=1; p0=cv2.goodFeaturesToTrack(g0,120,.01,3,mask=k); T=np.eye(3); P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","16","-i","-","-c:v","libx264","-crf","6","-pix_fmt","yuv420p",f"clips/{n}.mp4"],stdin=subprocess.PIPE); A=[]
    p=p0.copy(); good=np.ones(len(p),bool); g=g0
    for i,f in enumerate(F):
        q=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
        if i:
            p2,st,_=cv2.calcOpticalFlowPyrLK(g,q,p,None,winSize=(21,21)); back,_,_=cv2.calcOpticalFlowPyrLK(q,g,p2,None,winSize=(21,21)); good&=(st[:,0]==1)&(np.linalg.norm(back-p,axis=2)[:,0]<1); p=p2; g=q
            M,_=cv2.estimateAffinePartial2D(p0[good],p[good],ransacReprojThreshold=1.5); T=np.vstack([M,[0,0,1]])
        A.append((T.copy(),good.sum()))
    TT=np.array([a[0] for a in A]); w=np.exp(-np.arange(-4,5)**2/6.); w/=w.sum(); TS=np.stack([np.stack([np.convolve(np.pad(TT[:,r,c],4,mode="reflect",reflect_type="odd"),w,"valid") for c in range(3)],-1) for r in range(3)],1)
    print(n,"points left",A[-1][1],"scale",TS[-1][0,0])
    for i,f in enumerate(F):
        up=cv2.resize(f,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC).astype(np.float32); Z=np.diag([K,K,1.]); G=Z@TS[i]@cv2.getPerspectiveTransform(SQ,tq)@np.linalg.inv(Z)
        a=cv2.warpPerspective(m,G,(W*K,H*K)); c=cv2.warpPerspective(src,G,(W*K,H*K)).astype(np.float32)*lum
        I=np.zeros_like(a); q=cv2.perspectiveTransform(np.float32([ins]),Z@TS[i])[0]; cv2.fillPoly(I,[np.int32(q)],1.); I=cv2.GaussianBlur(I,(0,0),2.5); a=a*I
        sh=cv2.GaussianBlur(np.roll(a,(3*K,-1*K),(0,1)),(0,0),2.5*K)*I*.45; up=up*(1-sh[...,None]); o=up*(1-a[...,None])+c*a[...,None]; o=np.clip(cv2.resize(o,(W,H),interpolation=cv2.INTER_AREA),0,255).astype(np.uint8); P.stdin.write(o.tobytes())
        if i in(0,16,32,48): 
            cx,cy=(q.mean(0)/K).astype(int); y=min(cy-70,H-160); O.append(cv2.resize(o[y:y+150,max(0,cx-110):max(0,cx-110)+220],(550,375),interpolation=cv2.INTER_CUBIC))
    P.stdin.close(); P.wait()
cv2.imwrite("box.png",np.vstack([np.hstack(O[:4]),np.hstack(O[4:])]))
