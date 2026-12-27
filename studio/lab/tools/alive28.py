"""28 Dec Rashifal: the effects of alive.py for its own pictures, while the GPU queue stands.  alive28.py NAME... (run in the Rashifal's folder) -> clips/s28_NAME.mp4"""
import sys,os,cv2,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import alive as A
from alive import *
def flames(f0,h,y0=0,y1=1,k=55):   # every small lamp flickers by itself
    m=((h[...,2]>225)&(h[...,0]>8)&(h[...,0]<34)&(gy/H>y0)&(gy/H<y1)).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(m); keep=np.zeros((H,W),np.float32)
    for i in range(1,n):
        if 25<st[i,4]<9000: keep[l==i]=1
    s=cv2.GaussianBlur(cv2.dilate(keep,np.ones((13,13))),(0,0),7); g=np.clip(cv2.GaussianBlur(keep,(0,0),34)*6,0,1); q=cv2.resize(R.random((24,14)).astype(np.float32),(W,H),interpolation=cv2.INTER_NEAREST)*6.28
    f=lambda t:np.sin(t*11+q)*.5+np.sin(t*17.3+q*2)*.5
    return [lambda t:("w",s*3.2*np.sin(t*7+q),s*6*f(t)),lambda t:("a",(g*k*.5*f(t))[...,None]*col(.25,.62,1))]
