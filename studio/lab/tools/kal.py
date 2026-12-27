"""kal.py DAY.py OUT: the Rashifal of tomorrow. Pandit ji speaks on the screen (real motion clips + lips.py), every sign has its picture, a row of twelve shows how far we are.
DAY.py gives: VOICE, D, LINES=[(start,end,words)], SIGNS=[(number,name,start,mark)], SHOTS=[(t,"pan",clip,q0,zoom)|(t,"pic",file,z0,z1)|(t,"sign",number)], CAP=[(a,b,text,yellow)], BELLS"""
import sys,subprocess,os,re,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; R="/home/user/Ai--assistant-/studio/"; sys.path[:0]=[S+"tools",R]
import sfx,music_bed as mb,talk,lips
day={}; exec(open(sys.argv[1]).read(),day); OUT=sys.argv[2]; g=day.get; D=round(g("D")*30)/30; SR=48000; n=int(D*SR); FPS=30; SH=g("SHOTS"); CAP=g("CAP"); SIGNS=g("SIGNS"); LINES=g("LINES")
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
subprocess.run(["ffmpeg","-v","error","-y","-i",g("VOICE"),"-af",f"aresample={SR},highpass=f=65","-ac","1","tmp.wav"],check=True); v=sf.read("tmp.wav")[0]; v=np.concatenate([v,np.zeros(max(0,n-len(v)))])[:n]
OP=talk.visemes(np.concatenate([v,np.zeros(SR)]),SR,round(D*FPS)+2,LINES)[0]
T=[round(s[0]*FPS) for s in SH]+[round(D*FPS)]; assert all(b-a>=8 for a,b in zip(T,T[1:])),T
DUST="dust.mp4"
def dust():                        # slow golden sparks over the pictures, so that nothing stands still
    if os.path.exists(DUST): return
    r=np.random.default_rng(4); N=70; x,y,v,s,p=r.random(N)*540,r.random(N)*960,r.random(N)*26+10,r.random(N)*1.5+.7,r.random(N)*6.28; yy,xx=np.mgrid[-9:10,-9:10]
    P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","540x960","-r","30","-i","-","-vf","scale=1080:1920","-c:v","libx264","-crf","16","-pix_fmt","yuv420p",DUST],stdin=subprocess.PIPE)
    for f in range(300):
        t=f/30; a=np.zeros((980,560,3))
        for q in range(N):
            X=int((x[q]+9*np.sin(t*.8+p[q]))%540); Y=int((y[q]-v[q]*t)%960); a[Y:Y+19,X:X+19]+=(np.exp(-(xx**2+yy**2)/(2*s[q]**2))*(.45+.4*np.sin(t*2+p[q])))[...,None]*(255,196,105)
        P.stdin.write(a[10:970,10:550].clip(0,255).astype("uint8").tobytes())
    P.stdin.close(); P.wait()
def zoom(src,z0,z1,fr,dst,d,cy=.42,cx=.5,sparks=False):
    if sparks:
        zoom(src,z0,z1,fr,"z"+dst,d,cy,cx); return subprocess.run(["ffmpeg","-v","error","-y","-i","z"+dst,"-ss",str(len(dst)*fr%5),"-i",DUST,"-filter_complex","[0:v]format=gbrp[a];[1:v]format=gbrp[b];[a][b]blend=all_mode=screen:shortest=1,format=yuv420p","-frames:v",str(fr),"-c:v","libx264","-crf","15","-preset","veryfast",dst],check=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-vf",f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,zoompan=z='{z0}+({z1}-{z0})*on/{fr}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*{cy}':d={d}:s=1080x1920:fps=30,unsharp=5:5:.4,setsar=1","-frames:v",str(fr),"-an","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",dst],check=True)
def card(k):
    if not os.path.exists(f"sg{k}.png"):
        a=Image.open(f"{R}assets/rashifal/{k:02d}.jpg").convert("RGB"); b=a.resize((1920,1920),3).crop((420,0,1500,1920)).filter(ImageFilter.GaussianBlur(38)); q=a.resize((1080,1080),3); m=Image.new("L",(1080,1080),0); ImageDraw.Draw(m).rectangle((0,70,1080,1010),fill=255); b.paste(q,(0,470),m.filter(ImageFilter.GaussianBlur(34))); b.save(f"sg{k}.png")
    return f"sg{k}.png"
