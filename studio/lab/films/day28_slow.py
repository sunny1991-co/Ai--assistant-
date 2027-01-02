"""28 Dec: two places spoken too fast get a little more time out of the pause behind them; v28b.wav -> v28c.wav"""
import soundfile as sf,numpy as np,subprocess
v,r=sf.read("v28b.wav"); mono=v.ndim==1; v=v[:,None] if mono else v; o=v.copy()
for a,b,q in((14.12,14.96,15.26),(30.86,31.62,31.78)):
    f=(b-a)/(q-a-.02); f=max(f,.8); sf.write("t0.wav",v[int(a*r):int(b*r)],r); subprocess.run(["ffmpeg","-v","error","-y","-i","t0.wav","-af",f"atempo={f:.3f}","t1.wav"],check=True); s=sf.read("t1.wav",always_2d=True)[0]; i,j=int(a*r),int(q*r); s=s[:j-i]; k=int(.01*r); w=np.ones(len(s)); w[-k:]=np.linspace(1,0,k); w[:k]=np.linspace(0,1,k)
    seg=np.zeros((j-i,v.shape[1])); seg[:len(s)]=s*w[:,None]; h=v[i:i+k]*np.linspace(1,0,k)[:,None]; seg[:k]+=h; o[i:j]=seg; print(a,round(f,3),round(len(s)/r,2),q-a)
sf.write("v28c.wav",o[:,0] if mono else o,r)
