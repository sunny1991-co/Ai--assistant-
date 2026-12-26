# every shot, twelve moments across, for one good look:  faces.py film.mp4 outprefix
import cv2,sys,numpy as np
c=cv2.VideoCapture(sys.argv[1]); F=[]
while 1:
    ok,f=c.read()
    if not ok: break
    F.append(cv2.resize(f,(240,427)))
cut=[0]+[i for i in range(1,len(F)) if np.abs(F[i].astype(int)-F[i-1]).mean()>18]+[len(F)]; rows=[np.hstack([F[a+int((b-a-1)*q/9)] for q in range(10)]) for a,b in zip(cut,cut[1:]) if b-a>=12]
print(len(rows),[round(x/30,1) for x in cut])
for j in range(0,len(rows),5): cv2.imwrite(f"{sys.argv[2]}{j//5}.png",np.vstack(rows[j:j+5]))
