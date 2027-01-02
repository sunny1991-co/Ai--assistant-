"""flicker.py CLIP... : things that stand in the picture for one or two frames only (blobs of the smoothing).
Prints NAME, second and share of the picture (per thousand) of the worst spot; >2 is worth a look."""
import sys,cv2,numpy as np
for p in sys.argv[1:]:
    c=cv2.VideoCapture(p); F=[]
    while True:
        ok,x=c.read()
        if not ok: break
        F.append(cv2.resize(x,(320,180),interpolation=cv2.INTER_AREA).astype(np.int16))
    best=(0,0)
    for k in (1,2):
        for t in range(k,len(F)-k):
            a,b,m=F[t-k],F[t+k],F[t]; lo=np.minimum(a,b)-45; hi=np.maximum(a,b)+45
            bad=((m<lo)|(m>hi)).any(2)&(np.abs(a-b).max(2)<30)
            bad=cv2.morphologyEx(bad.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); s=bad.mean()*1000
            if s>best[0]: best=(s,t/30)
    print(f"{best[0]:6.2f} {best[1]:5.2f}s {p.split('/')[-1]}",flush=True)
