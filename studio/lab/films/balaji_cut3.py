"""Puts the twelve picture lines (voice bn6-1) into seg.json. Run in the bala folder with the lab python."""
import json,difflib,re,sys,shutil,os; sys.path[:0]=["/home/user/Ai--assistant-/studio/lab/films"]
import soundfile as sf,numpy as np
from balaji_pics3 import D
f='bn6-1'; n=lambda s:re.sub(r'[^\u0900-\u097f]','',s); a,sr=sf.read(f'v/{f}.wav'); a=a if a.ndim==1 else a[:,0]; h=int(sr*.01); e=np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0,len(a)-h,h)]); q=e<max(e.max()*.02,.002)
runs=[];i=0
while i<len(q):
    j=i
    while j<len(q) and q[j]: j+=1
    if j-i>=20: runs.append((i/100,j/100))
    i=max(j,i+1)
H='';T=[]
for w,s,z in json.load(open(f'wh-{f}.json')):
    w=n(w)
    for i,c in enumerate(w): H+=c;T.append(s+(z-s)*i/max(1,len(w)))
Q='';pos=[]
for _,_,t in D: pos.append(len(Q));Q+=n(t)
m=[(i+k,T[j+k]) for i,j,l in difflib.SequenceMatcher(None,Q,H,autojunk=False).get_matching_blocks() for k in range(l) if l>1]
on=[runs[0][1] if runs[0][0]<.05 else 0];off=[]
for p in pos[1:]:
    est=np.interp(p,[x[0] for x in m],[x[1] for x in m]); r=max((r for r in runs if abs(sum(r)/2-est)<1.5),key=lambda r:(r[1]-r[0])-.3*abs(sum(r)/2-est)); off.append(r[0]);on.append(r[1])
off.append(runs[-1][0] if runs[-1][1]>len(q)/100-.05 else len(q)/100)
if not os.path.exists('seg-before-d.json'): shutil.copy('seg.json','seg-before-d.json')
G=json.load(open('seg-before-d.json'))
for (after,key,t),s,z in zip(D,on,off):
    i=next(i for i,x in enumerate(G) if x[0]==after); G.insert(i+1,[key,f'v/{f}.wav',round(max(0,s-.05),2),round(z+.1,2),t]); print(key,round(s,2),round(z,2),round(len(n(t))/(z-s),1))
r=[len(n(x[4]))/(x[3]-x[2]) for x in json.load(open('seg-before-d.json'))]; print('old rate',round(np.mean(r),1),'| lines',len(G),'voice',round(sum(x[3]-x[2] for x in G),1))
json.dump(G,open('seg.json','w'),ensure_ascii=False,indent=0); json.dump(G,open('/home/user/Ai--assistant-/studio/lab/films/balaji_seg.json','w'),ensure_ascii=False,indent=0)
