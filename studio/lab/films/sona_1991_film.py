import json
SEG=[("../"+x[0] if not x[0].startswith("/") else x[0],*x[1:]) for x in json.load(open("../seg.json"))]
#==
D=TEND+3.2
def L(k,*sh):                              # shots of one line: (clip, length, start in the clip, zoom, centre); the last one lasts until the next line
    t=max(0,A[k]-.3) if k else 0; r=[]
    for c,d,q,*o in sh: r.append((t,"act",c,q,1.0,o[0] if o else (1.0,1.04),o[1] if len(o)>1 else (.5,.45),{})); t+=d
    return r
SHOTS=[]
for x in [
(0,("rsplash",.75,7.0),("b1",2.9,.1),("wt2g",0,.3)),
(1,("b2",2.1,.6),("m3",0,.5)),
(2,("n2",2.75,0),("m51",0,0)),
(3,("rdesert",3.2,0),("rtanker",0,0)),
(4,("rship",2.4,.5,(1.7,1.62),(.2,.62)),("rmoney3",0,0,(2.0,2.1),(.3,.33))),
(5,("n6",3.3,0),("n27",0,0)),
(6,("n7",3.95,0),("rmoney3",0,5.4,(2.3,2.35),(.34,.36))),
(7,("n8",0,0)),
(8,("n10",3.4,0,(1.0,1.06)),("rbangles",0,0)),
(9,("n12",0,.3)),
(10,("b4",3.6,.3),("m13",0,.2)),
(11,("b5",0,.4)),
(12,("rlondon",1.85,0),("n16",0,0)),
(13,("n17",3.75,0),("n18",0,0)),
(14,("rhammer",1.7,.4),("n19",0,.3,(1.12,1.2),(.35,.55))),
(15,("n20",0,0)),
(16,("m15",2.7,.6),("m21",2.3,.4),("n23",0,0)),
(17,("n23",1.1,1.6,(1.2,1.2)),("n24",0,0)),
(18,("n25",1.5,2.45,(1.75,1.78),(.5,.32)),("wt2",0,0)),
(19,("m22",3.8,.15),("m51",0,1.3,(1.3,1.38),(.35,.45))),
(20,("rbokeh",1.2,3.6,(1.9,2.05),(.15,.75)),("m28",0,1.9)),
(21,("wt2b",1.9,1.95),("n24b",1.5,2.2),("n18",0,1.9,(1.3,1.36),(.45,.5))),
(22,("m31",0,.4)),
(23,("m47",3.6,.2),("m32",0,.2)),
(24,("rpress",2.2,0),("m34",0,.2)),
(25,("n36",3.95,0),("rbars",0,3.6)),
(26,("rgold1",1.25,6.3),("rmoney3",1.8,7.15,(2.1,2.2),(.3,.33)),("n37",0,0)),
(27,("n40",2.75,0,(1.16,1.2),(1.0,.45)),("rfact",1.5,1.0),("rmill",1.4,0),("n39",0,0)),
(28,("rweld",1.9,0),("rtea",0,0)),
(29,("n41",3.0,0),("n42",0,0)),
(30,("m3",1.7,2.2,(1.9,2.0),(.68,.92)),("m43",0,.1)),
(31,("rlondon",1.5,3.0,(1.25,1.28),(.6,.4)),("n44",0,0)),
(32,("n47",2.5,0),("rgold1",0,4.0)),
(33,("rcloud2",2.0,0),("m46",3.6,.2),("n47",1.4,2.5),("rbangles",0,6.0)),
(34,("rmum0",2.8,0),("rmum1",2.7,0),("rmarket",0,0)),
(35,("n49",4.4,0),("m50",0,.1))]: SHOTS+=L(*x)
Y0=905
c=lambda k,d,e,t,h=1,s=76:(A[k]+d,min(E(k)+e,D),t,h,Y0,s)       # few words, only what has to stay in the head
CAP=[c(0,.0,.0,"बंबई, जुलाई 1991",1,88),c(1,3.8,.5,"देश का सोना"),c(3,.3,-3.2,"एक साल पहले, 1990",1,84),c(6,3.4,.4,"डॉलर: बस कुछ हफ़्तों के"),c(9,.0,.6,"सोना... गिरवी",1,100),c(11,.1,.5,"क़रीब 47 टन",1,100),c(12,3.0,.4,"काग़ज़ नहीं, सोना",0),
c(17,.0,-1.5,"ताड़देव, बंबई",0),c(23,4.8,.4,"चार उड़ानें"),c(26,1.6,-2.2,"क़रीब 40 करोड़ डॉलर"),c(28,2.7,.6,"नवंबर 1991",1,88),c(29,2.3,.5,"क़र्ज़ चुक गया",1,92),c(32,.0,.5,"2009: 200 टन सोना ख़रीदा"),c(33,2.7,-3.2,"880 टन में से..."),c(33,5.4,.4,"740 टन, अपनी ज़मीन पर",1,84),c(35,.2,-2.4,"1991 याद है?",1,92)]
SCENE={k:dict(place=k,who={},voice_over=True) for k in {s[2] for s in SHOTS}}
SR=48000
def MUSIC(add,tone,D):
    import subprocess
    def snd(n,t0,d,g,at=0,fade=.35):          # a real sound: name, start in the film, length, level, start in the recording
        x=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-stream_loop","-1","-ss",str(at),"-t",str(d),"-i",f"../snd/{n}.mp3","-ac","1","-ar",str(SR),"-f","f32le","-"]),np.float32).copy()
        x=x/(np.sqrt(np.mean(x**2))+1e-6)*.06; x=np.clip(x,-.7,.7); k=min(int(fade*SR),len(x)//2); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); add(x,t0,g)
    # own music, four moods: worry (one low note, few strokes) / the secret night (a pulse that gets quicker) / silence / the way home (major)
    W=[(73.4,110,146.8,174.6),(58.3,116.5,146.8,174.6),(65.4,98,130.8,155.6),(55,110,138.6,164.8)]; H=[(65.4,98,130.8,164.8),(87.3,130.8,174.6,220),(73.4,110,146.8,174.6),(98,146.8,196,246.9)]
    def pad(q,t,d,g):
        for f in q[1:]: add(tone(f,d+1.2,.32,(1,.35,.12),a=1.0),t,g); add(tone(f*1.003,d+1.2,.32,(1,.2),a=1.2),t,g*.6)
        add(tone(q[0],d,.7,(1,.5,.2),a=.06),t,g*1.5)
    quiet=[(A[9]-.9,A[9]+.1),(A[17]+2.0,A[18]-.1),(A[25]+3.4,A[26]-.2)]; hush=lambda t:any(a<=t<=b for a,b in quiet)
    t=0;k=0
    while t<D-1:                                # chords
        q=(H if t>A[27]-.4 else W)[k%4]
        if not hush(t): pad(q,t,4.4,.055)
        t+=4.4;k+=1
    mel=[0,2,3,2,1,2,0,1]; t=A[2];k=0
    while t<D-2:                                # a lonely plucked tune, only where the voice leaves room
        q=(H if t>A[27]-.4 else W)[int(t/4.4)%4]
        if not hush(t) and not A[16]-.3<t<A[21]: add(tone(q[1:][mel[k%8]%3]*2*(2 if mel[k%8]==3 else 1),1.8,2.6,(1,.4,.15)),t,.032)
        t+=1.1;k+=1
    t=.1                                        # 29 Dec: tension from the first second (owner: the beginning was slow)
    while t<A[2]-.2: add(tone(49,.6,8,(1,.5,.2),a=.004),t,.26); add(tone(47,.5,10,(1,.4),a=.004),t+.2,.15); t+=.8
    t=A[16]-.3                                  # the van on the road: heart beat, quicker and quicker until it stops
    while t<A[17]+2.0:
        p=(t-A[16])/(A[17]+2-A[16]); add(tone(55,.5,9,(1,.5,.2),a=.004),t,.30); add(tone(52,.4,11,(1,.4),a=.004),t+.17,.18); add(tone(220,.10,30,(1,.3),a=.002),t+.0,.03); t+=.95-.42*max(0,p)
    t=A[18]
    while t<A[21]: add(tone(49,.6,8,(1,.5,.2),a=.004),t,.30); add(tone(47,.5,10,(1,.4),a=.004),t+.2,.18); t+=1.0 if t<A[20] else .62
    for m,g in ((3,.28),(6,.22),(9,.42),(11,.3),(16,.35),(24,.3),(29,.25),(33,.3)): add(tone(49,3.0,1.4,(1,.5,.25),a=.01),A[m]-.1,g)
    for i,f in enumerate((261.6,329.6,392,523.2)): add(tone(f,3.2,1.2,(1,.4,.15),a=.01),A[29]+2.4+i*.16,.05); add(tone(f,3.2,1.2,(1,.4,.15),a=.01),A[33]+5.3+i*.16,.05)
    exec(open("sounds_map.py").read(),dict(snd=snd,A=A,E=E,D=D))
