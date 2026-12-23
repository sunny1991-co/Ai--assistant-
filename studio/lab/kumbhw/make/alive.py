"""alive(picture, seconds, kind, dst): a still picture made alive by code: camera, falling light, mist, flame, stars."""
import cv2,numpy as np,subprocess
W,H,FPS=1080,1920,25
def noise(rng,w,h,cells):
    x=rng.random((cells*2,cells*2)).astype(np.float32); return cv2.resize(x,(w,h),interpolation=cv2.INTER_CUBIC)
def alive(src,sec,kind,dst,zoom=(1.03,1.15),focus=(.5,.36)):
    im=cv2.imread(src); im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32); n=round(sec*FPS); rng=np.random.default_rng(7+kind)
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
    w,h=W//2,H//2; N={0:260,3:110,5:34}.get(kind,0); P=rng.random((N,4))
    gray=cv2.cvtColor(np.clip(im,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32); hp=np.clip(gray-cv2.GaussianBlur(gray,(0,0),9)-14,0,90)/90
    mist=noise(rng,w*2,h,7) if kind==4 else None; mist2=noise(rng,w*2,h,4) if kind==4 else None
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32); phase=noise(rng,W,H,60)*40
    glow=lambda x,y,r:np.exp(-(((xx-x*w)**2+(yy-y*h)**2)/(2*(r*w)**2)))
    G={1:glow(.51,.17,.20),2:glow(.52,.51,.22),5:glow(.50,.63,.30),6:glow(.515,.33,.36)}.get(kind)
    src0=im.copy()
    for f in range(n):
        t=f/FPS; L=np.zeros((h,w,3),np.float32); fr=src0
        if kind in(0,1,2,6,7):       # stars and water glitter: small bright points breathe
            area=hp.copy()
            if kind==0: area[int(.62*H):]=0
            if kind==1: area[:int(.70*H)]*=.0
            if kind==7: area[int(.24*H):]=0
            if kind==6: area[int(.30*H):]=0
            fr=fr*(1+(area*np.sin(t*(7 if kind==1 else 4)+phase)*.75)[:,:,None])
        if kind==1:                # the river moves
            Y=np.arange(H,dtype=np.float32); mx=np.tile(np.arange(W,dtype=np.float32),(H,1)); my=np.tile(Y[:,None],(1,W)); k=np.clip((Y-.72*H)/(.06*H),0,1)[:,None]
            mx=mx+k*5*np.sin(Y[:,None]/13+t*4)+k*2.5*np.sin(mx/50+t*3); fr=cv2.remap(fr.astype(np.float32),mx.astype(np.float32),my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        if kind==0:
            for a,b,c,d in P:
                u=(a+t*(.35+.25*b))%1; x=.60+.045*u+(c-.5)*(.02+.17*u); y=.465+.40*u*u*.6+.40*u*.4; q=.35+.65*abs(np.sin(9*t+20*d)); s=1 if d<.75 else 2
                cv2.circle(L,(int(x*w),int(y*h)),s,(255*q,215*q,120*q),-1,cv2.LINE_AA)
        if kind==3:
            for a,b,c,d in P:
                x=(a+.02*t*(b-.3)+.01*np.sin(t+9*c))%1; y=(b-.018*t*(.4+c))%1; q=(.25+.5*abs(np.sin(1.3*t+9*d)))*(.4+.6*c); cv2.circle(L,(int(x*w),int(y*h)),1 if d<.8 else 2,(110*q,190*q,255*q),-1,cv2.LINE_AA)
        if kind==5:
            for a,b,c,d in P:
                x=.05+.9*a+.03*np.sin(.9*t+9*c); y=.12+.7*b+.02*np.cos(1.1*t+9*d); q=max(0,np.sin(1.8*t+20*d))**2; cv2.circle(L,(int(x*w),int(y*h)),3,(70*q,220*q,255*q),-1,cv2.LINE_AA)
        if N: L=L+cv2.GaussianBlur(L,(0,0),5)*2.2
        if kind==4:
            s=int(t*16); m=(.6*mist[:,s:s+w]+.4*mist2[:,2*s:2*s+w]); m=np.clip(m-.38,0,1)*np.clip((yy/h-.22)/.25,0,1)*1.0; m*=(1-.62*np.exp(-(((xx-.52*w)/(.17*w))**2+((yy-.60*h)/(.20*h))**2))); L+=m[:,:,None]*np.array([190,180,170],np.float32)*.55
        if G is not None:
            fl={1:.10+.05*np.sin(t*1.5),2:.20+.16*np.sin(t*2.2),5:.16+.10*np.sin(t*11)+.06*np.sin(t*17.3),6:.13+.09*np.sin(t*1.8)}[kind]
            L+=(G*fl)[:,:,None]*np.array({1:(255,225,200),2:(200,215,255),5:(60,150,255),6:(90,190,255)}[kind],np.float32)
        fr=fr.astype(np.float32); LL=cv2.resize(L,(W,H),interpolation=cv2.INTER_LINEAR); fr=255-(255-np.clip(fr,0,255))*(255-np.clip(LL,0,255))/255
        e=f/max(1,n-1); e=1-(1-e)**1.7; a,b=zoom; z=a+(b-a)*e; cx,cy=focus[0]*W,focus[1]*H
        M=np.float32([[z,0,cx-z*cx],[0,z,cy-z*cy+(130 if kind==1 else 0)]]); fr=cv2.warpAffine(fr,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        p.stdin.write(np.clip(fr,0,255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
if __name__=="__main__":
    import sys; alive(sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),sys.argv[4],zoom=tuple(float(x) for x in sys.argv[5].split(',')))
