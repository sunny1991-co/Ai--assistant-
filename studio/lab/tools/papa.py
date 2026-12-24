"""papa.py TAKE.wav OUT [keep]: family story, told by the grown daughter in one take. Shots p/N.jpg or clips/N.mp4."""
import sys,subprocess,os,re,numpy as np,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S="/tmp/claude-0/s/645502887385/scratchpad/"; sys.path[:0]=[S+"tools","/home/user/Ai--assistant-/studio"]
import sfx,music_bed
TAKE,OUT=sys.argv[1:3]; SR=48000; FPS=30
subprocess.run(["ffmpeg","-v","error","-y","-i",TAKE,"-af",f"aresample={SR},highpass=f=70","-ac","1","take.wav"],check=True); x,_=sf.read("take.wav")
q=subprocess.run(["ffmpeg","-hide_banner","-i","take.wav","-af","silencedetect=n=-40dB:d=0.35","-f","null","-"],capture_output=True,text=True).stderr
gaps=list(zip([float(v) for v in re.findall(r"silence_start: ([\d.]+)",q)],[float(v) for v in re.findall(r"silence_end: ([\d.]+)",q)]))
cut=[]                                                                  # only long silences get shorter, the words stay untouched
for a,b in gaps:
    g=b-a; new=min(g,.5+.28*(g-.5)) if g>.5 else g
    if g-new>.05: m=(a+b)/2; cut.append((m-(g-new)/2,m+(g-new)/2))
def mv(t): return t-sum(min(b,t)-a for a,b in cut if t>a)
keep=[]; p=0.
for a,b in cut: keep.append((p,a)); p=b
keep.append((p,len(x)/SR)); k=int(.01*SR); out=[]
for a,b in keep: s=x[int(a*SR):int(b*SR)].copy(); s[:k]*=np.linspace(0,1,k); s[-k:]*=np.linspace(1,0,k); out.append(s)
x=np.concatenate(out); LEAD=.05; x=np.concatenate([np.zeros(int(LEAD*SR)),x]); x=x/(np.sqrt(np.mean(x[np.abs(x)>.02]**2))+1e-9)*.13; at=lambda t:round(mv(t)+LEAD,3)
# caption pieces: (start in the take, words); * = gold
CAP=[(.0,"मेरे पापा"),(1.75,"*रोज़ मुझसे झूठ बोलते थे"),(4.42,"घर में रोटी"),(5.05,"एक ही बचती..."),(6.6,"और वो हँसकर कहते"),(8.1,"*तू खा ले"),(9.02,"*मैं तो काम पर खा आया"),
(11.55,"फिर एक रात"),(12.92,"मेरी नींद खुली"),(14.7,"रसोई से"),(15.4,"*कुछ आवाज़ आ रही थी"),(18.2,"पापा अँधेरे में बैठे थे"),(20.44,"सूखी रोटी का टुकड़ा"),(22.28,"*पानी में डुबोकर खा रहे थे"),
(25.16,"और उनके पास रखे थे..."),(27.2,"*मेरे नए जूते"),(29.8,"मैं चुपचाप लौट आई"),(31.78,"कुछ नहीं बोली"),(34.24,"*आज मैं डॉक्टर हूँ"),(36.2,"कल रात रोटी"),(36.95,"फिर एक ही बची थी"),
(39.25,"मैंने थाली उनकी तरफ़ सरका दी"),(41.56,"और कहा..."),(42.78,"*पापा, मैं तो काम पर खा आई"),(45.6,"वो हँसे..."),(46.85,"*और रोटी के दो टुकड़े कर दिए")]
# shots: (start in the take, picture, zoom from-to, x, y focus)
SH=[(0,"p1",(1.75,1.6),.3,.33),(1.75,"p1",(1.0,1.1),.5,.4),(4.42,"p2",(1.0,1.1),.5,.55),(8.0,"p2",(1.45,1.55),.25,.3),(11.5,"p3",(1.0,1.12),.45,.4),(15.4,"p3",(1.4,1.55),.42,.42),(18.2,"p4",(1.0,1.12),.5,.5),(22.2,"p4",(1.5,1.65),.55,.72),
(25.16,"p5",(1.12,1.0),.5,.8),(27.2,"p5",(1.45,1.62),.1,.72),(29.8,"p6",(1.0,1.12),.5,.4),(34.24,"p7",(1.0,1.08),.5,.4),(36.2,"p8",(1.0,1.08),.5,.4),(42.0,"p8",(1.25,1.35),.5,.4),(45.6,"p9",(1.0,1.1),.5,.4)]
D=round((at(48.45)+2.3)*FPS)/FPS; n=int(D*SR); T=[0]+[round((at(s[0])-.08)*FPS)/FPS for s in SH[1:]]+[D]; print("seconds",round(D,2),[round(t,1) for t in T])
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM); GOLD,WHITE=(255,214,90,255),(255,255,255,255); blank=lambda:Image.new("RGBA",(1080,1920),(0,0,0,0)); layers=[]
def text(im,t,y,size,fill):
    d=ImageDraw.Draw(im); f=font(size)
    while d.textlength(t,font=f)>930: size-=3; f=font(size)
    X=540-d.textlength(t,font=f)/2; sh=blank(); ImageDraw.Draw(sh).text((X,y+6),t,font=f,fill=(0,0,0,215),stroke_width=16,stroke_fill=(0,0,0,215)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12))); ImageDraw.Draw(im).text((X,y),t,font=f,fill=fill,stroke_width=5,stroke_fill=(25,14,10,255))
