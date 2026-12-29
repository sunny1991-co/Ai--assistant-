import json,difflib,re
import soundfile as sf,numpy as np
g={'__name__':'x'}; exec(compile(open('long.py').read(),'l','exec'),g); O=g['OUT']; N=[x for x in O if x[0]=='n']; W=json.load(open('whn.json')); P=[0,7,14,21,28,34]
n=lambda s:re.sub(r'[^\u0900-\u097f0-9a-zA-Z]','',s); C={}
for b,t in enumerate((2,2,1,2,1)):
    f=f'bn{b+1}-{t}'; L=N[P[b]:P[b+1]]; a,sr=sf.read(f'v/{f}.wav'); a=a if a.ndim==1 else a[:,0]; h=int(sr*.01); e=np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0,len(a)-h,h)]); th=max(e.max()*.02,.002); q=e<th
    H='';T=[]
    for w,s,z in W[f]:
        w=n(w)
        for i,c in enumerate(w): H+=c;T.append(s+(z-s)*i/max(1,len(w)))
    S='';pos=[]
    for x in L: pos.append(len(S)); S+=n(x[2])
    m=[(i+k,T[j+k]) for i,j,l in difflib.SequenceMatcher(None,S,H,autojunk=False).get_matching_blocks() for k in range(l) if l>1]
    runs=[];i=0
    while i<len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]: j+=1
            if j-i>=12: runs.append((i/100,j/100))
            i=j
        else: i+=1
    on=[runs[0][1] if runs and runs[0][0]<.05 else 0]; off=[]
    for p in pos[1:]:
        est=np.interp(p,[x[0] for x in m],[x[1] for x in m]); r=max((r for r in runs if abs((r[0]+r[1])/2-est)<1.3),key=lambda r:(r[1]-r[0])-.25*abs((r[0]+r[1])/2-est)); off.append(r[0]);on.append(r[1]); print(f,round(est,2),'silence',r,round(r[1]-r[0],2))
    off.append(runs[-1][0] if runs[-1][1]>len(q)/100-.05 else len(q)/100)
    for x,s,z in zip(L,on,off): C[x[1]]=(f,round(max(0,s-.05),2),round(z+.1,2),x[2]); print('  ',x[1],round(s,2),round(z,2),round(len(n(x[2]))/(z-s),1))
C['28+2']=('bn4-1s',0,5.91,C['28+2'][3])        # the second take says अब twice
old=json.load(open('/home/user/Ai--assistant-/studio/lab/films/balaji_seg_old.json')); print(old[0],len(old)); print('old rate',round(np.mean([len(n(x[-1]))/(x[2]-x[1]) for x in old]),1))
E=[]
for k,key,t in O:
    if k=='n': c=C[key]; E.append([int(key[1:]) if str(key)[0]=='=' else key,f'v/{c[0]}.wav',c[1],c[2],t])
    else: o=old[int(key)]; E.append([int(key),o[0],o[1],o[2],o[-1]]); assert n(o[-1])==n(t),(key,o[-1],t)
json.dump(E,open('seg.json','w'),ensure_ascii=False,indent=0); print(len(E),'lines',round(sum(x[3]-x[2] for x in E),1),'s')
