"""Own synthesized sounds: rain, wind, thunder, flame going out, shimmer, temple bell."""
import numpy as np, sys
from scipy.signal import butter, sosfilt
SR=48000; rng=np.random.default_rng(4)
def bp(x,a,b): return sosfilt(butter(2,[a,b],"band",fs=SR,output="sos"),x)
def n(s): return rng.standard_normal(int(s*SR))
def env(s,pts):
    t=np.arange(int(s*SR))/SR; return np.interp(t,[p[0] for p in pts],[p[1] for p in pts])
def rain(s):
    out=[]
    for _ in range(2):
        x=bp(n(s),900,9000)*.5+bp(n(s),200,900)*.35
        d=np.zeros(int(s*SR)); k=rng.integers(0,len(d)-900,int(s*60))
        for i in k:
            f=rng.uniform(1200,4200); L=700; tt=np.arange(L)/SR
            d[i:i+L]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*350)*rng.uniform(.2,1)
        out.append(x*.28+d*.25)
    return np.stack(out,1)
def wind(s):
    t=np.arange(int(s*SR))/SR
    x=bp(n(s),150,700); m=.55+.45*np.sin(2*np.pi*.33*t+1)*np.sin(2*np.pi*.13*t)
    return np.stack([x*m,x*np.roll(m,9000)],1)*.9
def thunder(s=4.0):
    x=sosfilt(butter(3,170,"low",fs=SR,output="sos"),n(s))*3.2
    e=env(s,[(0,0),(.06,1),(.35,.45),(.6,.8),(1.3,.35),(s,0)]); y=x*e
    c=bp(n(s),300,2500)*env(s,[(0,0),(.02,.5),(.25,.08),(.6,0),(s,0)]); y+=c
    return np.stack([y,np.roll(y,500)],1)
def puff(s=.8):
    y=bp(n(s),350,3000)*env(s,[(0,0),(.08,1),(.25,.5),(s,0)]); return np.stack([y,y],1)
def bell(s=4.0,f=620.):
    t=np.arange(int(s*SR))/SR; y=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*d) for r,a,d in((1,1,1.0),(2.01,.6,1.5),(2.76,.45,2.2),(5.4,.25,3.6),(.5,.35,.8)))
    y*=np.minimum(1,t*800); return np.stack([y,np.roll(y,300)],1)
def shimmer(s=3.0):
    o=np.zeros((int(s*SR),2))
    for k in range(26):
        f=rng.choice([1174.7,1318.5,1480,1760,1975.5,2349.3,2637]); a=int(rng.uniform(0,s*.7)*SR); t=np.arange(len(o)-a)/SR
        y=np.sin(2*np.pi*f*t)*np.exp(-t*3.2)*np.minimum(1,t*300)*rng.uniform(.2,.6); p=rng.uniform(.2,.8)
        o[a:,0]+=y*(1-p); o[a:,1]+=y*p
    return o*.5
