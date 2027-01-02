"""The Peepal lamp Short, 1080x1920. python peepal_short.py CLIPDIR VOICE MUSIC OUTDIR [still]
CLIPDIR/30/pdN.mp4 = 1108x1920 clips at 30 frames (srx.py, then between.py); with "still" the pictures of day/p stand in, only to look at cuts and captions."""
import sys,subprocess,cv2,numpy as np,os
from PIL import Image,ImageDraw,ImageFont
C,V,M,O=sys.argv[1:5]; ST="still" in sys.argv; H=os.path.dirname(os.path.abspath(__file__)); X,Y,FPS,D=1080,1920,30,58.4
# start, clip, from second, speed, zoom from-to, centre x from-to, centre y
E=[(0,"pd1",0,.87,1.0,1.1,.5,.52,.62),(4.5,"pd9",0,1,1.0,1.12,.5,.5,.6),(8.3,"pd2",0,.87,1.0,1.08,.5,.5,.6),(12.9,"pd10",0,.85,1.12,1.0,.45,.5,.6),
(17.6,"pd3",1.5,.5,1.3,1.38,.49,.48,.68),(21.2,"pd3",0,.78,1.0,1.05,.5,.5,.4),(24.1,"pd4",0,1,1.0,1.1,.5,.5,.6),(27.5,"pd5",0,1,1.0,1.06,.5,.5,.5),(30.3,"pd12",0,1,1.0,1.12,.5,.5,.3),
(33.1,"pd6",0,1,1.06,1.16,.5,.5,.5),(35.5,"pd13",0,1,1.0,1.08,.5,.5,.5),(37.9,"pd8",0,.45,1.0,1.06,.5,.5,.4),(41.2,"pd3",0,.8,2.3,2.45,.53,.53,.2),(43.1,"pd15",1.1,.36,2.1,2.06,.57,.57,.8),
(46.5,"pd14",0,1,1.0,1.1,.5,.5,.6),(50.1,"pd7",0,.92,1.0,1.12,.5,.5,.66),(54.4,"pd1",.4,.88,1.15,1.0,.52,.5,.66)]
T=[(0,"शनिवार की शाम"),(.94,"पीपल के नीचे|दीया जलाते हैं?"),(3.05,"एक गलती|*कभी मत करना*"),(5.25,"पर पहले सुनिए"),(6.28,"ये दीया|*जलता क्यों है*"),
(8.3,"एक बालक था"),(9.25,"*पिप्पलाद*"),(10.28,"महर्षि दधीचि|का बेटा"),(12.35,"माँ-बाप बचपन में ही|चले गए"),(14.1,"पीपल के नीचे पला"),(15.45,"पीपल के फल|खाकर बड़ा हुआ"),
(17.75,"एक दिन उसने पूछा"),(18.9,"मेरे साथ ही|*ऐसा क्यों हुआ?*"),(21.2,"जवाब मिला"),(22.2,"ये *शनि की दशा* थी"),
(24.15,"बालक ने|*कठोर तप* किया"),(26.3,"इतना कठोर, कि"),(27.6,"स्वयं *शनिदेव* को"),(28.75,"सामने आना पड़ा"),(30.4,"तब शनिदेव ने|*वचन* दिया"),(32.3,"जो शनिवार को|पीपल की सेवा करेगा"),
(34.25,"उसे मैं कष्ट|*नहीं दूँगा*"),(35.6,"मान्यता है"),(36.45,"तभी से ये|दीया जलता है"),(37.95,"*कुंभ राशि* वालों"),(39.05,"आपके तो स्वामी ही|*शनिदेव* हैं"),
(41.3,"साढ़ेसाती का|*आख़िरी दौर*"),(43.2,"ये दीया|आपके लिए"),(44.95,"और भी *ख़ास*|माना जाता है"),(46.55,"अब *वो गलती*"),(47.9,"जड़ से सटाकर|*मत रखिए*"),(50.1,"पेड़ जल सकता है"),
(51.15,"*ज़रा हटकर* रखिए"),(52.3,"सूरज ढलने के बाद"),(53.4,"*सरसों के तेल* का"),(55.0,"ये दीया किसके लिए|जलाएँगे?"),(56.7,"*नीचे लिखिए*")]
F="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
def cap(s):
    z=92; L=s.split("|")
    while 1:
        f=ImageFont.truetype(F,z); parts=[[(p,i%2) for i,p in enumerate(l.split("*")) if p] for l in L]; w=max(sum(f.getlength(p) for p,_ in l) for l in parts)
        if w<900: break
        z-=3
    im=Image.new("RGBA",(X,int(z*1.5*len(L))+60)); d=ImageDraw.Draw(im)
    for pas in (0,1):
        for r,l in enumerate(parts):
            x=(X-sum(f.getlength(p) for p,_ in l))/2
            for p,g in l:
                if pas: d.text((x,10+r*z*1.42),p,font=f,fill=(255,214,70) if g else (255,255,255),stroke_width=7,stroke_fill=(10,8,20))
                else: d.text((x+3,16+r*z*1.42),p,font=f,fill=(0,0,0,150),stroke_width=12,stroke_fill=(0,0,0,110))
                x+=f.getlength(p)
    return np.array(im).astype(np.float32)
