"""talk.py: a still picture speaks. Mouth opens with the voice (jaw warp, dark inside, tongue, teeth), eyes blink, head sways. render(pic,faces,env,n,dst): env[name] = opening 0..1 per frame."""
import numpy as np,cv2,subprocess
F={"p2":{"papa":dict(up=[(196,396),(202,402),(209,411),(218,421),(228,426),(246,428.6),(258,427),(264,422)],chin=457,open=20,eyes=[(211,321,241,357),(269,324,287,360)],head=(225,360,75))},
"p4":{"papa":dict(up=[(278,610),(286,617),(298,623),(312,625.5),(322,628)],chin=648,open=15,eyes=[],head=(315,570,75))},
"p8":{"papa":dict(up=[(229,579),(235,590),(245,601),(255,608),(269,610),(283,608),(291,601)],chin=643,open=20,eyes=[(244,515,270,539)],head=(235,540,85)),
      "beti":dict(up=[(532,652),(541,657),(555,658.4),(569,656),(579,648),(586,643)],chin=677,open=19,eyes=[(562,574,592,604),(523,579,534,601)],head=(575,600,75))},
"p9":{"papa":dict(up=[(244.5,502),(256,509),(266,515),(278.7,522),(301,525),(314,521)],lo=[(244.5,502),(256,517),(273.6,530),(299,534),(314,532)],chin=568,open=17,rest=.3,eyes=[(253,398,289,432),(329,409,351,435)],head=(290,440,95)),
      "beti":dict(up=[(468.5,548),(475,544.5),(489,546.8),(509,548),(527.5,543),(543,530),(552.5,525)],lo=[(468.5,548),(477.6,571.7),(491,575),(509,574),(530,564),(545.6,541),(553.6,525)],chin=602,open=15,rest=.25,eyes=[(514,447,564,480),(442,452,469,485)],head=(505,500,90))}}
