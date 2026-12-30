"""Sound of the Kumbh film: voice in front, own music under it, few real quiet sounds.  python kumbh_mix.py WORKDIR SNDDIR"""
import sys,os,json,subprocess,numpy as np,soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); W,SD=sys.argv[1],sys.argv[2]; sys.argv=[sys.argv[0],W,"none"]
import kumbh_2027 as K
P=K.plan(); D=P[-1][2]/30; R=48000; N=int(D*R)
from scipy.ndimage import uniform_filter1d as U
def rd(f,a=None,d=None):
    r=subprocess.run(["ffmpeg","-nostdin","-v","error"]+(["-ss",str(a),"-t",str(d)] if a is not None else [])+["-i",f,"-f","f32le","-ac","2","-ar",str(R),"-"],capture_output=True,check=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2).copy()
v=rd("voice.wav"); v=np.pad(v,((0,max(0,N-len(v))),(0,0)))[:N]; m=rd("music.wav"); m=np.pad(m,((0,max(0,N-len(m))),(0,0)))[:N]
e=np.abs(v).mean(1); env=U(e,int(.05*R)); act=(env>.012).astype(np.float32); act=U(act,int(.45*R)); act=np.clip(act,0,1)
g=.62-.33*act; f=int(2.4*R); g[-f:]*=np.linspace(1,0,f); y=v*.92+m*g[:,None]
def snd(name,k,j,g,d=3.2,at=0.,off=0.):
    q=[p for p in P if p[0]==k]; t=q[j][1]/30+off; x=rd(f"{SD}/{name}.mp3",at,d); n=len(x)
    if n<R//4: print("short",name,at); return
    h=min(n//3,int(.5*R)); x[:h]*=np.linspace(0,1,h)[:,None]; x[-h:]*=np.linspace(1,0,h)[:,None]; r=np.sqrt((x**2).mean())+1e-6; x*=.05/r; i=int(t*R); x=x[:max(0,N-i)]; y[i:i+len(x)]+=x*g
snd("templebell-1",0,0,.7,5); snd("wind-0",0,2,.5,4,4); snd("nightdog-0",0,3,.35,3,4); snd("templebell-1",2,1,.6,4); snd("rain-0",6,1,.5,3,3); snd("waves-0",5,0,.45,3,3); snd("paper-0",7,1,.5,2.5)
snd("waves-0",11,1,.45,3,8); snd("pen-1",12,2,.7,3); snd("pen-1",14,0,.6,3); snd("fire-0",15,1,.4,3); snd("crickets-0",15,2,.4,4,2); snd("traffic-0",16,2,.4,2.5,6); snd("templebell-1",18,0,1.0,5); snd("wind-0",19,2,.6,3,20)
snd("templebell-1",21,0,.8,6); snd("crowdhall-0",21,0,.25,3,10); snd("sewing-0",27,2,.4,3); snd("rain-0",27,1,.4,3,8); snd("templebell-1",28,0,1.0,5); snd("pen-1",31,1,.6,2.5); snd("traffic-0",36,1,.4,3,12)
snd("pen-1",37,1,.6,3); snd("keyboard-0",37,2,.4,3); snd("sewing-0",39,0,.45,3); snd("fire-0",43,2,.5,3); snd("fire-0",44,0,.5,5,4); snd("doors-0",45,0,.7,2.5,3.2); snd("templebell-1",46,0,.7,5); snd("fire-0",47,0,.4,3); snd("waves-0",50,2,.4,2.5,14)
snd("clock-1",49,2,.5,3,4); snd("templebell-1",51,0,.6,5); snd("nightdog-0",49,1,.3,3,12); snd("waves-0",57,0,.45,3,3); snd("templebell-1",58,0,.8,5)
sf.write("mix0.wav",np.clip(y,-1,1),R); subprocess.run("ffmpeg -nostdin -v error -y -i mix0.wav -af loudnorm=I=-14:TP=-1.2:LRA=10 -ar 48000 mix.wav",shell=True,check=True); print("mix",D)