CA=[(a,(T[i+1][0] if i+1<len(T) else D-.3),cap(s)) for i,(a,s) in enumerate(T)]
LOW={"pd15":430,"pd8":1190,"pd9":930,"pd2":960,"pd10":1040,"pd4":900,"pd6":1300,"pd13":640,"pd14":860,"pd7":860}      # lower edge of the caption: never over a face or the lamp
def load(c):
    if ST: return [cv2.resize(cv2.imdecode(np.fromfile(f"{H}/../day/p/{c}.webp",np.uint8),1),(1108,1970))[25:1945]]*125
    v=cv2.VideoCapture(f"{C}/30/{c}.mp4"); L=[]
    while 1:
        ok,f=v.read()
        if not ok: return L
        L.append(f)
os.makedirs(O,exist_ok=True); P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{X}x{Y}","-r",str(FPS),"-i","-","-i",V,"-stream_loop","-1","-i",M,"-filter_complex",
 f"[1:a]aresample=48000,apad,atrim=0:{D},asplit[a][k];[2:a]atrim=0:{D},volume=-22dB,afade=t=in:d=0.5,afade=t=out:st={D-1.2}:d=1.2[m];[a][m]amix=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o];[k]anullsink","-map","0:v","-map","[o]","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-t",str(D),"-movflags","+faststart",O+"/peepal-short.mp4"],stdin=subprocess.PIPE)
for i,(a,c,s,sp,z0,z1,x0,x1,cy) in enumerate(E):
    b=E[i+1][0] if i+1<len(E) else D; L=load(c); f0,f1=round(a*FPS),round(b*FPS); last=s*FPS+(f1-f0-1)*sp
    print(c,"needs",round(last),"has",len(L),"SHORT" if last>len(L)-1 else "",flush=True); h,w=L[0].shape[:2]
    for n in range(f0,f1):
        u=(n-f0)/max(1,f1-f0-1); q=min(len(L)-1.001,s*FPS+(n-f0)*sp); z=(z0+(z1-z0)*u)*Y/h; hx,hy=X/2/z,Y/2/z; cx=min(max((x0+(x1-x0)*u)*w,hx),w-hx); y=min(max(cy*h,hy),h-hy)
        im=cv2.warpAffine(L[round(q)],np.float32([[z,0,X/2-cx*z],[0,z,Y/2-y*z]]),(X,Y),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); t=n/FPS
        for p,e,g in CA:
            if p<=t<e: al=min(1,(t-p)/.1+.3); yb=LOW.get(c,1270); y0=yb-g.shape[0]; A=g[...,3:]/255*al; im[y0:yb]=im[y0:yb]*(1-A)+g[...,2::-1]*A
        P.stdin.write(im.clip(0,255).astype(np.uint8).tobytes())
P.stdin.close(); P.wait()