def shot(i):
    if os.environ.get("ONLY") and str(i) not in os.environ["ONLY"].split(): return
    s=SH[i]; fr=T[i+1]-T[i]
    if s[1]=="sign": return zoom(card(s[2]),1.0,1.0+.09*fr/36,fr,f"s{i}.mp4",fr)
    mv=g("MOVE",{}).get(s[2]) if s[1]=="pic" else None
    if mv and os.path.exists(f"clips/{mv[0]}.mp4"):        # the scene really moves: the clip at half speed, there and back again
        f=lips.frames(f"big_{mv[0]}.mp4"); L=len(f)-2; P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r","30","-i","-","-an","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p",f"q{i}.mp4"],stdin=subprocess.PIPE); k0=T[i]-min(T[j] for j,x in enumerate(SH) if x[1]=="pic" and x[2]==s[2])
        ke=max(T[j+1] for j,x in enumerate(SH) if x[1]=="pic" and x[2]==s[2])-T[i]+k0; r=min(mv[1],(L-1)/ke)      # never backwards (owner, 27 Dec)
        for k in range(fr): P.stdin.write(f[min(L-1,int((k0+k)*r))].tobytes())
        P.stdin.close(); P.wait(); c=s[5:] or (.5,.42); return zoom(f"q{i}.mp4",s[3],s[4],fr,f"s{i}.mp4",1,c[1],c[0],True)
    if s[1]=="pic": c=s[5:] or (.5,.42); return zoom(s[2],s[3],s[4],fr,f"s{i}.mp4",fr,c[1],c[0],True)
    c,q0,z=s[2:]
    f=lips.frames(f"big_{c}.mp4"); L=len(f)-2; P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r","30","-i","-","-an","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p",f"q{i}.mp4"],stdin=subprocess.PIPE)
    for k in range(fr): u=(k+int(q0*30))%(2*L-2); P.stdin.write(f[u if u<L else 2*L-2-u].tobytes())             # there and back again: no jump, however long he speaks
    P.stdin.close(); P.wait(); lips.say(f"q{i}.mp4",f"w{i}.mp4",(.1,.05,.9,.62),np.clip(OP[T[i]:T[i]+fr]*g("LIP",1.),0,1)); zoom(f"w{i}.mp4",z,z+.03*fr/60,fr,f"s{i}.mp4",1,.22)
def big(c):                        # every clip once: 30 frames a second, full size
    clip=f"clips_hd/{c}.mp4" if os.path.exists(f"clips_hd/{c}.mp4") else f"clips/{c}.mp4"; clip=clip if os.path.exists(clip) else f"clips/still_{c}.mp4"; o=f"big_{c}.mp4"; hd=f"clips_hd/{c}.mp4"; clip=hd if os.path.exists(hd) and os.path.exists(clip) and os.path.getmtime(hd)>os.path.getmtime(clip) else clip       # sharpened by srx.py
    if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(clip) or open(o+".src").read()!=clip:
        subprocess.run([sys.executable,"/home/user/Ai--assistant-/studio/lab/tools/between.py",clip,o],check=True,stdout=subprocess.DEVNULL); open(o+".src","w").write(clip)      # no ghosts, see between.py
dust()
with ThreadPoolExecutor(4) as p: list(p.map(big,sorted({s[2] for s in SH if s[1]=="pan"}|{v[0] for v in g("MOVE",{}).values() if os.path.exists(f"clips/{v[0]}.mp4")}))); list(p.map(shot,range(len(SH))))
# words and the row of signs
ft=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM)
import re as _re
LF="/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"; lft=lambda s:ImageFont.truetype(LF,s)
def runs(t,size): return [(x,lft(size) if _re.match("[A-Za-z]",x) else ft(size)) for x in _re.findall("[A-Za-z]+|[^A-Za-z]+",t)]          # the Hindi font has no Latin letters
def text(im,t,y,size,fill,w=960):
    d=ImageDraw.Draw(im); wide=lambda s:sum(d.textlength(x,font=f) for x,f in runs(t,s))
    while wide(size)>w: size-=3
    base=y+ft(size).getmetrics()[0]; b=Image.new("RGBA",im.size)
    for img,dy,col,sw,sc in ((b,6,(0,0,0,230),16,(0,0,0,230)),(im,0,fill,7,(20,10,5,255))):
        if img is im: im.alpha_composite(b.filter(ImageFilter.GaussianBlur(11)))
        X=540-wide(size)/2
        for x,f in runs(t,size): ImageDraw.Draw(img).text((X,base+dy),x,font=f,fill=col,stroke_width=sw,stroke_fill=sc,anchor="ls"); X+=d.textlength(x,font=f)
    return im
Y=(255,214,90,255); W=(255,255,255,255); layers=[]; new=lambda:Image.new("RGBA",(1080,1920))
def icon(k,r,on):
    a=Image.open(f"{R}assets/rashifal/{k:02d}.jpg").convert("RGB").crop((190,130,834,774)).resize((r*4,r*4),3); a=a.point(lambda x:min(255,int(x*(1.25 if on else .75)))); m=Image.new("L",a.size,0); ImageDraw.Draw(m).ellipse((8,8,r*4-8,r*4-8),fill=255); o=Image.new("RGBA",a.size); o.paste(a,(0,0),m); ImageDraw.Draw(o).ellipse((8,8,r*4-8,r*4-8),outline=(255,220,120,255) if on else (150,120,70,255),width=14 if on else 8); return o.resize((r,r),3)