def mist(cx,cy,rx,ry,k,vx=46,vy=-14): n1,n2=noise(230,1),noise(110,1); m=blob(cx,cy,rx,ry,2); return lambda t:("a",(m*np.clip(flow(n1,t,vx,vy)+.5*flow(n2,t,vx*1.6,vy)+.1,0,1)*k)[...,None]*col(.82,.93,1))
def water(y,k=1.): n=noise(80,1); wy=gy/H; m=np.clip((wy-y)/.03,0,1); return lambda t:("w",m*k*(9*np.sin(wy*190-t*3.4+3*flow(n,t,20,8))+7*flow(n,t,34,14)),m*k*4*np.sin(wy*120-t*4.1))
def trunk(cx,y0,y1,rx,a,T=3.4,ph=0): u=np.clip((gy/H-y0)/(y1-y0),0,1); m=u*u*(3-2*u)*np.exp(-(np.abs((gx/W-cx)/rx)**4))*(1-np.clip((gy/H-y1-.02)/.05,0,1)); return lambda t:("w",m*a*np.sin(2*np.pi*t/T+ph),m*a*.12*np.cos(2*np.pi*t/T+ph))
def flag(f0,h): m=((h[...,0]<18)&(h[...,1]>120)&(gy/H<.12)&(gx/W>.36)&(gx/W<.6)).astype(np.float32); m=cv2.GaussianBlur(cv2.dilate(m,np.ones((19,19))),(0,0),7); x=np.clip(gx/W-.355,0,1); return lambda t:("w",m*6*np.sin(x*40-t*7)*np.clip(x/.05,0,1),m*20*np.sin(x*36-t*7)*np.clip(x/.08,0,1))
D={
"h1":lambda f,h:[water(.80)]+flames(f,h,.45,.86)+[trunk(.83,.38,.62,.12,20),sway(.57,.36,.06,.09,9,2,2.3),breath(.36,.44,.26,.14,6,3.4),glow(.27,.175,.3,16,3.8,col(1,.95,.85)),sway(.09,.47,.05,.08,8,2,2.7)],
"h2":lambda f,h:[trunk(.78,.42,.76,.15,24),sway(.41,.41,.10,.11,14,3,2.4),breath(.25,.5,.2,.18,6,3.2),glow(.12,.33,.16,50,.9),glow(.94,.33,.16,50,1.1,)]+flames(f,h,.25,.4),
"h3":lambda f,h:[sway(.49,.475,.115,.075,17,2,1.9),glow(.43,.63,.3,26,3.1)]+flames(f,h,.66,.92)+[leaves(((h[...,0]>28)&(h[...,0]<80)&(h[...,1]>70)).astype(np.float32),5)],
"h5":lambda f,h:[breath(.30,.62,.42,.2,15,3.6),sway(.70,.47,.17,.13,2,5,3.6),glow(.11,.08,.2,30,3.3,col(1,.85,.6)),glow(.8,.32,.2,16,2.1)],
"h6":lambda f,h:[sway(.54,.25,.2,.15,11,4,2.9),breath(.62,.5,.27,.13,6,2.6),glow(.17,.73,.2,60,1.3),glow(.49,.75,.1,40,.8,col(.2,.5,1)),glow(.25,.105,.08,40,1.2),glow(.15,.27,.08,35,1.7)],
"h7":lambda f,h:[sway(.40,.29,.22,.14,9,5,3.0),sway(.74,.40,.2,.12,8,5,2.5,1),breath(.28,.52,.25,.14,5,3.1),sway(.35,.71,.13,.05,13,2,2.2),glow(.03,.33,.3,30,2.4)],
"h8":lambda f,h:[sway(.24,.41,.10,.07,6,4,2.8),sway(.66,.50,.11,.08,6,5,2.1),sway(.60,.70,.13,.05,8,7,1.3),sway(.74,.29,.09,.07,7,3,3.1,1),breath(.27,.55,.2,.1,5,3.1),rays(-.1,.1,16,9,.1)],
"h9":lambda f,h:[sway(.25,.64,.24,.10,2,13,1.6),sway(.28,.20,.26,.17,6,7,2.6),sway(.83,.28,.2,.16,8,8,1.2),sway(.68,.56,.15,.13,10,3,.9),glow(.36,.635,.05,60,.7)],
"h10":lambda f,h:[sway(.37,.69,.2,.06,3,14,.95),sway(.26,.33,.16,.10,8,6,1.7),sway(.80,.35,.16,.11,-8,6,1.5),breath(.16,.6,.2,.16,5,2.6),breath(.82,.62,.2,.16,5,2.4,1),rays(.55,.1,20,9,.12),sway(.45,.6,.08,.12,7,3,1.4)],
"h11":lambda f,h:[sway(.50,.31,.16,.13,8,5,2.4),sway(.52,.60,.32,.17,9,9,2.1),(lambda n,m:lambda t:("w",m*12*np.sin(gx/W*26-t*4.2+2*flow(n,0,0,0)),m*3*np.sin(gx/W*30-t*4.2)))(noise(150,1),blob(.52,.68,.27,.13,6)),glow(.2,.08,.5,18,3.2)],
"h12":lambda f,h:[sway(.38,.35,.17,.15,8,6,1.9),sway(.45,.52,.07,.08,5,12,.9),sway(.77,.39,.18,.13,6,5,2.6,1),breath(.7,.62,.2,.12,5,2.7),mist(.5,.25,.6,.3,55)],
"h13":lambda f,h:[sway(.35,.40,.18,.13,7,10,.75),sway(.73,.40,.18,.12,-7,9,.85,.7),breath(.2,.58,.22,.12,7,1.5),breath(.78,.62,.2,.12,7,1.7,1),rays(-.05,.1,22,9,.12)],
"h15":lambda f,h:[flag(f,h),mist(.35,.58,.5,.16,120),mist(.7,.93,.6,.09,70,-40),sway(.49,.82,.11,.12,8,2,2.3),sway(.80,.34,.12,.05,5,2,1.3),sway(.5,.47,.09,.07,3,4,2.6),rays(.05,.2,14,9,.1)],
"h16":lambda f,h:[sway(.31,.42,.14,.10,7,10,.8),sway(.71,.42,.14,.10,-7,10,.9,.8),breath(.3,.58,.18,.1,7,1.6),breath(.73,.58,.18,.1,7,1.8,1),steam([(.33,.555,.10,.035),(.69,.555,.10,.035)],60),rays(.0,.05,14,9,.1)],
"h17":lambda f,h:[sway(.58,.32,.18,.16,8,6,2.7),breath(.5,.6,.36,.14,7,3.0),sway(.88,.645,.035,.045,7,9,.55),glow(.88,.65,.2,60,.45,col(.3,.65,1)),glow(.88,.65,.5,22,.7)],
"h18":lambda f,h:[sway(.27,.42,.15,.12,8,6,2.4),sway(.25,.58,.13,.05,7,10,1.3),sway(.75,.38,.14,.10,8,10,.8),sway(.66,.62,.14,.10,14,4,1.4),breath(.85,.6,.16,.14,6,1.8),rays(.0,.12,16,9,.1)],
}
if __name__=="__main__":
    A.FX=D
    for n in sys.argv[1:]:
        im=cv2.imread(f"new/god-{n}.jpg"); h,w=im.shape[:2]; s=max(W/w,H/h); im=cv2.resize(im,(int(np.ceil(w*s)),int(np.ceil(h*s))),interpolation=cv2.INTER_LANCZOS4); y,x=(im.shape[0]-H)//2,(im.shape[1]-W)//2; A.run(im[y:y+H,x:x+W],n,f"clips/s28_{n}.part.mp4"); os.replace(f"clips/s28_{n}.part.mp4",f"clips/s28_{n}.mp4")
