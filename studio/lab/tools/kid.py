"""kid.py TAKE.wav OUT.wav WARP F0 [breath] start-end ... : only the child's lines get a small child's mouth (higher formants) and an uneven, slightly breathy voice."""
import sys,numpy as np,soundfile as sf,pyworld as pw
src,out,warp,mul,br=sys.argv[1],sys.argv[2],*map(float,sys.argv[3:6]); x,r=sf.read(src); x=x.astype(np.float64); y=x.copy(); rng=np.random.default_rng(4)
for s in sys.argv[6:]:
    a,b=[int(float(v)*r) for v in s.split("-")]; seg=x[a:b].copy(order="C"); f0,t=pw.harvest(seg,r,f0_floor=120,f0_ceil=800); f0=pw.stonemask(seg,f0,t,r); sp=pw.cheaptrick(seg,f0,t,r,f0_floor=120); ap=pw.d4c(seg,f0,t,r)
    n=sp.shape[1]; k=np.arange(n)/warp; i=np.minimum(k.astype(int),n-2); w=k-i; sp2=np.exp(np.log(sp[:,i])*(1-w)+np.log(sp[:,i+1])*w)
    m=len(f0); wob=np.interp(np.arange(m),np.arange(0,m+12,12),rng.normal(0,1,len(np.arange(0,m+12,12)))); med=np.median(f0[f0>0]); f=np.where(f0>0,med*(f0/med)**1.12*mul*(1+.012*wob),0)   # livelier melody, a small tremble
    ap2=np.clip(ap+br*np.linspace(0,1,n)[None]*(1-ap),0,1); z=pw.synthesize(np.ascontiguousarray(f),np.ascontiguousarray(sp2),np.ascontiguousarray(ap2),r)[:b-a]; z=np.pad(z,(0,b-a-len(z))); z*=np.sqrt((seg**2).mean()/((z**2).mean()+1e-12)); q=int(.012*r); e=np.ones(b-a); e[:q]=np.linspace(0,1,q); e[-q:]=e[:q][::-1]; y[a:b]=x[a:b]*(1-e)+z*e
sf.write(out,y/max(1,np.abs(y).max()/.97),r)