END=at(48.45)+.25
for i,(a,c) in enumerate(CAP): im=blank(); g=c[0]=="*"; text(im,c.lstrip("*"),1360,108 if g else 98,GOLD if g else WHITE); im.save(f"c{i}.png"); layers.append((f"c{i}.png",at(a),at(CAP[i+1][0]) if i+1<len(CAP) else END))
im=blank(); text(im,"पापा के लिए एक दिल",1330,104,WHITE); d=ImageDraw.Draw(im); hx,hy,r=540,1530,46; d.ellipse((hx-2*r+8,hy-r,hx+4,hy+r),fill=(230,40,60,255)); d.ellipse((hx-4,hy-r,hx+2*r-8,hy+r),fill=(230,40,60,255)); d.polygon([(hx-2*r+14,hy+22),(hx+2*r-14,hy+22),(hx,hy+2*r+18)],fill=(230,40,60,255)); im.save("end.png"); layers.append(("end.png",END,D))
def shot(i):
    _,p,(z0,z1),cx,cy=SH[i]; fr=round(T[i+1]*FPS)-round(T[i]*FPS); clip=f"clips/{p}.mp4"
    if os.path.exists(clip) and max(z0,z1)<1.2: L=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',clip])); src=["-i",clip]; pre=f"setpts=PTS*{max(1,fr/FPS/L)+.02},minterpolate=fps=30:mi_mode=blend,"; d=1
    else: src=["-i",f"p/{p}.jpg"]; pre=""; d=fr
    subprocess.run(["ffmpeg","-v","error","-y",*src,"-vf",pre+f"scale=2160:3840:force_original_aspect_ratio=increase:flags=lanczos,crop=2160:3840,zoompan=z='{z0}+({z1}-{z0})*on/{fr}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*{cy}':d={d}:s=1080x1920:fps=30,unsharp=5:5:.5,format=yuv420p","-frames:v",str(fr),"-an","-c:v","libx264","-crf","17","-preset","veryfast",f"s{i}.mp4"],check=True)
if "keep" not in sys.argv:
    with ThreadPoolExecutor(3) as p: list(p.map(shot,range(len(SH))))
fx=np.zeros((n,2)); vo=np.zeros(n); vo[:min(n,len(x))]=x[:n]
def add(s,t,g): i=int(max(0,t)*SR); s=np.stack([s,s],1) if s.ndim==1 else s; s=s[:max(0,n-i)]; fx[i:i+len(s)]+=s*g
def note(f,s=3.): t=np.arange(int(s*SR))/SR; return sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(1.3+h*.9))/h**1.6 for h in (1,2,3,4))*np.minimum(1,t/.008)
# soft felt piano, own tune in A minor, turning to C major when the daughter pushes the plate back
A=[220,329.6,261.6,392,349.2,329.6,293.7,246.9]; C=[261.6,392,329.6,523.3,440,392,349.2,392]; turn=at(42.6); t=.0; k=0
while t<D-1.2:
    s=A if t<turn else C; add(note(s[k%8],3.4),t,.055); 
    if k%4==0: add(note(s[k%8]/2,4.5),t,.05)
    t+=.86 if t<turn else .7; k+=1
add(sfx.wind(9),at(11.4),.10); add(sfx.shimmer(3),at(34.1),.22); add(sfx.bell(4,f=392),at(27.1),.10); add(sfx.shimmer(3),at(45.6),.25)
t=np.arange(int(1.6*SR))/SR; add(np.sin(2*np.pi*np.cumsum(50*(1+2*np.exp(-t*26)))/SR)*np.exp(-t*4),at(1.72),.35)
sm=np.convolve(np.abs(vo),np.ones(4800)/4800,"same"); m=fx*(1-.45*np.clip(sm/.05,0,1))[:,None]+vo[:,None]; m=np.tanh(m*1.5)/1.5; q=int(.5*SR); m[-q:]*=np.linspace(1,0,q)[:,None]; sf.write("mix.wav",m,SR)
open("l.txt","w").write("".join(f"file 's{i}.mp4'\n" for i in range(len(SH)))); subprocess.run("ffmpeg -v error -y -f concat -safe 0 -i l.txt -c copy v.mp4",shell=True,check=True)
cmd=["ffmpeg","-v","error","-y","-i","v.mp4","-i","mix.wav"]; fc=[]; cur="0:v"
for i,(f,a,b) in enumerate(layers): cmd+=["-i",f]; fc.append(f"[{cur}][{i+2}:v]overlay=enable='between(t,{a:.3f},{b-.001:.3f})'[o{i}]"); cur=f"o{i}"
fc.append("[1:a]loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]"); cmd+=["-filter_complex",";".join(fc),"-map",f"[{cur}]","-map","[a]","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart","-t",f"{D:.3f}",OUT]; subprocess.run(cmd,check=True)
