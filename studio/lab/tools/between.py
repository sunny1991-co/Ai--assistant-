"""between.py IN OUT: 16 -> 30 frames a second. Every new picture is made from its two neighbours moved along the motion (DIS flow); where the two do not agree the nearer one alone is taken, so nobody gets a ghost head."""
import sys,cv2,numpy as np,subprocess
cv2.setNumThreads(1)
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
    w_=lambda im,fl,t: cv2.remap(im,gx+fl[...,0]*t,gy+fl[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    for k in range(n):
        p=k*f0/fps; i=min(int(p),len(F)-1); t=p-i
        if t<.04 or i==len(F)-1: P.stdin.write(F[i].tobytes()); continue
        if t>.96: P.stdin.write(F[i+1].tobytes()); continue
        if i!=last:
            a=d.calc(g[i],g[i+1],None); b=d.calc(g[i+1],g[i],None); a,b=[cv2.resize(cv2.GaussianBlur(z,(0,0),1.5),(W,H))*K for z in (a,b)]; last=i
        A=w_(F[i],a,-t).astype(np.float32); B=w_(F[i+1],b,-(1-t)).astype(np.float32); df=cv2.GaussianBlur(np.abs(A-B).mean(2),(0,0),5); bad=np.clip((df-9)/10,0,1)[...,None]                 # the two do not agree
        near=A if t<.5 else B; la,lb=cv2.GaussianBlur(A,(0,0),2),cv2.GaussianBlur(B,(0,0),2); o=(la*(1-t)+lb*t+(near-(la if t<.5 else lb)))*(1-bad)+near*bad; P.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
    P.stdin.close(); P.wait(); return n
if __name__=="__main__": print(go(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:5])))