def row(j):
    im=new()
    for i,(k,*_) in enumerate(SIGNS):
        r=92 if i==j else 62; x=92+i*(896/11); a=icon(k,r,i==j)
        if i<j: a.putalpha(a.getchannel("A").point(lambda x:int(x*.45)))
        im.alpha_composite(a,(int(x-r/2),int(118-r/2)))
    return im
for j,(k,name,a,mark) in enumerate(SIGNS):
    b=SIGNS[j+1][2]-g("LEAD",.25) if j+1<len(SIGNS) else g("END_SIGNS"); b=min(b,g("STOP",{}).get(k,1e9)); im=row(j); text(im,name,g("NAMEY",1085),150,Y)
    if mark: text(im,mark,g("NAMEY",1085)+177,58,(190,255,190,255) if "साथ" in mark else (255,205,150,255))
    im.save(f"h{j}.png"); layers.append((f"h{j}.png",a-g("LEAD",.25),b))
for a,b,t,s in g("HEAD",[]): im=new(); text(im,t,190,s,Y); f=f"e{len(layers)}.png"; im.save(f); layers.append((f,a,b))
for i,(a,b,t,y) in enumerate(CAP): im=new(); text(im,t,1190,92,Y if y else W); im.save(f"c{i}.png"); layers.append((f"c{i}.png",a,b))
# sound
fx=np.zeros((n,2))
def add(x,t,a): x=np.stack([x,x],1) if x.ndim==1 else x; i=int(max(0,t)*SR); x=x[:max(0,n-i)]; fx[i:i+len(x)]+=x*a
hit=lambda: (lambda t:np.sin(2*np.pi*np.cumsum(62*(1+1.6*np.exp(-t*26)))/SR)*np.exp(-t*4))(np.arange(int(1.1*SR))/SR)
for j,(k,_,a,m) in enumerate(SIGNS): add(sfx.puff(.45),a-.35,.2); add(hit(),a-.22,.5); add(sfx.bell(2.5,f=[523,587,659,784][j%4]),a-.2,.16)
for t,a in g("BELLS",[]): add(sfx.bell(5,f=460),t,a)
add(hit(),0,g("HIT0",.6)); mb.rashifal_bed("bed.wav",D+.5); b,r=sf.read("bed.wav"); b=b if b.ndim>1 else np.stack([b,b],1); x=np.arange(n)/SR*r; bed=np.stack([np.interp(x,np.arange(len(b)),b[:,c]) for c in (0,1)],1); bed/=np.abs(bed).max(); bed*=np.interp(np.arange(n)/SR,[0,.8,D-1.4,D],[.5,1,1,0])[:,None]
vo=v/(np.sqrt(np.mean(v[np.abs(v)>.02]**2))+1e-9)*.14; sm=np.convolve(np.abs(vo),np.ones(4800)/4800,"same"); m=(fx*.6+bed*g("BED",.13))*(1-.45*np.clip(sm/.05,0,1))[:,None]+vo[:,None]; m=np.tanh(m*1.4)/1.4; sf.write("mix.wav",m,SR)
def dress(i):                      # the words and icons of one shot, four shots at a time
    a,b=T[i]/FPS,T[i+1]/FPS; L=[(f,x,y) for f,x,y in layers if x<b-.001 and y>a+.001]; c=["ffmpeg","-v","error","-y","-i",f"s{i}.mp4"]; fc=[]; cur="0:v"
    for k,(f,x,y) in enumerate(L): c+=["-i",f]; fc.append(f"[{cur}][{k+1}:v]overlay=enable='between(t,{x-a:.3f},{y-a-.001:.3f})'[o{k}]"); cur=f"o{k}"
    subprocess.run(c+(["-filter_complex",";".join(fc),"-map",f"[{cur}]"] if L else [])+["-frames:v",str(T[i+1]-T[i]),"-r","30","-c:v","libx264","-crf","20","-preset","veryfast","-pix_fmt","yuv420p","-video_track_timescale","15360",f"d{i}.mp4"],check=True)
with ThreadPoolExecutor(4) as p: list(p.map(dress,range(len(SH))))
open("l.txt","w").write("".join(f"file 'd{i}.mp4'\n" for i in range(len(SH)))); subprocess.run("ffmpeg -v error -y -f concat -safe 0 -i l.txt -c copy v.mp4",shell=True,check=True)
subprocess.run(["ffmpeg","-v","error","-y","-i","v.mp4","-i","mix.wav","-map","0:v","-map","1:a","-c:v","copy","-af","acompressor=threshold=0.35:ratio=6:attack=0.3:release=60,lowpass=f=13000,loudnorm=I=-15:TP=-2.5:LRA=11,aresample=192000,alimiter=limit=0.66:level=false:attack=1:release=40,aresample=48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",f"{D:.3f}",OUT],check=True); print("ok",OUT,D)
