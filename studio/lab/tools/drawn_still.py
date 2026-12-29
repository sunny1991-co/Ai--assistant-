import cv2,numpy as np,subprocess
from PIL import Image,ImageDraw,ImageFont
import re
F=ImageFont.truetype(re.search(r'truetype\("([^"]+)"',open("styles.py").read())[1],44); t="7. Shuru se bana chitra + chalta camera"
im=Image.new("RGB",(1400,77),(20,20,20)); d=ImageDraw.Draw(im); w=int(d.textlength(t,font=F)); d.text((18,6),t,font=F,fill=(255,255,255)); L=np.array(im)[:,:w+36]
o=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1920x1080","-r","20","-i","-","-c:v","libx264","-crf","17","-preset","veryfast","-pix_fmt","yuv420p","st7.mp4"],stdin=subprocess.PIPE)
rng=np.random.default_rng(2); D=np.c_[rng.uniform(0,1920,46),rng.uniform(0,1080,46),rng.uniform(1.2,3.4,46),rng.uniform(-.8,.8,46),rng.uniform(-.7,-.1,46)]
for name,(z0,x0,y0),(z1,x1,y1) in (("d1",(1.62,.30,.36),(1.08,.5,.5)),("d2",(1.08,.5,.5),(1.75,.54,.62))):
    a=cv2.resize(cv2.imread(f"hf/{name}-4101.jpg"),None,fx=3,fy=3,interpolation=cv2.INTER_LANCZOS4); h,ww=a.shape[:2]; a=cv2.addWeighted(a,1.35,cv2.GaussianBlur(a,(0,0),2.2),-.35,0); N=64
    for k in range(N):
        q=k/(N-1); q=q*q*(3-2*q); z=z0*(z1/z0)**q; cx,cy=x0+(x1-x0)*q,y0+(y1-y0)*q; bw=ww/z; bh=bw*9/16; X=np.clip(cx*ww-bw/2,0,ww-bw); Y=np.clip(cy*h-bh/2,0,max(0,h-bh)); s=1920/bw
        f=cv2.warpAffine(a,np.array([[s,0,-X*s],[0,s,-Y*s]],np.float32),(1920,1080),flags=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT).astype(np.float32); m=np.zeros((1080,1920),np.float32)
        for p in D: cv2.circle(m,(int((p[0]+p[3]*k*2)%1920),int((p[1]+p[4]*k*2)%1080)),int(p[2]),1,-1,cv2.LINE_AA)
        f+=cv2.GaussianBlur(m,(0,0),1.6)[...,None]*np.array([90,120,140]); f*=1+.012*np.sin(k*.9); f=np.clip(f,0,255).astype(np.uint8); f[36:113,40:40+L.shape[1]]=L; o.stdin.write(f.tobytes())
o.stdin.close(); o.wait()