def quiet(cx,cy,s,eyes): return dict(up=[(cx-5,cy),(cx+5,cy)],chin=cy+20,open=0,eyes=eyes,head=(cx,cy,s))       # a face that only listens: blinks, sways, breathes
F["p2"]["kid"]=quiet(450,560,60,[(408,539,436,577)])
F["p3"]={"kid":quiet(285,460,110,[(199,433,257,499),(326,450,380,510)])}
F["p6"]={"kid":quiet(275,440,85,[(299,377,359,432),(186,435,249,483)])}
F["p7"]={"papa":quiet(290,290,90,[(243,273,282,302),(320,279,347,308)]),"beti":quiet(500,490,70,[(438,453,474,487),(514,450,553,487)])}
F["g1"]={"radha":quiet(250,620,80,[(230,621,258,646),(281,609,299,633)]),"kanha":quiet(530,610,80,[(490,610,504,632),(526,611,557,635)])}
F["g2"]={"kanha":quiet(372,665,85,[(327,650,359,673),(387,650,420,673)]),"radha":quiet(558,640,40,[(544,628,555,639),(565,626,577,638)])}
F["g3"]={"radha":quiet(215,665,80,[(176,642,209,662),(240,642,262,664)]),"kanha":quiet(575,600,80,[(531,592,560,618),(590,587,626,611)])}
F["g4"]={"radha":quiet(265,630,80,[(231,626,263,650),(285,619,302,641)]),"kanha":quiet(510,630,80,[(471,623,488,645),(513,624,546,649)])}
F["c1"]={"dimaag":dict(up=[(300,752),(320,734),(345,721),(370,716),(402,715),(430,720),(455,732),(482,753)],lo=[(300,752),(320,740),(345,730),(370,727),(402,726),(430,731),(455,740),(482,753)],chin=835,open=46,rest=.6,front=.5,eyes=[(216,504,342,625),(437,504,558,625)],head=(386,640,190))}
F["c3"]={"dimaag":dict(up=[(266,738),(285,744),(301,752),(343,760),(384,762),(431,758),(468,750),(490,746)],chin=832,open=46,front=.5,eyes=[(212,520,338,641),(438,522,563,648)],head=(384,650,190))}
F["k1"]={"shiv":dict(up=[(340,670),(360,668),(375,667),(390,668),(405,667),(420,668),(435,669.5)],chin=745,open=23,front=.5,eyes=[],head=(388,600,130))}
F["k3"]={"parvati":dict(lid=1,up=[(354,555.5),(372,559),(387,560),(403,561),(422,560),(438,558),(456,554.7)],chin=636,open=21,front=.5,eyes=[(299,433,374,464),(432,433,512,464)],head=(405,510,110))}
F["k4"]={"shiv":dict(up=[(252,662),(265,662.5),(280,665),(296,669.5)],chin=733,open=11,front=.65,eyes=[(232,545,265,570)],head=(250,620,110)),"parvati":dict(up=[(497,664),(510,658),(525,654),(539,651)],chin=725,open=11,front=.4,eyes=[(526,545,562,577)],head=(545,620,110))}
F["k6"]={"shiv":dict(up=[(301,579),(307,586),(315,591),(325,594),(333,595)],chin=627,open=9,front=.6,eyes=[],head=(305,555,65))}
F["c2"]={"ungli":dict(up=[(260,762),(292,791),(326,806),(360,813),(391,814.5),(428.6,811.5),(462.7,803.7),(490,786.6),(512,761)],lo=[(260,762),(282,792),(319.5,814),(360,822.5),(391,824),(428.6,820.7),(462.7,810.5),(490,792),(512,761)],chin=900,open=36,front=.5,eyes=[(235,582,342,693),(432,582,539,693)],head=(388,690,150))}
F["c4"]={"dimaag":dict(up=[(214,799.5),(235,789),(255.6,780.7),(271,778),(287,777),(302,782),(315,790),(324.5,797)],chin=870,open=32,front=.55,eyes=[(122,628,220,720),(285,624,352,712)],head=(240,720,150)),"ungli":dict(up=[(534,734),(546,746),(566,754),(594,756),(617,749),(633,734)],chin=790,open=14,front=.5,eyes=[(524,659,564,703),(600,659,645,703)],head=(584,695,65))}
# 25 Dec, the trident film in the owner's look
F["v1"]={"shiv":dict(lid=1,up=[(345,661),(360,659),(378,657.5),(397,660.7),(417,658.2),(437,660.7),(449,661)],chin=748,open=23,front=.5,eyes=[],head=(398,590,130))}
F["v2"]={"nandi":quiet(402,640,120,[])}
F["v3"]={"parvati":dict(lid=1,up=[(328,481.7),(345,486.7),(360,489.5),(375,492),(395,489.5),(412,485.5),(428,478.7)],chin=561,open=20,front=.5,eyes=[(288,367,348,399),(401,366,460,397)],head=(375,440,110))}
F["v4"]={"shiv":dict(lid=1,up=[(229,663),(250,666.7),(265,665.5),(280,669.5),(297,670),(305,666.7)],chin=739,open=15,front=.6,eyes=[],head=(265,620,105)),"parvati":dict(lid=1,up=[(473,696.7),(483,702.7),(497,706.7),(512,706),(527,702.7),(552,696)],chin=766,open=15,front=.42,eyes=[(527,603,573,628)],head=(530,660,95))}
F["v5"]={"ganesh":quiet(240,525,80,[])}
F["v5b"]={"ganesh":quiet(385,480,140,[])}
F["v6"]={"shiv":dict(up=[(290,596),(305,602.5),(322.5,607),(335,612.5),(346,616),(357.5,615.5),(370,611),(380,606)],chin=669,open=17,front=.6,eyes=[],head=(335,550,95)),"ganesh":quiet(545,610,80,[])}
F["v7"]={"shiv":quiet(257,474,95,[]),"parvati":quiet(583,574,85,[]),"ganesh":quiet(382,817,75,[])}
# 25 Dec, the quilt film in the owner's look: both speak, and the bodies laugh, sob, pull and run
F["r1"]={"kanha":dict(up=[(212,733),(225,737.5),(238,740),(250,740),(260,736),(268,726)],chin=783,open=15,front=.6,eyes=[],head=(215,700,85)),"radha":dict(up=[(528,712),(531,702),(537,697),(548,697),(558,701),(566,710),(571,722)],lo=[(528,712),(531,735),(538,740),(550,741),(562,738),(569,730),(571,722)],chin=771,open=9,rest=.56,eyes=[],head=(545,690,70))}
F["r2"]={"radha":dict(up=[(217,677),(224,674.5),(232,672.5),(240,670.5),(245.5,671.5)],chin=696,open=14,front=.55,eyes=[],head=(230,650,55)),"kanha":dict(up=[(552,645),(558,648),(570,650),(580,649),(587,647)],lo=[(552,645),(558,657),(565,665),(573,667),(581,661),(587,647)],chin=688,open=5,rest=.5,eyes=[],head=(590,620,55))}
F["r3"]={"kanha":dict(up=[(213,728),(222,727),(240,724),(255,721),(264,720)],lo=[(213,728),(220,738),(232,746),(242,748),(253,745),(260,737),(264,720)],chin=778,open=5,rest=.5,eyes=[],head=(230,690,85)),"radha":quiet(560,670,70,[])}
F["r4"]={"kanha":dict(up=[(227,726.5),(238,719.5),(250,716),(262,715.5),(270,718.5)],chin=765,open=16,front=.5,eyes=[(170,635,218,676),(257,632,300,672)],head=(235,680,95),lid=1),"radha":dict(up=[(525,719),(532,718.5),(540,719.5),(548,718.5),(556,719)],chin=760,open=14,front=.5,eyes=[],head=(560,690,70))}
F["r5"]={"kanha":dict(up=[(251,720),(265,718),(285,712),(305,706),(322,699),(330,697)],lo=[(251,720),(262,732),(278,739),(293,741),(308,738),(318,729),(325,715),(330,697)],chin=782,open=5,rest=.65,eyes=[],head=(255,690,90)),"radha":dict(up=[(434,705),(442,700),(455,699),(470,699),(485,702),(505,710)],lo=[(434,705),(442,722),(452,737),(463,743),(478,741),(492,731),(502,718),(505,710)],chin=781,open=5,rest=.58,eyes=[],head=(490,690,80))}
F["r6"]={"kanha":dict(up=[(340,650),(355,656.5),(372,660.5),(392,663.5),(412,662.5),(430,660),(445,655.5),(453,650.5)],chin=742,open=22,front=.5,eyes=[],head=(390,600,150))}
FLICK={"p4":.07,"p3":.05}                                                                                  # lamp light that trembles
def curve(pts,xs): p=np.array(pts,float); return np.interp(xs,p[:,0],p[:,1])
def smooth(a,s): return cv2.GaussianBlur(a.astype(np.float32),(0,0),s) if s>0 else a
def envelope(x,sr,n,fps=30):
    """opening 0..1 per frame from the sound: quick to open, a little slower to close, with the small closures of consonants"""
    h=sr//fps; e=np.array([np.sqrt(np.mean(x[max(0,i*h-h//2):i*h+h]**2)+1e-12) if i*h<len(x) else 0 for i in range(n)]); r=np.percentile(e[e>.01],90) if (e>.01).any() else 1
    e=np.clip((e/r-.12)/.88,0,1.15)**.75; o=np.zeros(n); v=0.
    for i in range(n): v+=(e[i]-v)*(.75 if e[i]>v else .5); o[i]=v
    return o
