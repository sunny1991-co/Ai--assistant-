import numpy as np,soundfile as sf,subprocess,json
v,sr=sf.read("mix.wav"); h=int(.01*sr); n=len(v)//h; e=np.array([np.sqrt((v[i*h:(i+1)*h]**2).mean()) for i in range(n)]); th=10**(-40/20)
K=1.1; keep=.19; out=[]; pts=[(0,0)]; pos=0; i=0; cur=0
q=e<th; runs=[]; 
while i<n:
    if q[i]:
        j=i
        while j<n and q[j]: j+=1
        if (j-i)*.01>keep+.06: runs.append((i,j))
        i=j
    else: i+=1
last=0
for a,b in runs:
    m=int(keep*50); s=a+m; t=b-m                       # keep half of the breath on each side
    out.append(v[last*h:s*h]); cur+=(s-last)*.01; pts.append((s*.01,cur)); pts.append((t*.01,cur)); last=t
out.append(v[last*h:]); cur+=len(v)/sr-last*.01; pts.append((len(v)/sr,cur))
f=int(.006*sr)
for k,x in enumerate(out):
    x=x.copy(); 
    if len(x)>2*f: x[:f]*=np.linspace(0,1,f) if k else 1; x[-f:]*=np.linspace(1,0,f)
    out[k]=x
sf.write("cut.wav",np.concatenate(out),sr); json.dump([(a,b/K) for a,b in pts],open("map.json","w"))
subprocess.run(["ffmpeg","-v","error","-y","-i","cut.wav","-af",f"atempo={K},highpass=f=95,equalizer=f=230:t=q:w=0.9:g=-5,equalizer=f=450:t=q:w=1.2:g=-2,equalizer=f=2700:t=q:w=0.8:g=5,equalizer=f=5000:t=q:w=1:g=3,deesser=i=0.25,acompressor=threshold=0.09:ratio=2.5:attack=8:release=90:makeup=1.6",  "v27c.wav"],check=True)
print(len(v)/sr,cur,cur/K,subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0","v27c.wav"],text=True))
