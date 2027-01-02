"""A small line of time over a history film: the year in gold and a dot that travels on the line, so nobody loses the time when the story jumps.
timebar.py PLAN.py IN.mp4 OUT.mp4   (run in the film's folder; the plan has BAR=[(segment, delay, year or None, "label"), ...] and BAR_FROM, BAR_TO)"""
import sys,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
d={}; src=open(sys.argv[1]).read(); exec(src.split("#==")[0],d); t=0; A=[]; E=[]
for f,a,b,g,*r in d["SEG"]: t+=g; A.append(t); t+=b-a; E.append(t)
exec("BAR"+src.split("\nBAR",1)[1].split("\n#=bar")[0],d); BAR,Y0,Y1=d["BAR"],d["BAR_FROM"],d["BAR_TO"]
FPS=30; W,H=800,120; X0,X1=300,730; Y=64
import glob
fp=d["BAR_FONT"]; F=ImageFont.truetype(fp,50); f=ImageFont.truetype(fp,24)
D=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",sys.argv[2]])); K=[(A[k]+dl,y,l) for k,dl,y,l in BAR]
xy=lambda y:X0+(X1-X0)*(y-Y0)/(Y1-Y0)
p=subprocess.Popen(["ffmpeg","-v","error","-y","-i",sys.argv[2],"-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-filter_complex",f"[1]format=rgba[b];[0][b]overlay=56:34:eof_action=pass","-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p","-c:a","copy",sys.argv[3]],stdin=subprocess.PIPE)
cache={}
for n in range(int(D*FPS)+1):
    t=n/FPS; i=max([j for j,k in enumerate(K) if k[0]<=t],default=-1)
    if i<0: p.stdin.write(bytes(W*H*4)); continue
    t0,y,l=K[i]; q=K[i-1][1] if i else y; far=abs(y-q)>230; go=2.05 if far else .9; u=min(1,(t-t0)/go); u=u**.8 if far else u*u*(3-2*u); now=q+(y-q)*u
    lab=l if u>.98 or i==0 else (str(round(now)) if y!=q else l); al=min(1,(t-K[0][0])/.6)*min(1,max(0,(D-1.2-t)/.6))
    key=(lab,round(xy(now)),round(al*20))
    if key not in cache:
        im=Image.new("RGBA",(W,H)); s=ImageDraw.Draw(im)
        for dx,c in ((2,(0,0,0,150)),(0,None)):
            s.text((8+dx,Y-34+dx),lab,font=F,fill=c or (255,211,92,255),stroke_width=2 if c is None else 3,stroke_fill=(0,0,0,190)); s.line((X0+dx,Y+dx,X1+dx,Y+dx),fill=c or (255,255,255,170),width=4)
        x=xy(now); s.line((X0,Y,x,Y),fill=(255,211,92,235),width=5)
        for y_ in sorted({k[1] for k in K}): s.ellipse((xy(y_)-5,Y-5,xy(y_)+5,Y+5),fill=(255,255,255,230),outline=(0,0,0,160))
        s.ellipse((x-13,Y-13,x+13,Y+13),fill=(255,211,92,255),outline=(60,35,0,255),width=3)
        s.text((X0-14,Y+16),str(Y0),font=f,fill=(255,255,255,235),stroke_width=2,stroke_fill=(0,0,0,190)); s.text((X1-22,Y+16),"आज",font=f,fill=(255,255,255,235),stroke_width=2,stroke_fill=(0,0,0,190))
        a=np.array(im); a[...,3]=(a[...,3]*al).astype(np.uint8); cache[key]=a.tobytes()
    p.stdin.write(cache[key])
p.stdin.close(); sys.exit(p.wait())
