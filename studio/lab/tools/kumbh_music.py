"""Own music for the sign film: a low string drone, soft pads, a slow flute, small bells. Everything calculated here, no recording, no known tune.
python kumbh_music.py OUT.wav SECONDS '[[start,"mood"],...]'   moods: secret, plain, hope, story, calm, sad, storm, bhakti"""
import sys,json,numpy as np,soundfile as sf
from scipy.signal import fftconvolve,butter,sosfilt
OUT,D,MO=sys.argv[1],float(sys.argv[2]),json.loads(sys.argv[3]); R=48000; N=int(D*R); rng=np.random.default_rng(2027); L=np.zeros(N,np.float32); Rr=np.zeros(N,np.float32); SA=138.59   # C#
def add(x,t,g,p=0.):
    i=int(t*R)
    if i>=N or i<0: return
    x=x[:N-i]; L[i:i+len(x)]+=x*g*(1-max(0,p)); Rr[i:i+len(x)]+=x*g*(1+min(0,p))
def string(f,d=5.5):
    t=np.arange(int(d*R))/R; x=np.zeros_like(t)
    for k in range(1,8): x+=np.sin(2*np.pi*f*k*(1+.00012*k*k)*t+rng.uniform(0,6))*np.exp(-t*(.42+.16*k))*(1+.7*np.sin(2*np.pi*.23*k*t+k))/k**1.35
    return (x*np.minimum(1,t/.02)).astype(np.float32)
def pad(fs,d):
    t=np.arange(int(d*R))/R; x=sum(np.sin(2*np.pi*f*(1+q)*t+rng.uniform(0,6))/(1+f/500) for f in fs for q in(-.0012,0,.0014)); a=min(3.,d*.35); e=np.minimum(1,t/a)*np.minimum(1,(d-t)/a); return (x*e*e*(3-2*e)).astype(np.float32)
def flute(f,d,f0=None):
    t=np.arange(int(d*R))/R; g=np.clip(t/.16,0,1); ff=(f0 or f)*(1-g)+f*g; v=1+.0065*np.sin(2*np.pi*4.7*t)*np.clip((t-.45)/.6,0,1); ph=2*np.pi*np.cumsum(ff*v)/R; x=np.sin(ph)+.22*np.sin(2*ph)+.07*np.sin(3*ph)
    n=sosfilt(butter(2,[f*.9,f*1.3],"band",fs=R,output="sos"),rng.normal(0,1,len(t)))*.012; e=np.minimum(1,t/.13)*np.minimum(1,(d-t)/.35); return ((x+n)*e*(.8+.2*np.sin(np.pi*t/d))).astype(np.float32)
def bell(f,d=3.5):
    t=np.arange(int(d*R))/R; return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*q)*a for k,q,a in((1,1.1,1),(2.01,1.9,.5),(2.76,2.6,.4),(4.1,4,.2))).astype(np.float32)*np.minimum(1,t/.004).astype(np.float32)
SC=dict(secret=[0,1,5,7,8,12],plain=[0,2,4,7,9,12],hope=[0,2,4,7,9,11,12,14],story=[0,2,3,5,7,8,12],calm=[0,2,4,7,9,12]); CH=dict(secret=[[0,7,12],[1,8,13],[0,7,12],[5,8,12]],plain=[[0,7,16],[5,9,12],[-3,4,12],[0,7,12]],hope=[[0,7,16],[5,12,16],[7,11,14],[0,7,16]],story=[[0,7,15],[8,12,15],[5,8,12],[0,7,12]],calm=[[0,7,16],[5,9,12],[0,7,12],[7,11,14]]); h=lambda s:SA*2**(s/12)
SC.update(sad=[0,2,3,5,7,8],storm=[0,1,3,5,7,8],bhakti=[0,2,4,6,7,9,11,12]); CH.update(sad=[[0,7,15],[-4,3,12],[5,8,12],[0,7,15]],storm=[[-12,0,1],[-12,0,3],[-12,-4,1],[-12,0,1]],bhakti=[[0,7,16],[2,9,14],[7,11,14],[0,7,12]])      # the Peepal legend, 2 Jan: the music follows what is told
def drum(f=62,d=1.1):
    t=np.arange(int(d*R))/R; return (np.sin(2*np.pi*np.cumsum(f*(1+.9*np.exp(-t*26)))/R)*np.exp(-t*5.5)*np.minimum(1,t/.003)).astype(np.float32)
t=0
while t<D:                                                      # drone: pa sa sa Sa
    for k,s in enumerate((-5,0,0,-12)): add(string(h(s)),t+k*1.35,.055,(-.3,.2,.3,-.1)[k])
    t+=5.4
ends=[m[0] for m in MO[1:]]+[D]
for (a,m),b in zip(MO,ends):
    t=a;k=0
    while t<b-1:
        d=min(8.5,b-t+1.5); add(pad([h(s) for s in CH[m][k%4]],d),t,.020 if m!="hope" else .026,.1*(-1)**k); t+=7.0;k+=1
    t=a+(1.6 if m in("hope","story") else 3.4); s=rng.integers(2,4); last=None; dens={"secret":.35,"plain":.45,"hope":.8,"story":.7,"calm":.6,"sad":.55,"storm":.2,"bhakti":.9}[m]
    while t<b-3.5:                                              # flute phrases with long rests: the voice stays in front
        for q in range(rng.integers(3,6)):
            s=int(np.clip(s+rng.choice([-1,1,-1,1,2,-2]),0,len(SC[m])-1)); f=h(SC[m][s]+12); d=float(rng.choice([.7,.9,1.4])) if q<3 else 2.3
            if t+d<b: add(flute(f,d,last),t,.030 if m!="secret" else .022,.15); last=f
            t+=d*.93
        t+=float(rng.uniform(3,5.5))/dens*.6; last=None
    if m=="storm":                                              # a slow deep beat, like a heart
        for q in np.arange(a+.5,b-.8,1.75): add(drum(),q,.10); add(drum(),q+.32,.055)
    if m=="bhakti":
        for q in np.arange(a+2,b-1,2.8): add(bell(h(24+7*(int(q)%2))),q,.013,.3*(-1)**int(q))
    add(bell(h(24)),a+.05,.022,-.3); add(bell(h(31)),a+.4,.012,.3)
for t in (0.,): add(pad([h(-12),h(-5)],7),t,.06)
ir=rng.normal(0,1,(int(2.6*R),2))*np.exp(-np.arange(int(2.6*R))/R*2.6)[:,None]; ir=sosfilt(butter(3,1500,"low",fs=R,output="sos"),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))      # dark hall: a bright one hisses like rain (owner, 30 Dec)
W=[x+.28*fftconvolve(x,ir[:,i])[:N] for i,x in enumerate((L,Rr))]
y=np.stack(W,1); y=sosfilt(butter(2,90,"high",fs=R,output="sos"),y,axis=0); y=sosfilt(butter(2,3200,"low",fs=R,output="sos"),y,axis=0); e=np.minimum(1,np.arange(N)/R/.4)*np.minimum(1,(D-np.arange(N)/R)/2.5); y=y*e[:,None]; y/=np.abs(y).max()/.6; sf.write(OUT,y,R); print("music",D,"rms %.3f"%np.sqrt((y**2).mean()))
