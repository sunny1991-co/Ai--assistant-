import json,os,subprocess
seg=json.load(open('seg.json'));A=[];t=0
for x in seg: t+=x[3];A.append(t);t+=x[2]-x[1]
g=dict(A=A,TEND=t,E=lambda k:A[k]+seg[k][2]-seg[k][1]);exec(open('film/FILM.py').read().split('#==')[1],g);S=g['SHOTS'];D=g['D'];use={}
print(len(S),'shots',round(D,1),'mean',round(D/len(S),2)); L=[]
for i,s in enumerate(S):
    e=S[i+1][0] if i+1<len(S) else D; L.append(e-s[0]); use.setdefault(s[2],[]).append((round(s[3],2),round(s[3]+e-s[0],2),i))
print('shortest',round(min(L),2),'longest',round(max(L),2)); miss=[]
for c,u in sorted(use.items()):
    f=f'film/clips/{c}.mp4'; ok=os.path.exists(f); miss+=[] if ok else [c]; m=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f])) if ok else (5.03 if c in('n19','n43','n49','n40','wt2') else 4.03)
    w=('too long ' if any(y>m-.03 for _,y,_ in u) else '')+('overlap' if any(a[1]>b[0]+.02 for a,b in zip(sorted(u),sorted(u)[1:])) else '')
    if w: print(c,round(m,2),u,w)
print('not here yet:',miss)
