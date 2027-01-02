# mouth beside its word:  words_look.py film.py wavdir -> for chosen lines, one face at the middle of every word
import sys,cv2,numpy as np,soundfile as sf,subprocess,os
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path.insert(0,S+"tools"); import align
from PIL import Image,ImageDraw,ImageFont
src=open(sys.argv[1]).read(); d={"os":os,"np":np}; exec(src.split("#==")[0],d); A=[];t=0
for f,a,b,g,*_ in d["SEG"]: t+=g; A.append(t); t+=b-a
W={f:sf.read(f) for f in {s[0] for s in d["SEG"]}}; c=cv2.VideoCapture(sys.argv[2]); ft=ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",26); rows=[]
for q in sys.argv[3:]:
    k,x,y,w=map(int,q.split(",")); f,a,b,_,who,txt=d["SEG"][k]; z,sr=W[f]; z=z if z.ndim==1 else z.mean(1); seg=z[int(a*sr):int(b*sr)]
    L=align.words(np.concatenate([np.zeros(sr//4),seg,np.zeros(sr//4)]),sr,[(.25,.25+b-a,txt)]); r=[]
    for s,e,wd in L:
        for u in (.3,.7):
            c.set(1,int((A[k]+s-.25+(e-s)*u)*30)); ok,im=c.read(); i=Image.fromarray(cv2.resize(im[max(0,y):y+w,x:x+w],(200,200),interpolation=cv2.INTER_AREA)[:,:,::-1]); ImageDraw.Draw(i).text((4,2),wd,font=ft,fill="yellow",stroke_width=3,stroke_fill="black"); r.append(np.array(i))
    r=(r+[np.zeros((200,200,3),np.uint8)]*12)[:12]; rows.append(np.hstack(r))
Image.fromarray(np.vstack(rows)).save("wl.png")
