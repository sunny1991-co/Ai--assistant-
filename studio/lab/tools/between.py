"""between.py IN OUT: 16 -> 30 frames a second. Every new picture is made from its two neighbours moved along the motion (DIS flow); where the two do not agree the nearer one alone is taken, so nobody gets a ghost head."""
import sys,cv2,numpy as np,subprocess
cv2.setNumThreads(1)
def calm(a,p,q):      # where the motion of the whole neighbourhood explains the picture as well as the odd one does, the neighbourhood is right
    h,w=a.shape[:2]; x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32)); s=cv2.resize(a,(w//8,h//8),interpolation=cv2.INTER_AREA); m=np.dstack([cv2.medianBlur(cv2.medianBlur(s[...,c].copy(),5),5) for c in (0,1)]); m=cv2.GaussianBlur(cv2.resize(m,(w,h)),(0,0),4)
    err=lambda f:cv2.GaussianBlur(np.abs(cv2.remap(q,x+f[...,0],y+f[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)-p),(0,0),3)
    u=((np.hypot(*np.moveaxis(a-m,2,0))>1.5)&(err(m)<err(a)+2.5)).astype(np.float32); u=cv2.GaussianBlur(cv2.dilate(u,np.ones((5,5))),(0,0),2)[...,None]; return a*(1-u)+m*u
def mend(a,b):      # motion that does not come back to its start is no motion: the trusted motion round about takes its place (30 Dec: black blobs over the heads of three men)
    h,w=a.shape[:2]; x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32)); r=a+cv2.remap(b,x+a[...,0],y+a[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    ok=(np.hypot(r[...,0],r[...,1])<1.0).astype(np.float32); ok=cv2.erode(ok,np.ones((5,5))); q=a*ok[...,None]; out=a*ok[...,None]; got=ok.copy()
    for sg in (6,18,60):
        n=cv2.GaussianBlur(ok,(0,0),sg); m=cv2.GaussianBlur(q,(0,0),sg)/np.maximum(n,1e-4)[...,None]; use=np.clip((n-.03)/.1,0,1)*(1-got); out+=m*use[...,None]; got+=use
    return out
def go(src,dst,W=1080,H=1920,fps=30):
    c=cv2.VideoCapture(src); f0=c.get(5); F=[]
    while 1:
        ok,f=c.read()
        if not ok: break
        h,w=f.shape[:2]; s=max(W/w,H/h)
        if s!=1: f=cv2.resize(f,(round(w*s),round(h*s)),interpolation=cv2.INTER_LANCZOS4)
        h,w=f.shape[:2]; F.append(f[(h-H)//2:(h-H)//2+H,(w-W)//2:(w-W)//2+W].copy())
    P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-an","-c:v","libx264","-crf","11","-preset","veryfast","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); K=2; g=[cv2.cvtColor(cv2.resize(f,(W//K,H//K),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY) for f in F]; gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); last=-1; n=int((len(F)-1)/f0*fps)+1
    M={}
    def span(i,fl):      # a colour may only stand where one of the two real pictures has it close by
        if i not in M:
            M.clear(); r=int(np.clip(8+np.percentile(np.hypot(fl[...,0],fl[...,1]),98)*.6,8,44)); k=np.ones((r//2*2+1,)*2,np.uint8); q=[cv2.resize(z,(W//2,H//2),interpolation=cv2.INTER_AREA) for z in (F[i],F[i+1])]; lo=np.minimum(*[cv2.erode(z,k) for z in q]); hi=np.maximum(*[cv2.dilate(z,k) for z in q]); M[i]=[cv2.resize(z,(W,H)).astype(np.float32) for z in (lo,hi)]
        return M[i]
    w_=lambda im,fl,t: cv2.remap(im,gx+fl[...,0]*t,gy+fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    for k in range(n):
        p=k*f0/fps; i=min(int(p),len(F)-1); t=p-i
        if t<.04 or i==len(F)-1: P.stdin.write(F[i].tobytes()); continue
        if t>.96: P.stdin.write(F[i+1].tobytes()); continue
        if i!=last:
            a=d.calc(g[i],g[i+1],None); b=d.calc(g[i+1],g[i],None); a,b=calm(a,g[i],g[i+1]),calm(b,g[i+1],g[i]); a,b=mend(a,b),mend(b,a); a,b=[cv2.resize(cv2.GaussianBlur(z,(0,0),1.5),(W,H))*K for z in (a,b)]; last=i
        A=w_(F[i],a,-t).astype(np.float32); B=w_(F[i+1],b,-(1-t)).astype(np.float32); df=cv2.GaussianBlur(np.abs(A-B).mean(2),(0,0),5); bad=np.clip((df-9)/10,0,1)[...,None]                 # the two do not agree
        lo,hi=span(i,a); A,B=np.clip(A,lo,hi),np.clip(B,lo,hi)
        near=A if t<.5 else B; la,lb=cv2.GaussianBlur(A,(0,0),2),cv2.GaussianBlur(B,(0,0),2); o=(la*(1-t)+lb*t+(near-(la if t<.5 else lb)))*(1-bad)+near*bad; P.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
    P.stdin.close(); P.wait(); return n
if __name__=="__main__": print(go(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:5])))
