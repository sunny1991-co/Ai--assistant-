"""Balaji, the small film, wide: seven lines of the big one, ends on the open question. Pictures and limits as in balaji_drawn_film.py, voice from seg.json, own music far under the voice.
python balaji_short.py bala/w OUTDIR   (then tools/kumbh_mix.sh OUTDIR START and the join at the end)"""
import sys,os
W_,OUT=map(os.path.abspath,sys.argv[1:3]); H0=os.path.dirname(os.path.abspath(__file__)); sys.argv=["x",W_,"none"]
exec(open(H0+"/balaji_drawn_film.py").read())
import soundfile as sf
SEGK=dict(zip([str(k) for k in g["KEY"]],SEG)); os.makedirs(OUT,exist_ok=True)
# line, pause after, shots: (clip, seconds or 0 = rest, from second in the clip, centre x from-to, centre y, zoom from-to)
PLAN=[("0",.3,[("n1",0,0,.54,.5,.55,1.28,1.0)]),
("1",.35,[("n52",1.9,0,.47,.53,.5,1.08,1.08),("n64",1.7,None,.5,.5,.5,1.0,1.05),("rcoins",0,None,.5,.62,.55,1.0,1.22)]),
("2",.4,[("n31",3.0,0,.5,.48,.5,1.0,1.08),("n4",0,0,.5,.53,.46,1.0,1.4)]),
("15",.35,[("n25",1.7,0,.5,.46,.5,1.0,1.06),("n26",0,0,.5,.5,.55,1.0,1.12)]),
("17",.45,[("n28",1.5,0,.5,.5,.5,1.0,1.04),("x14",2.5,0,.47,.53,.5,1.06,1.06),("n30",2.0,.4,.56,.58,.52,1.0,1.18),("n79",0,.2,.5,.5,.5,1.0,1.05)]),
("18",.5,[("x2",2.9,0,.5,.46,.36,1.0,1.4),("x6",2.8,0,.5,.5,.5,1.0,1.06),("n61",0,0,.5,.5,.55,1.0,1.1)]),
("19",1.6,[("n32",3.9,0,.5,.54,.6,1.0,1.14),("n33",0,1.2,.5,.5,.5,1.06,1.0)])]      # owner, 31 December: seen from a little way off; near only where something must be seen (tin, wafer, potato)
CP2=[("0",2.7,.3,"महीने के 90 रुपये",1),("1",3.7,.3,"7% हिस्सा = 2,500 करोड़",1),("2",1.4,-3.0,"बीच में हुआ क्या?",0),("17",3.5,.4,"डिब्बा ख़ाली!",1),("18",4.7,.4,"ख़ुद क्यों नहीं बना सकते?",1),("19",.9,-3.0,"35,000 करोड़ का सवाल",1)]
SR=48000; t=.12; T={}; S2=[]
for k,p,sh in PLAN:
    f,a,b,*_=SEGK[k]; T[k]=(t,t+b-a); end=t+b-a+p; q=0 if not S2 else t-.12
    for c,d,s0,*cam in sh: e=q+d if d else end-(.12 if k!="19" else 0); S2.append((q,e,c,s0,cam,k)); q=e
    t=end
DD=t; NN=round(DD*FPS); v=np.zeros(int(DD*SR)+SR,np.float32)
for k,(x0,x1) in T.items():
    f,a,b,*_=SEGK[k]; x=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",f,"-af",f"aresample={SR},highpass=f=65","-ac","1","-f","f32le","-"]),np.float32)[int(a*SR):int(b*SR)].copy(); n=int(.008*SR); x[:n]*=np.linspace(0,1,n); x[-n:]*=np.linspace(1,0,n); x*=.14/np.sqrt(np.mean(x[np.abs(x)>.02]**2)); i=int(x0*SR); v[i:i+len(x)]+=x
sf.write(OUT+"/voice.wav",v[:int((DD-1.0)*SR)],SR); X,Y=1920,1080
yy,xx=np.mgrid[0:Y,0:X].astype(np.float32); V2=(1-.28*np.clip(np.hypot((xx-960)/1100,(yy-540)/640)-.5,0,1))[...,None]; G2=[np.random.default_rng(i).normal(0,5,(Y//2,X//2)).astype(np.float32) for i in range(6)]
def old2(im,j,k=.8): x=im.astype(np.float32); y=x.mean(2,keepdims=True); x=x+(y*np.float32([.80,.985,1.08])+4-x)*.62*k; return x+cv2.resize(G2[(j//2)%6],(X,Y))[...,None]*k
CA=[]
for k,a,b,w,h in CP2:
    x0,x1=T[k]; z=92
    while word(w,z,(255,255,255)).width>940: z-=3
    CA.append((round((x0+a)*FPS),round((x1+b if b>0 else x0+a+(-b))*FPS),word(w,z,(255,214,90) if h else (255,255,255))))
E=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{X}x{Y}","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-g","30",OUT+"/v.mp4"],stdin=subprocess.PIPE)
for q,e,c,s0,(ax,bx,cy,z0,z1),k in S2:
    f0,f1=round(q*FPS),min(NN,round(e*FPS)); n=f1-f0; _,p=clip(c); L=list(LIM.get(c) or [0,4]); L[1]=2.55 if c=="n32" else L[1]; L[0]=s0 if s0 is not None else L[0]; vc=cv2.VideoCapture(big(p,c)); F=[]
    while 1:
        ok,x=vc.read()
        if not ok: break
        F.append(x)
    a=round(L[0]*FPS); b=min(round(L[1]*FPS),len(F)-1); av=b-a; sp=min(1,av/max(1,n-1)); sw=c in SWING and sp<.7 and c!="n61"
    if sw: sp=min(.8,max(.62,2*av/max(1,n-1)))
    print(c,round(q,2),round(e-q,2),"speed",round(sp,2),"swing" if sw else "",flush=True)
    for j in range(n):
        u=j/max(1,n-1); u=u*u*(3-2*u) if ax!=bx else u; zz=(z0+(z1-z0)*u)*Y/H; hw,hh=X/2/zz,Y/2/zz; x_=min(max((ax+(bx-ax)*u)*W,hw),W-hw); y_=min(max(cy*H,hh),H-hh)
        im=cv2.warpAffine(pick(F,a,b,j*sp,sw),np.float32([[zz,0,X/2-x_*zz],[0,zz,Y/2-y_*zz]]),(X,Y),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE); fr=f0+j
        im=((old2(im,fr) if k in("15","17","18","19") and c!="n33" else im)*V2).clip(0,255).astype(np.uint8)
        for u0,w0,tx in CA:
            if u0<=fr<w0: al=min(1,(fr-u0+1)/6,(w0-fr)/5); P=Image.fromarray(im[...,::-1]); y=np.array(tx); y[...,3]=(y[...,3]*al).astype(np.uint8); y=Image.fromarray(y); P.paste(y,((X-y.width)//2,int((1015 if k=="19" else 930)-y.height//2+16*(1-al))),y); im=np.asarray(P)[...,::-1]
        E.stdin.write(im.tobytes())
E.stdin.close(); E.wait(); print("D",round(DD,2))