VOW={"ा":(1.,1.),"ि":(.38,1.),"ी":(.4,1.),"ु":(.34,.55),"ू":(.34,.5),"े":(.58,1.),"ै":(.72,1.),"ो":(.66,.62),"ौ":(.8,.7),"आ":(1.,1.),"अ":(.62,.95),"इ":(.38,1.),"ई":(.4,1.),"उ":(.34,.55),"ऊ":(.34,.5),"ए":(.58,1.),"ऐ":(.72,1.),"ओ":(.66,.62),"औ":(.8,.7),"ॉ":(.8,.75),"ऑ":(.8,.75)}
def syllables(txt):
    """(starts with closed lips?, opening, width, length) for every spoken syllable"""
    out=[]
    for w in txt.replace("़","").split():
        w="".join(c for c in w if "\u0900"<=c<="\u097f" and c not in "।॥"); r=[]; i=0
        while i<len(w):
            c=w[i]
            if c in VOW and c<"क": r.append([False,*VOW[c],1.5 if VOW[c][0]>.36 and c not in "अइउ" else 1.]); i+=1; continue
            if "क"<=c<="ह":
                lab=c in "पफबभम"; f=c in "व"; i+=1
                while i+1<len(w) and w[i]=="्": lab=lab or w[i+1] in "पफबभम"; i+=2
                v=(.6,.95); L=1.
                if i<len(w) and w[i] in VOW: v=VOW[w[i]]; L=1.5 if w[i] in "ाीूेैोौॉ" else 1.; i+=1
                elif i>=len(w) and r: v=(.0 if lab else .16,.9); L=.55          # last consonant without its vowel
                r.append([lab,*v,L]); continue
            i+=1
        out+=r
    return out
