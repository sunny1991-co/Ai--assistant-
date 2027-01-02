import cv2,numpy as np,subprocess,sys
def go(name,t0,d,H):
    v=cv2.VideoCapture("raw3/xw-exact1.webm.mp4"); fps=30000/1001; v.set(1,int(t0*fps)); F=[];C=[]
    for i in range(int(d*fps)):
        ok,f=v.read()
        if not ok: break
        g=cv2.GaussianBlur(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(9,9),0); m=(g<70).astype(np.uint8); m[:, :int(1920*.40)]=0; m[:int(1080*.09)]=0; m[int(1080*.88):]=0; m[:,int(1920*.86):]=0
        n,l,s,c=cv2.connectedComponentsWithStats(m); k=[j for j in range(1,n) if 2500<s[j,4]<40000]
        F.append(f); C.append(tuple(c[max(k,key=lambda j:s[j,4])]) if k else (C[-1] if C else (1300,540)))
    C=np.array(C); K=45; p=np.pad(C,((K,K),(0,0)),"edge"); C=np.stack([np.convolve(p[:,q],np.hanning(2*K+1)/np.hanning(2*K+1).sum(),"valid") for q in (0,1)],1)
    W=int(H*9/16); P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r","30","-i","-","-c:v","libx264","-crf","14","-pix_fmt","yuv420p",f"film/clips/{name}.mp4"],stdin=subprocess.PIPE)
    for f,(x,y) in zip(F,C):
        x=np.clip(x,W/2,1920-W/2); y=np.clip(y+H*.13,H/2,1080-H/2); o=cv2.getRectSubPix(f,(W,H),(float(x),float(y))); o=cv2.resize(o,(1080,1920),interpolation=cv2.INTER_LANCZOS4); P.stdin.write(cv2.addWeighted(o,1.35,cv2.GaussianBlur(o,(0,0),3),-.35,0).tobytes())
    P.stdin.close(); P.wait(); print(name,len(F))
go("h0",52.0,3.6,560); go("h1",56.3,3.6,560); go("h2",4.6,3.4,500)
