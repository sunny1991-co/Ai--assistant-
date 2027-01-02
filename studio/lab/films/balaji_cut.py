import json,re,numpy as np,soundfile as sf
L=[x.strip() for x in open('/home/user/Ai--assistant-/studio/lab/scripts/khoj/2026-12-29-balaji-2.txt') if x.strip()]
T={"bt1-2":[0,5.6,13.7,21.6,30.2,36.4,45.1,50.2],"bt2-1":[0,5.9,17,27.6,35.8,41.8,47.1,57],"bt3-1":[0,5.5,14,22.6,28,36.1,45,52.1,59.9],"bt4-1":[0,5.7,13.8,22.7,29.5,38.2,45.2,51.8,55.2],"bt5-1":[0,5.9,19.2,26.9,31.9,40.1,48.4]}
out=[];n=0
for f,ts in T.items():
    x,r=sf.read(f"v/{f}.wav"); h=int(.01*r); e=np.array([np.sqrt(np.mean(x[j:j+h]**2)) for j in range(0,len(x)-h,h)]); idx=np.where(e>.006)[0]
    gaps=[(p*.01+.01,q*.01) for p,q in zip(idx,idx[1:]) if q-p>18]; cut=[(0,idx[0]*.01)]
    for t in ts[1:]:
        c=[g for g in gaps if abs((g[0]+g[1])/2-t)<1.3]; g=max(c,key=lambda g:(g[1]-g[0])-.25*abs(g[1]-t)); cut.append(g)
    cut.append((idx[-1]*.01+.02,0))
    for i in range(len(ts)):
        a,b=cut[i][1],cut[i+1][0]; out.append([f"v/{f}.wav",round(max(0,a-.05),2),round(b+.12,2),.5,"n",L[n]]); k=len(re.sub(r"[^\w]","",L[n])); print(n,f,round(a,2),round(b,2),"gap",round(cut[i][1]-cut[i][0],2),"rate",round((b-a)/k,3),L[n][:30]); n+=1
json.dump(out,open("seg.json","w"),ensure_ascii=False,indent=0); print(n,sum(b-a for _,a,b,*_ in out))
