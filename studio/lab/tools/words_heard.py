"""Are all words of a film heard? run in the work folder: seg.json (lines) and chk/t*.json (whisper pieces of the mix). Lines it does not hear must be heard alone, whisper skips sentences in long pieces (30 Dec: 12 of 85 skipped, all were clear)."""
import json,glob,re
t=[]
for f in sorted(glob.glob('chk/t*.json'),key=lambda f:int(re.findall(r't(\d+)',f)[-1])): t+=json.load(open(f))
W=lambda s:[re.sub('[़ंँा-्]','',w) for w in re.sub(r'[^\u0900-\u097f ]',' ',s).split()]     # consonants only: spelling by ear differs
J=json.load(open('seg.json')); a=[];own=[]
for k,x in enumerate(J):
    for ch in ''.join(W(x[4])): a.append(ch); own.append(k)
b=''.join(''.join(W(x[2])) for x in t); n,m=len(a),len(b)
import numpy as np
D=np.zeros((n+1,m+1),np.int32); D[0]=np.arange(m+1); B=np.frombuffer(b.encode('utf-32-le'),np.uint32); r=np.arange(m+1)
for i in range(1,n+1):
    c=D[i-1,:-1]+(B!=ord(a[i-1])); q=np.empty(m+1,np.int32); q[0]=i; q[1:]=np.minimum(c,D[i-1,1:]+1); D[i]=np.minimum.accumulate(q-r)+r
i,j=n,m; bad={}; 
while i>0:
    if j>0 and D[i,j]==D[i-1,j-1]+(b[j-1]!=a[i-1]): bad[own[i-1]]=bad.get(own[i-1],0)+(b[j-1]!=a[i-1]); i-=1;j-=1
    elif D[i,j]==D[i-1,j]+1: bad[own[i-1]]=bad.get(own[i-1],0)+1; i-=1
    else: j-=1
L=[own.count(k) for k in range(len(J))]; print("letters",n,"heard",m,"wrong share",round(sum(bad.values())/n,3))
for k,x in enumerate(J):
    s=bad.get(k,0)/L[k]
    if s>.3: print(x[0],round(s,2),x[4][:90])
