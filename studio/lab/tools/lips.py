"""lips.py: in a real motion clip the mouth follows our words. The mouth is found in every frame (free MediaPipe face model), the jaw is moved to the opening the letters ask for.
say(src,dst,box,op): box=(x0,y0,x1,y1) part of the picture (0..1) where the speaker stays; op = opening 0..1 per frame, None/<0 = leave the clip's own mouth."""
import os,subprocess,cv2,numpy as np
MODEL=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../mp/face.task")
def frames(src):
    c=cv2.VideoCapture(src); r=[]
    while 1:
        ok,f=c.read()
        if not ok: return r
        r.append(f)
def find(fr,box):
    import mediapipe as mp; from mediapipe.tasks import python as P; from mediapipe.tasks.python import vision as V
    L=V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=P.BaseOptions(model_asset_path=MODEL),num_faces=1,min_face_detection_confidence=.12,min_face_presence_confidence=.12))
    H,W=fr[0].shape[:2]; x0,y0,x1,y1=int(box[0]*W),int(box[1]*H),int(box[2]*W),int(box[3]*H); IDX=(61,291,13,14,152,0,17,1); R=np.full((len(fr),len(IDX),2),np.nan)
    for i,f in enumerate(fr):
        c=np.ascontiguousarray(f[y0:y1,x0:x1,::-1]); q=L.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=c)).face_landmarks
        if q: R[i]=[(q[0][k].x*(x1-x0)+x0,q[0][k].y*(y1-y0)+y0) for k in IDX]
    seen=float(np.mean(~np.isnan(R[:,0,0]))); n=np.arange(len(fr))
    if seen<.3: L.close(); return None,seen
    for k in range(len(IDX)):
        for a in (0,1): v=R[:,k,a]; g=~np.isnan(v); v=np.interp(n,n[g],v[g]); med=np.array([np.median(v[max(0,i-2):i+3]) for i in n]); R[:,k,a]=cv2.GaussianBlur(med.reshape(1,-1).astype(np.float32),(0,0),1.1)[0]
    L.close(); return R,seen
def say(src,dst,box,op,big=.42,dbg=False,keep=0.):       # keep: a laughing mouth never closes more than this part of itself
    fr=frames(src); R,seen=find(fr,box); H,W=fr[0].shape[:2]; print(src,"frames",len(fr),"face seen",round(seen,2))
    P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-an","-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
    for i,f in enumerate(fr):
        o=op[min(i,len(op)-1)] if op is not None else -1
        if R is not None and o>=0:
            a,b,up,lo,ch,_,_,nose=R[i]
            if a[0]>b[0]: a,b=b,a
            m=(a+b)/2; w=np.linalg.norm(b-a); wd=max(w,.55*np.linalg.norm(ch-nose)); ux=(b-a)/(w+1e-6); vy=np.array([-ux[1],ux[0]]); r=int(wd*2.6); X0,X1,Y0,Y1=max(0,int(m[0]-r)),min(W,int(m[0]+r)),max(0,int(m[1]-r)),min(H,int(m[1]+r))
            gx,gy=np.meshgrid(np.arange(X0,X1,dtype=np.float32),np.arange(Y0,Y1,dtype=np.float32)); dx,dy=gx-m[0],gy-m[1]; x=dx*ux[0]+dy*ux[1]; y=dx*vy[0]+dy*vy[1]
            yu,yl,yc=(up-m)@vy,(lo-m)@vy,(ch-m)@vy; g=max(0,yl-yu); G=max(o*big*wd,keep*g); d=G-g; hw=w/2*.96; p=np.sqrt(np.clip(1-(x/hw)**2,0,1)); U=yu*np.clip(1-(x/hw)**2,0,1); Lw=U+g*p; Ln=U+G*p
            jaw=np.exp(-np.abs(x/(1.15*wd))**3); under=np.clip((yc+.45*wd-y)/(.45*wd),0,1); under=under*under*(3-2*under); core=np.where(np.abs(x)<hw,p,0); near=np.exp(-np.clip(y-Ln,0,None)/(.35*wd)); sh=d*(core*near+jaw*.8*(1-near))*under      # near the lip it follows the mouth, lower down the whole chin moves
            sy=np.where(y>=Ln,np.maximum(y-sh,Lw),np.where(y>U,U+(y-U)*(g*p)/np.maximum(G*p,.3),y)); mx=(m[0]+x*ux[0]+sy*vy[0]).astype(np.float32); my=(m[1]+x*ux[1]+sy*vy[1]).astype(np.float32); out=cv2.remap(f,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            thin=np.clip(1-g/(.12*wd),0,1)
            if thin>0 and G>2:                                                      # the clip's mouth is closed here: dark inside, tongue, a little of the teeth
                s=np.clip((np.minimum(y-U,Ln-y))/1.4+.3,0,1)*(np.abs(x)<hw)*thin; v=np.clip((y-U)/np.maximum(G*p,1),0,1); lum=np.clip(f[max(0,int(up[1]-.35*wd)):int(up[1]-.1*wd),max(0,int(m[0]-.3*wd)):int(m[0]+.3*wd)].mean()/165,.4,1.05); ins=np.empty(out.shape,np.float32); ins[:]=(34,20,58)
                ins+=(np.clip((v-.5)/.35,0,1)*np.exp(-(x/(.55*hw))**2))[...,None]*np.array([62,58,135],np.float32); ins+=(np.clip((.28-v)/.1,0,1)*np.clip((G*p-5)/5,0,1)*np.exp(-(x/(.62*hw))**4))[...,None]*np.array([175,190,192],np.float32); out=out*(1-s[...,None])+np.clip(ins*lum,0,255)*s[...,None]
            e=np.minimum(np.minimum(gx-X0,X1-1-gx),np.minimum(gy-Y0,Y1-1-gy)); k=np.clip(e/14,0,1)[...,None]; f=f.copy(); f[Y0:Y1,X0:X1]=np.clip(f[Y0:Y1,X0:X1]*(1-k)+out*k,0,255)
            if dbg:
                for q in (a,b,up,lo,ch): cv2.circle(f,(int(q[0]),int(q[1])),4,(0,255,0),-1)
        P.stdin.write(f.astype(np.uint8).tobytes())
    P.stdin.close(); P.wait(); return seen
