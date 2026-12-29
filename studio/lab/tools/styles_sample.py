import cv2,sys,subprocess,numpy as np
sys.path.insert(0,"/home/user/Ai--assistant-/studio/lab/tools"); import painted as P
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1); rng=np.random.default_rng(5)
fine=cv2.GaussianBlur(rng.normal(0,1,(1080,1920)).astype(np.float32),(0,0),1.0); fine/=fine.std(); wash=cv2.GaussianBlur(rng.normal(0,1,(270,480)).astype(np.float32),(0,0),9); wash=cv2.resize(wash/wash.std(),(1920,1080),interpolation=cv2.INTER_CUBIC)
yy,xx=np.mgrid[0:1080,0:1920].astype(np.float32); edge=np.minimum(np.minimum(xx,1919-xx),np.minimum(yy,1079-yy)); FR=1/(1+np.exp(-(edge-46-26*wash)/7))[...,None]          # torn soft paper edge
up=lambda a:cv2.resize(a,(1920,1080),interpolation=cv2.INTER_CUBIC)
def base(f):
    g=cv2.resize(f,(1280,720),interpolation=cv2.INTER_AREA)
    for _ in range(4): g=cv2.bilateralFilter(g,9,26,9)
    return g
def lines(g,p,t=.985,s1=1.1,s2=2.3):
    y=cv2.cvtColor(g,cv2.COLOR_BGR2GRAY).astype(np.float32); d=cv2.GaussianBlur(y,(0,0),s1)-t*cv2.GaussianBlur(y,(0,0),s2); return cv2.GaussianBlur(np.where(d>0,1,1+np.tanh(p*d)).astype(np.float32),(0,0),.6)
def sepia(f):
    o=P.paint(f).astype(np.float32); m=o.mean(2,keepdims=True); return np.clip((m+(o-m)*.42)*np.array([.74,.95,1.08])+np.array([6,8,10]),0,255)
def water(f):
    g=base(f); k=cv2.edgePreservingFilter(g,flags=1,sigma_s=40,sigma_r=.45).astype(np.float32); k=up(k); m=k.mean(2,keepdims=True); k=m+(k-m)*1.15; k=255-(255-k)*.74; k*=(1+.055*wash+.03*fine)[...,None]; e=up(lines(g,.10)); k*=np.clip(e,.45,1)[...,None]; pap=np.array([226,240,247],np.float32)*(1+.02*fine)[...,None]; return np.clip(k*FR+pap*(1-FR),0,255)
def pencil(f):
    g=base(f); y=cv2.cvtColor(g,cv2.COLOR_BGR2GRAY); inv=cv2.GaussianBlur(255-y,(0,0),13); d=np.minimum(255,y.astype(np.float32)*255/np.maximum(1,255-inv.astype(np.float32))); d=.62*d+.38*y; d=up(d)*np.clip(up(lines(g,.22)),.12,1); h=np.sin((xx+yy)*.55)*np.clip((150-up(y.astype(np.float32)))/150,0,1)*20; d=np.clip(d+h+7*fine,0,255)/255; return np.clip(d[...,None]*np.array([214,232,240])+(1-d[...,None])*np.array([38,42,48]),0,255)
def comic(f):
    g=base(f); k=cv2.edgePreservingFilter(g,flags=1,sigma_s=24,sigma_r=.35); h=cv2.cvtColor(k,cv2.COLOR_BGR2HSV).astype(np.float32); v=h[...,2]; s=52.; h[...,2]=np.clip((np.floor(v/s)+.5+.5*np.tanh(6*(v/s-np.floor(v/s)-.5)))*s+8,0,255); h[...,1]=np.clip(h[...,1]*1.3,0,235); k=up(cv2.cvtColor(h.astype(np.uint8),cv2.COLOR_HSV2BGR).astype(np.float32)); y=up(cv2.cvtColor(g,cv2.COLOR_BGR2GRAY).astype(np.float32)); dot=np.sin((xx+yy)*.42)*np.sin((xx-yy)*.42); k*=np.where(dot>.15+y/150,.72,1)[...,None]; return np.clip(k*np.clip(up(lines(g,.3,.98,1.3,2.8)),.04,1)[...,None],0,255)
def bw(f):
    y=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).astype(np.float32); y=255*np.clip((y/255-.04)/.92,0,1)**1.05; r=np.hypot((xx-960)/1100,(yy-540)/700); y=y*np.clip(1.12-.5*r**2,.25,1)+rng.normal(0,1)*1.6+np.roll(fine,int(rng.integers(0,1900)),1)*9; return np.repeat(np.clip(y,0,255)[...,None],3,2)
S=[("0","Asli jaisa (abhi)",lambda f:f),("1","Rangeen chitra",P.paint),("2","Bhoora purana chitra (AniMoney jaisa)",sepia),("3","Paani ke rang (watercolour)",water),("4","Pencil sketch",pencil),("5","Comic kitab",comic),("6","Black & White cinema",bw)]
if __name__=="__main__":
    i=int(sys.argv[1]); n,t,fn=S[i]; T=float(sys.argv[2]); clips=sys.argv[3:]; F=ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-MediumItalic.otf",44)
    lab=Image.new("RGB",(1920,1080)); d=ImageDraw.Draw(lab); w=d.textlength(f"{n}. {t}",font=F); a=np.zeros((1080,1920,3),np.uint8); d.rectangle((40,36,76+w,112),fill=(20,20,20)); d.text((58,42),f"{n}. {t}",font=F,fill=(255,255,255)); L=np.array(lab)[36:113,40:int(77+w)]
    o=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1920x1080","-r","20","-i","-","-c:v","libx264","-crf","17","-preset","veryfast","-threads","1","-pix_fmt","yuv420p",f"st{n}.mp4"],stdin=subprocess.PIPE)
    for c in clips:
        P.paint.__defaults__[0][0]=None; r=subprocess.run(["ffmpeg","-v","error","-i",c,"-t",str(T),"-vf","fps=20,scale=1920:1080","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout; r=np.frombuffer(r,np.uint8).reshape(-1,1080,1920,3)
        for f in r: x=np.array(fn(f)).astype(np.uint8).copy(); x[36:113,40:int(77+w)]=L[:,:,::-1]; o.stdin.write(x.tobytes())
    o.stdin.close(); o.wait()
