"""28 Dec: "na koi rok hai" is heard as "rog" (illness): no health promise in a Rashifal, the words go"""
import soundfile as sf,numpy as np
v,r=sf.read("v28.wav"); a,b=int(42.42*r),int(43.54*r); g=np.ones(len(v)); f=int(.02*r); g[a:b]=0; g[a-f:a]=np.linspace(1,0,f); g[b:b+f]=np.linspace(0,1,f)
sf.write("v28b.wav",v*(g if v.ndim==1 else g[:,None]),r)