def visemes(x,sr,n,lines,fps=30):
    """lines: (start, end, words) in seconds. Per frame: opening 0..1 and width 0..1; the letters say the shape, the sound says how much and when"""
    amp=envelope(x,sr,n,fps); o=np.zeros(n*4); w=np.ones(n*4); F4=fps*4
    e=np.array([np.sqrt(np.mean(x[max(0,int((i/F4-.012)*sr)):int((i/F4+.012)*sr)+1]**2)+1e-12) for i in range(n*4)])
    for a,b,txt in lines:
        sy=syllables(txt); i0,i1=int(a*F4),min(int(b*F4),n*4-1); q=e[i0:i1]; on=np.where(q>.10*q.max())[0]
        if not len(on) or not sy: continue
        voiced=np.where(q>.10*q.max(),1.,.12); cum=np.cumsum(voiced); cum/=cum[-1]; L=np.array([s[3] for s in sy]); cut=np.concatenate([[0],np.cumsum(L)/L.sum()]); at=i0+np.searchsorted(cum,cut); at[-1]=i1
        for k,s in enumerate(sy):                                               # closed lips fall on the nearest dip of the sound
            if s[0] and 0<k: r=int(.07*F4); lo=max(i0,at[k]-r); at[k]=lo+int(np.argmin(e[lo:at[k]+r]))
        at=np.maximum.accumulate(at)
        for k,(lab,op,wd,_) in enumerate(sy):
            p,r=at[k],max(at[k]+1,at[k+1]); m=r-p; u=np.arange(m)/m; shape=op*np.clip(np.sin(np.pi*np.clip(u*.86+.12,0,1)),0,1)**.55; shape=np.maximum(shape,(.0 if lab else .2)*op)
            if lab: c=min(m,max(5,int(.05*F4))); shape[:c]=0
            o[p:r]=shape[:max(0,len(o[p:r]))]; w[p:r]=wd
    g=lambda s:(lambda k:k/k.sum())(np.exp(-np.arange(-int(4*s),int(4*s)+1)**2/(2*s*s)))
    o=np.convolve(o,g(1.9),"same"); w=np.convolve(w,g(6),"same"); loud=np.interp(np.arange(n*4)/4,np.arange(n),np.clip(amp,0,1)); o=np.clip(o*(.72+.28*loud)*1.5,0,1.08)
    return np.stack([o[::4],w[::4]])
