"""Balaji film: voice.wav (all lines at their moments, evenly loud) and music.wav (own music only). No wind, crowd or other noises under the voice (owner, 30 December). Then tools/kumbh_mix.sh WORKDIR makes mix.wav.
python balaji_sound.py bala/w"""
import sys,os,subprocess,numpy as np,soundfile as sf
os.chdir(sys.argv[1]); SR=48000; src=open(os.path.dirname(os.path.abspath(__file__))+"/balaji_film.py").read(); g={"os":os,"np":np}; exec(src.split("#==")[0],g)
def wav(f): return np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",f,"-af",f"aresample={SR},highpass=f=65","-ac","1","-f","f32le","-"]),np.float32)
W={f:wav(f) for f in {x[0] for x in g["SEG"]}}; A=[]; t=0
for f,a,b,gap,*_ in g["SEG"]: t+=gap; A.append(t); t+=b-a
g.update(A=A,E=lambda k:A[k]+g["SEG"][k][2]-g["SEG"][k][1],TEND=t); body=src.split("#==")[1].replace('exec(open("sounds_map.py").read()','0 and exec(open("sounds_map.py").read()'); exec(body,g)
D=round(g["D"]*30)/30; n=int(D*SR); v=np.zeros(n+SR,np.float32); k=int(.008*SR)
for (f,a,b,*_),t in zip(g["SEG"],A):
    x=W[f][int(a*SR):int(b*SR)].copy(); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); x*=.14/np.sqrt(np.mean(x[np.abs(x)>.02]**2)); i=int(t*SR); v[i:i+len(x)]+=x
sf.write("voice.wav",v[:int((D-2.6)*SR)],SR)
fx=np.zeros((n,2),np.float32)
def add(x,t,a): x=np.stack([x,x],1) if x.ndim==1 else x; i=int(max(0,t)*SR); x=x[:max(0,n-i)]; fx[i:i+len(x)]+=x*a
tone=lambda f,s,d,h=(1,.3,.1),a=.006:(lambda t:sum(q*np.sin(2*np.pi*f*(k+1)*t) for k,q in enumerate(h))*np.exp(-t*d)*np.minimum(1,t/a))(np.arange(int(s*SR))/SR)
g["MUSIC"](add,tone,D); fx/=np.abs(fx).max()/.8; sf.write("music.wav",fx,SR); print("sound",D)
