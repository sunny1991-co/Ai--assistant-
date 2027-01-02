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
def say(src,dst,box,op,big=.35,dbg=False,keep=0.,clean=False,low=0.):       # low: the clip's own lower lip lies this much deeper than the finder says; keep: a laughing mouth never closes more than this part of itself
    WD=None
    if op is not None and np.ndim(op)==2: op,WD=op              # second row: how wide the lips are for this letter (o, u round and narrow; ee wide)
    fr=frames(src); R,seen=find(fr,box); H,W=fr[0].shape[:2]; print(src,"frames",len(fr),"face seen",round(seen,2))
    P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-an","-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
    for i,f in enumerate(fr):
        o=op[min(i,len(op)-1)] if op is not None else -1
        if R is not None and o>=0:
            a,b,up,lo,ch,_,_,nose=R[i]
            if a[0]>b[0]: a,b=b,a
            m=(a+b)/2; w=np.linalg.norm(b-a); wd=max(w,.55*np.linalg.norm(ch-nose)); ux=(b-a)/(w+1e-6); vy=np.array([-ux[1],ux[0]]); r=int(wd*2.6); X0,X1,Y0,Y1=max(0,int(m[0]-r)),min(W,int(m[0]+r)),max(0,int(m[1]-r)),min(H,int(m[1]+r))
            gx,gy=np.meshgrid(np.arange(X0,X1,dtype=np.float32),np.arange(Y0,Y1,dtype=np.float32)); dx,dy=gx-m[0],gy-m[1]; x=dx*ux[0]+dy*ux[1]; y=dx*vy[0]+dy*vy[1]
            if WD is not None:
                k=1-(1-float(WD[min(i,len(WD)-1)]))*min(1,o*3.2)*.6; yu0=(up-m)@vy; yl0=(lo-m)@vy+o*big*wd
                x=x*(1+(1/k-1)*np.exp(-(np.abs(x)/(.6*wd))**4)*np.exp(-(np.clip(yu0-y,0,None)/(.16*wd))**2-(np.clip(y-yl0,0,None)/(.2*wd))**2)).astype(np.float32)          # the cheeks stay, the lips come together
            if clean:                     # the clip's own wide open mouth does not fit our letters: it is taken off the face first, then ours is drawn
                pt=f[Y0:Y1,X0:X1].copy(); ell=lambda c,rx_,ry_:((x/(rx_*wd))**2+((y-c)/(ry_*wd))**2)
                c0=.05*wd; lab=cv2.cvtColor(pt,cv2.COLOR_BGR2LAB).astype(np.float32); E1=ell(c0,.57,.36)<1; ring=(ell(c0,.7,.5)<1)&~E1; rg=lab[ring] if ring.sum()>50 else lab[E1]; rg=rg[rg[:,0]>=np.percentile(rg[:,0],55)]; sk=np.median(rg,0)
                dl=lab-sk; far=(np.sqrt((dl[...,0]*.7)**2+(dl[...,1]*1.6)**2+(dl[...,2]*1.6)**2)>21)&E1; mk=cv2.dilate(cv2.morphologyEx(far.astype(np.uint8)*255,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)),np.ones((13,13),np.uint8))
                h_,w_=pt.shape[:2]; lo_=cv2.resize(pt,(w_//4,h_//4),interpolation=cv2.INTER_AREA); ml=cv2.resize(mk,(w_//4,h_//4),interpolation=cv2.INTER_NEAREST); dk=np.sqrt(((cv2.cvtColor(lo_,cv2.COLOR_BGR2LAB).astype(np.float32)-sk)**2).sum(2))>42; lo_[dk&(ml==0)]=cv2.cvtColor(sk.astype(np.uint8).reshape(1,1,3),cv2.COLOR_LAB2BGR)[0,0]; lo_=cv2.inpaint(lo_,ml,5,cv2.INPAINT_TELEA); lo_=cv2.resize(cv2.GaussianBlur(lo_,(0,0),2.2),(w_,h_),interpolation=cv2.INTER_CUBIC); al=cv2.GaussianBlur(mk,(0,0),3.5)[...,None]/255.
                f=f.copy(); f[Y0:Y1,X0:X1]=np.clip(pt*(1-al)+lo_*al,0,255); lo=up=m-vy*(.05*wd)
            if low: lo=lo+vy*low*wd
            yu,yl,yc=(up-m)@vy,(lo-m)@vy,(ch-m)@vy; g=max(0,yl-yu); G=max(o*big*wd,keep*g); d=G-g; hw=w/2*.96; p=np.sqrt(np.clip(1-(x/hw)**2,0,1)); U=yu*np.clip(1-(x/hw)**2,0,1); Lw=U+g*p; Ln=U+G*p
            jaw=np.exp(-np.abs(x/(1.15*wd))**3); under=np.clip((yc+.45*wd-y)/(.45*wd),0,1); under=under*under*(3-2*under); core=np.where(np.abs(x)<hw,p,0); near=np.exp(-np.clip(y-Ln,0,None)/(.35*wd)); sh=d*(core*near+jaw*.8*(1-near))*under      # near the lip it follows the mouth, lower down the whole chin moves
            sy=np.where(y>=Ln,np.maximum(y-sh,Lw),np.where(y>U,U+(y-U)*(g*p)/np.maximum(G*p,.3),y)); mx=(m[0]+x*ux[0]+sy*vy[0]).astype(np.float32); my=(m[1]+x*ux[1]+sy*vy[1]).astype(np.float32); out=cv2.remap(f,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            wide=float(np.clip((G-1.5)/1.5,0,1))        # owner, 26 Dec: an opened mouth was a smear (stretched lips and teeth); its inside is now drawn, sharp
            s=np.zeros(x.shape,np.float32)
            if wide>0:
                hw2=w/2*.99; p2=np.sqrt(np.clip(1-(x/hw2)**2,0,1)); T0=yu*np.clip(1-(x/hw2)**2,0,1); B0=T0+G*p2; aa=lambda q:np.clip(q+.5,0,1); s=aa(np.minimum(y-T0,B0-y))*(np.abs(x)<hw2)*wide
                ry,rx=max(1,int(.35*wd)),max(1,int(.3*wd)); q=int(.12*wd)+2; lum=np.clip(np.percentile(f[max(0,int(nose[1])-q):int(nose[1])+q,max(0,int(nose[0])-q):int(nose[0])+q],70)/185,.45,1.08); v=np.clip((y-T0)/np.maximum(G*p2,1),0,1); u=x/hw2
                ins=np.empty(out.shape,np.float32); ins[:]=(26,22,62); ins*=(.72+.5*v)[...,None]                                       # warm dark throat, a little lighter below
                tg=aa((1-np.sqrt((x/(.66*hw2))**2+((y-(yu+G*1.02))/max(1,.42*G))**2))*.3*max(6,G)); col=np.array([88,86,186],np.float32)*(.8+.3*np.exp(-((y-(yu+G*.72))/max(1,.16*G))**2-(x/(.4*hw2))**2))[...,None]; ins=ins*(1-tg[...,None])+col*tg[...,None]
                th=min(.34*G,.16*wd)*np.clip(1-(np.abs(u)/.86)**4,0,1)**.5; tt=aa(T0+th-y)*(np.abs(u)<.86)*np.clip((G-6)/6,0,1); tc=np.array([206,220,226],np.float32)*(1-.2*np.abs(u)**2)[...,None]*(.86+.14*np.clip((y-T0)/np.maximum(th,1),0,1))[...,None]; ins=ins*(1-tt[...,None])+tc*tt[...,None]
                ins*=(1-.3*np.exp(-np.clip(y-T0,0,None)/(.03*wd+1)))[...,None]; out=out*(1-s[...,None])+np.clip(ins*lum,0,255)*s[...,None]
                lu,ll=.05*wd,.10*wd; q2=np.clip(1-np.abs(u)**2.2,0,1)**.5*(np.abs(u)<1); sm=lambda z:np.clip(z,0,1)**2*(3-2*np.clip(z,0,1))
                band=np.where(y<T0,sm(1-(T0-y-lu*q2*.55)/(lu*.6+1)),np.where(y>B0,sm(1-(y-B0-ll*q2*.6)/(ll*.5+1)),0))*q2*wide*.62*(1-s)                       # the lips themselves: a soft rose edge, so the mouth has a clean shape
                out=out*(1-band[...,None]*(1-np.array([.66,.60,.84],np.float32)))
                rim=np.exp(-((y-B0-.035*wd)/(.03*wd))**2)*p2*wide*.10; out=out*(1+rim[...,None])                                      # light on the lower lip
            bl=cv2.GaussianBlur(out,(0,0),max(1.2,.018*wd)); near_=np.exp(-((x/(1.5*wd))**4+(np.clip(y+.3*wd,None,0)/(.5*wd))**2+(np.clip(y-yc,0,None)/(.3*wd))**2))*(1-s*.6)          # moved skin (lips, chin) loses its fine lines: they are given back
            out=out+np.clip(out-bl,-14,14)*(.75*near_)[...,None]
            if clean and wide<1: ln=np.exp(-((y-U)/(.018*wd+1))**2)*p**.5*(1-wide)*(np.abs(x)<hw); out=out*(1-ln[...,None]*np.array([.62,.58,.42],np.float32))                    # closed: one clean line
            e=np.minimum(np.minimum(gx-X0,X1-1-gx),np.minimum(gy-Y0,Y1-1-gy)); k=np.clip(e/14,0,1)[...,None]; f=f.copy(); f[Y0:Y1,X0:X1]=np.clip(f[Y0:Y1,X0:X1]*(1-k)+out*k,0,255)
            if dbg:
                for q in (a,b,up,lo,ch): cv2.circle(f,(int(q[0]),int(q[1])),4,(0,255,0),-1)
        P.stdin.write(f.astype(np.uint8).tobytes())
    P.stdin.close(); P.wait(); return seen