def render(path,faces,env,n,dst,t0=0.,seed=1,K=2,fps=30):
    im=cv2.imread(path); h,w=im.shape[:2]; im=cv2.resize(im,(w*K,h*K),interpolation=cv2.INTER_LANCZOS4).astype(np.float32); H,W=im.shape[:2]; rng=np.random.default_rng(seed)
    P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-c:v","libx264","-crf","12","-preset","ultrafast","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
    G=[]
    for name,f in faces.items():
        cx,cy,s=f["head"]; x0,x1=int(max(0,cx-2.6*s)*K),int(min(w,cx+2.6*s)*K); y0,y1=int(max(0,cy-2.4*s)*K),int(min(h,cy+2.6*s)*K); X,Y=np.meshgrid(np.arange(x0,x1)/K,np.arange(y0,y1)/K); X=X.astype(np.float32); Y=Y.astype(np.float32)
        xs=X[0]; U=curve(f["up"],xs); L=curve(f.get("lo",f["up"]),xs); L=np.maximum(L,U); a,b=f["up"][0][0],f["up"][-1][0]; u=np.clip((xs-a)/(b-a),0,1); ins=((xs>=a)&(xs<=b))
        prof=np.clip(np.sin(np.pi*u),0,1)**.6*ins; side=np.exp(-np.maximum(0,np.maximum(a-xs,xs-b))**2/(2*7**2)); jaw=np.maximum(prof,.0); jaw=np.convolve(np.pad(np.maximum(prof,.35*side),12,mode="edge"),np.ones(25)/25,"valid")*side
        bl=[]; t=rng.uniform(.5,1.6)
        while t<n/fps: bl.append(t); t+=rng.uniform(1.8,3.6)
        G.append((name,f,x0,x1,y0,y1,X,Y,U,L,prof,jaw,bl,np.exp(-((X-cx)**2+(Y-cy)**2)/(2*(1.05*s)**2)),rng.uniform(0,6)))
    for i in range(n):
        fr=im.copy(); T=t0+i/fps
        for name,f,x0,x1,y0,y1,X,Y,U,L,prof,jaw,bl,hw,ph in G:
            tr=env.get(name,np.zeros((2,n))); e=float(tr[0][i]); ga=np.convolve(tr[0],np.ones(11)/11,"same")[i]; op=f["open"]*e; wd=1-(1-float(tr[1][i]))*min(1,e*4)
            flip=abs(f["up"][0][0]-f["head"][0])>abs(f["up"][-1][0]-f["head"][0]); xs=X[0]; a,b=f["up"][0][0],f["up"][-1][0]; uu=(xs-a)/(b-a); front=1-f.get("front",.62); uu=.5+(uu-(.5 if False else f.get("front",.6)))/max(wd,.4)+(f.get("front",.6)-.5)*1.; prof=np.clip(np.sin(np.pi*np.clip(uu,0,1)),0,1)**.6*(prof>0) if wd<.98 and "lo" not in f else prof
            mx,my=X.copy(),Y.copy(); gap0=(L-U); s=f.get("rest",1.) if "lo" in f else 1.; s=s+(1.05-s)*min(1,e*1.4) if "lo" in f else 1.; new=gap0*s+op*prof; new=np.where(prof>0,new,gap0*0)   # new opening height per column
            shift=np.where(prof>0,new-gap0,op*jaw)
            sh=cv2.GaussianBlur(shift.astype(np.float32).reshape(1,-1),(0,0),2.2*K if "lo" not in f else 2.6*K,borderType=cv2.BORDER_REPLICATE).ravel()
            low=U+np.maximum(new,0); d=Y-low[None]; reach=(f["chin"]-U.max())*1.0+26
            fall=np.clip(1-np.maximum(0,d-(f["chin"]-L.max()))/(30+op+(1.3*float(gap0.max())*max(0,1-s) if "lo" in f else 0)),0,1); fall=fall*fall*(3-2*fall)
            below=d>=0; my=np.where(below,Y-sh[None]*fall,my)
            inside=(Y>U[None])&(d<0)&(prof[None]>0)
            if "lo" in f: my=np.where(inside,U[None]+(Y-U[None])*(gap0/np.maximum(new,.01))[None],my)
            lids=[]
            for bx0,by0,bx1,by1 in f["eyes"]:                                       # upper lid slides down
                b=max([max(0,1-abs(i/fps-t-.09)/.09) for t in bl] or [0]); b=min(1,b*1.35)
                if b>0 and (by1-by0>60 or f.get("lid")): lids.append((bx0,by0,bx1,by1,b)); continue                                                      # big cartoon eyes get a painted lid
                if b>0:
                    c=(bx0+bx1)/2; hx=(bx1-bx0)/2+3; hh=(by1-by0); ell=np.sqrt(np.clip(1-((X-c)/hx)**2,0,1)); top=by0+hh/2-hh/2*ell-1; bot=by0+hh/2+hh/2*ell+1; lid=top+(bot-top)*b; m=(Y>=top)&(Y<=lid)&(ell>0); my=np.where(m,top-np.minimum((lid-Y)*.28,4.5+.0*hh)*(.6 if hh>60 else 1)-(3.5 if hh>60 else 1.2),my)
            slow=np.convolve(tr[0],np.ones(27)/27,"same")[i]; sc=f["head"][2]/75; bw=min(1,slow*1.9)*(.65+.35*np.sin(2*np.pi*.9*T+ph))
            for bx0,by0,bx1,by1 in f["eyes"]: my+=3.4*sc*bw*np.exp(-((X-(bx0+bx1)/2)/(.75*(bx1-bx0)))**2-((Y-by0+.42*(by1-by0))/(.36*(by1-by0)+2))**2)      # brows rise with the voice
            cxh,_,sh_=f["head"]; my+=1.5*sc*np.sin(2*np.pi*.27*T+ph)/(1+np.exp(-(Y-f["chin"]-.45*sh_)/(.16*sh_)))*np.exp(-((X-cxh)/(1.7*sh_))**2)      # breath
            mx+=hw*(1.9*np.sin(2*np.pi*.23*T+ph)+.8*np.sin(2*np.pi*.61*T)); my+=hw*(1.1*np.sin(2*np.pi*.31*T+ph)-4.2*ga)
            out=cv2.remap(im,(mx*K).astype(np.float32),(my*K).astype(np.float32),cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
            if "lo" not in f and op>.4:
                hy=hw*(1.1*np.sin(2*np.pi*.31*T+ph)-4.2*ga); hx_=hw*(1.9*np.sin(2*np.pi*.23*T+ph)+.8*np.sin(2*np.pi*.61*T)); YY=Y+hy; XX=X+hx_; Ux=np.interp(XX,X[0],U); Nx=np.interp(XX,X[0],op*prof); v=(YY-Ux)/np.maximum(Nx,.01); xx=(XX-f["up"][0][0])/(f["up"][-1][0]-f["up"][0][0])
                m=((YY>Ux)&(YY<Ux+Nx)).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),.9*K/2); amb=np.clip(im[int(U.mean()*K)-20:int(U.mean()*K),int(X[0][0]*K)+0:].mean()/110,.35,1.1)
                ins=np.empty(out.shape,np.float32); ins[:]=(18,14,38); tong=np.clip((v-.45)/.35,0,1)*np.exp(-((xx-.55)/.28)**2); ins+=tong[...,None]*(np.array([58,52,128],np.float32)); teeth=(np.clip((.26-v)/.1,0,1)*np.clip((Nx-3.5)/3,0,1)*np.exp(-((xx-.6)/.22)**4)); ins+=teeth[...,None]*np.array([150,170,180],np.float32); ins*=amb
                out=out*(1-m[...,None])+ins*m[...,None]
            for bx0,by0,bx1,by1,b in lids:
                XX=X+hw*(1.9*np.sin(2*np.pi*.23*T+ph)+.8*np.sin(2*np.pi*.61*T)); YY=Y+hw*(1.1*np.sin(2*np.pi*.31*T+ph)-4.2*ga); c=(bx0+bx1)/2; hx=(bx1-bx0)/2+3; hh=by1-by0; ell=np.sqrt(np.clip(1-((XX-c)/hx)**2,0,1)); mid=by0+hh/2; r_=hh/2+3; lo_=mid-r_*ell+(2*r_*ell)*(b*(.94+.06*ell)); 
                col=np.median(im[int((by1+7)*K):int((by1+13)*K),int((c-.25*hx)*K):int((c+.25*hx)*K)].reshape(-1,3),0); vv=np.clip((YY-by0)/hh,0,1); skin=col[None,None]*(.84+.2*np.sin(np.pi*np.clip(vv*.9+.1,0,1))[...,None]-.05*np.abs((XX-c)/hx)[...,None])
                sm=lambda q:np.clip(q*K/2+.5,0,1); mk=(sm(YY-(mid-r_*ell))*sm(lo_-YY)*(ell>0))[...,None]; out=out*(1-mk)+skin*mk; ls=(np.clip(1.5-np.abs(YY-lo_)/(1.9+1.2*ell),0,1)*(ell>.05))[...,None]; out=out*(1-ls)+np.array([30,24,48],np.float32)*ls
            edge=np.minimum(np.minimum(X-X.min(),X.max()-X),np.minimum(Y-Y.min(),Y.max()-Y)); k=np.clip(edge/12,0,1)[...,None]; fr[y0:y1,x0:x1]=fr[y0:y1,x0:x1]*(1-k)+out*k
        pk=path.split("/")[-1][:-4]
        if pk in ("g1","g2","g4"):                                              # the whole body: tug of war, running, a happy sway
            if i==0: GX,GY=np.meshgrid(np.arange(W)/K,np.arange(H)/K); GX=GX.astype(np.float32); GY=GY.astype(np.float32); up=1/(1+np.exp((GY-1010)/45)); ins=1/(1+np.exp(-(GY-470)/30))
            if pk=="g1": q=np.sin(2*np.pi*1.15*T); q=np.sign(q)*abs(q)**.7; s1=np.tanh((GX-405)/110); dx=up*ins*(9*q+7*np.sin(2*np.pi*1.15*T+1.2)*s1); dy=up*ins*(3*np.sin(2*np.pi*2.3*T)*s1)
            elif pk=="g2": g_=np.exp(-((GX-385)/210)**2-((GY-900)/330)**2); g3=np.exp(-((GX-590)/75)**2-((GY-740)/130)**2); dy=-g_*13*abs(np.sin(2*np.pi*1.7*T))+g3*-5*abs(np.sin(2*np.pi*1.3*T+1)); dx=g_*7*np.sin(2*np.pi*1.7*T+.5)
            else: g_=up*ins; dx=g_*4.5*np.sin(2*np.pi*.7*T); dy=g_*0
            fr=cv2.remap(fr.astype(np.float32),((GX-dx)*K).astype(np.float32),((GY-dy)*K).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if pk in ("r1","r2","r3","r4","r5","r6"):                                  # quilt film: whole bodies move, the floor stays
            if i==0:
                GX,GY=np.meshgrid(np.arange(W)/K,np.arange(H)/K); GX=GX.astype(np.float32); GY=GY.astype(np.float32); mid={"r1":440,"r2":384,"r3":470,"r4":440,"r5":405,"r6":9999}[pk]
                top=1/(1+np.exp(-(GY-(300 if pk=="r6" else 360))/32)); hi=np.clip((1260-GY)/520,0,1); hi=hi*hi*(3-2*hi); GL=top*hi/(1+np.exp((GX-mid)/22)); GR=top*hi-GL; E=np.clip(np.minimum(GX,W/K-GX)/45,0,1); GL=GL*E; GR=GR*E
            t_=i/fps; hop=lambda f,p=0.: abs(np.sin(np.pi*f*T+p)); sw=lambda f,p=0.: np.sin(2*np.pi*f*T+p); z=lambda a: 1-np.exp(-t_/a)
            if pk=="r1": dx=GL*3*sw(1.1)+GR*(4*sw(5.3)*hop(.9)+5*sw(.8)); dy=-GL*15*hop(3.4)+GR*(9*sw(1.7)-4*hop(5.3))
            elif pk=="r2": q=sw(1.25); q=np.sign(q)*abs(q)**.6; dx=(GL+GR)*13*q+(GL-GR)*4*sw(2.5); dy=-GL*9*max(0,-q)-GR*9*max(0,q)
            elif pk=="r3": dx=GL*8*sw(1.9)+GR*(10*sw(1.6)-26*z(.8)); dy=-GL*20*hop(3.8)-GR*22*hop(3.2,.6)
            elif pk=="r4": dx=GL*22*z(.5)+GR*(3*sw(.6)+7*z(.7)); dy=GL*9*z(.5)-GR*5*hop(1.4)**6
            elif pk=="r5": dx=GL*(8*sw(.8)+6)+GR*(8*sw(.8)-6); dy=-GL*15*hop(3.6)-GR*15*hop(3.6,.9)
            else: dx=GL*13*sw(.75); dy=-GL*10*hop(1.5)
            fr=cv2.remap(fr.astype(np.float32),((GX-dx)*K).astype(np.float32),((GY-dy)*K).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if pk in FLICK: a_=FLICK[pk]*(.5*np.sin(2*np.pi*2.7*T)+.3*np.sin(2*np.pi*6.1*T+1)+.3*np.sin(2*np.pi*1.1*T+2)); fr=fr*(1+a_*np.clip(fr[...,2:3]/90,0,1))
        P.stdin.write(np.clip(fr,0,255).astype(np.uint8).tobytes())
    P.stdin.close(); P.wait()
