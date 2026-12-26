"""alive.py PICTURE.jpg NAME OUT.mp4: real motion inside a still picture without a GPU (Kaggle's queue can stand for hours): water, steam, flag, sun, breathing. 1080x1920, 30 frames a second.
Every picture has its own list of effects below; places are parts of the width and height."""
import sys,cv2,numpy as np,subprocess
W,H=1080,1920; N=165; cv2.setNumThreads(2)
gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); R=np.random.default_rng(3)
def noise(cell,k):                  # soft noise, twice as large as the picture, to be shifted
    n=R.standard_normal((int(2*H/cell)+3,int(2*W/cell)+3)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),1.); n=cv2.resize(n,(2*W,2*H),interpolation=cv2.INTER_CUBIC); return n/np.abs(n).max()*k
def blob(cx,cy,rx,ry,p=2): return np.exp(-(np.abs((gx/W-cx)/rx)**p+np.abs((gy/H-cy)/ry)**p)).astype(np.float32)
def flow(n,t,vx,vy): x,y=int(W/2+vx*t)%W,int(H/2+vy*t)%H; return n[y:y+H,x:x+W]
def run(im,name,out):
    P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-crf","11","-preset","veryfast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2HSV).astype(np.float32); f0=im.astype(np.float32); E=FX[name](f0,lab)
    for i in range(N):
        t=i/30; dx=np.zeros((H,W),np.float32); dy=dx.copy(); add=np.zeros((H,W,3),np.float32); base=f0; post=[]
        for e in E:
            r=e(t)
            if r[0]=="w": dx+=r[1]; dy+=r[2]
            elif r[0]=="a": add+=r[1]
            elif r[0]=="b": base=r[1]
            else: post.append(r[1])
        o=cv2.remap(base,gx-dx,gy-dy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
        for q in post: o=q(o)
        P.stdin.write(np.clip(o+add,0,255).astype(np.uint8).tobytes())
    P.stdin.close(); P.wait(); print(name,"ok",flush=True)
col=lambda b,g,r:np.array([b,g,r],np.float32)
def breath(cx,cy,rx,ry,a,T=3.2,ph=0): m=blob(cx,cy,rx,ry,4); return lambda t:("w",m*0,-m*a*np.sin(2*np.pi*t/T+ph))
def sway(cx,cy,rx,ry,ax,ay,T,ph=0,p=4): m=blob(cx,cy,rx,ry,p); return lambda t:("w",m*ax*np.sin(2*np.pi*t/T+ph),m*ay*np.sin(2*np.pi*t/T+ph+.6))
def leaves(mask,a,cell=70): n=noise(cell,1); return lambda t:("w",mask*a*np.sin(2*np.pi*t/2.6+flow(n,0,0,0)*5),mask*a*.5*np.sin(2*np.pi*t/2.1+flow(n,0,0,0)*7))
def steam(L,k=70):                  # L: places of the cups; thin smoke that climbs and bends
    n=noise(60,1); n2=noise(150,1)
    def f(t):
        s=np.zeros((H,W),np.float32)
        for j,(cx,cy,h,w) in enumerate(L):
            up=np.clip((cy-gy/H)/h,0,1); on=(gy/H<cy)*np.clip(up/.12,0,1)*np.clip(1-up,0,1)**1.3; bend=.45*w*np.sin(up*5-t*1.9+j*1.7)*up+.5*w*np.sin(up*9-t*2.7+j)*up**1.5; ww=w*(.22+.6*up); s+=np.exp(-((gx/W-cx-bend)/ww)**2)*on*(.55+.9*np.clip(flow(n,t,0,170)+.25*0,-.4,1))*(.8+.4*flow(n2,t,25,60))
        return ("a",(np.clip(s,0,1)*k)[...,None]*col(.9,.96,1))
    return f
def rays(cx,cy,k,w=9,sp=.12,mask=1):
    a=np.arctan2(gy-cy*H,gx-cx*W); d=np.hypot(gx-cx*W,gy-cy*H)/W; fall=np.exp(-d/.55)*np.clip(d/.08,0,1)*mask
    return lambda t:("a",(np.clip(np.sin(a*w+t*sp*w)+.6*np.sin(a*(w+4)-t*sp*1.4*w),0,2)*fall*k)[...,None]*col(.55,.85,1))
def glow(cx,cy,r,k,T=2.4,c=col(.45,.8,1)): m=np.exp(-((gx/W-cx)**2+((gy-cy*H)/W)**2)/r**2).astype(np.float32); return lambda t:("a",(m*k*(.5+.5*np.sin(2*np.pi*t/T)))[...,None]*c)
def cut(f0,m,dil=9): mk=cv2.dilate((m>.5).astype(np.uint8)*255,np.ones((dil,dil),np.uint8)); s=4; lo=cv2.resize(f0.astype(np.uint8),(W//s,H//s),interpolation=cv2.INTER_AREA); lo=cv2.inpaint(lo,cv2.resize(mk,(W//s,H//s),interpolation=cv2.INTER_NEAREST),5,cv2.INPAINT_TELEA); a=cv2.GaussianBlur(mk,(0,0),3)[...,None]/255.; return f0*(1-a)+cv2.resize(lo,(W,H),interpolation=cv2.INTER_CUBIC).astype(np.float32)*a
def fly(f0,m,box,vx,vy,amp=.18,T=.55,ph=0):          # a bird is lifted off the sky, beats its wings and crosses the picture; the hole is filled by cut()
    x0,y0,x1,y1=[int(v) for v in (box[0]*W,box[1]*H,box[2]*W,box[3]*H)]; A=cv2.GaussianBlur(m[y0:y1,x0:x1].astype(np.float32),(0,0),1.1); C=f0[y0:y1,x0:x1].copy(); C=cv2.inpaint(C.astype(np.uint8),(A<.6).astype(np.uint8)*255,3,cv2.INPAINT_TELEA).astype(np.float32); h,w=A.shape
    def post(t):
        k=1-amp*(1+np.sin(2*np.pi*t/T+ph)); M=np.array([[1,0,x0+vx*W*t],[0,k,y0+h*(1-k)*.6+vy*H*t]],np.float32)
        def q(o): a=cv2.warpAffine(A,M,(W,H))[...,None]; return o*(1-a)+cv2.warpAffine(C,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)*a
        return ("p",q)
    return post
def budh(f0,h):
    scx,scy,sr=-28/430*W,365/752*H,226/430*W; d=np.hypot(gx-scx,gy-scy); sun=np.clip((sr-d)/6,0,1); px,py,pr=218/430*W,370/752*H,50/430*W; pm=np.clip((pr-np.hypot(gx-px,gy-py))/3+.5,0,1)*(1-np.clip((sr+3-d)/8,0,1))
    rot=lambda g:cv2.warpAffine(f0,cv2.getRotationMatrix2D((scx,scy),g,1),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); hole=cv2.GaussianBlur((np.hypot(gx-px,gy-py)<pr*1.22).astype(np.float32),(0,0),14)[...,None]; hole=np.maximum(hole,cv2.GaussianBlur((pm>.02).astype(np.float32),(0,0),2)[...,None]); bg=f0*(1-hole)+(rot(34)*.5+rot(-33)*.5)*hole; n1,n2=noise(46,1),noise(120,1); tw=(h[...,2]>215)&(h[...,1]<90)&(d>sr*1.12); tw=cv2.GaussianBlur(tw.astype(np.float32),(0,0),1.5); nt=noise(30,1)
    def planet(t):
        s=np.clip((t-.25)/4.6,0,1); s=s*s*(3-2*s); mx=-s*.27*W; M=np.array([[1,0,mx],[0,1,0]],np.float32)
        def q(o):
            a=cv2.warpAffine(pm,M,(W,H))*(1-np.clip((sr+3-d)/8,0,1)); g=np.clip(1-.35*s,0,1); return o*(1-a[...,None])+cv2.warpAffine(f0,M,(W,H))*g*a[...,None]
        return ("p",q)
    return [lambda t:("b",bg),lambda t:("w",sun*(9*flow(n1,t,26,34)+12*flow(n2,t,-18,22)),sun*(9*flow(n1,t,-30,22)+12*flow(n2,t,20,26))),planet,lambda t:("a",(sun*26*np.clip(flow(n2,t,60,40)*1.6+.2,-.4,1))[...,None]*col(.25,.7,1)),lambda t:("a",(tw*70*np.sin(2*np.pi*t/1.3+flow(nt,0,0,0)*9))[...,None]*col(1,1,1)),rays(-.065,.485,20,11,.1,1-sun)]
def birds(f0,h,B,white):
    M=[];bg=f0
    for (x0,y0,x1,y1,vx,vy) in B:
        b=np.zeros((H,W),np.uint8); s=(slice(int(y0*H),int(y1*H)),slice(int(x0*W),int(x1*W))); g=f0[s].mean(2); sky=np.median(np.concatenate([g[0],g[-1],g[:,0],g[:,-1]])); b[s]=((g-sky>28) if white else (sky-g>22)).astype(np.uint8); b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); M.append(b.astype(np.float32)); bg=cut(bg,b,33 if white else 15)
    return bg,[fly(f0,cv2.dilate(m,np.ones((3,3))),(x0,y0,x1,y1),vx,vy,T=.5+.07*j,ph=j) for j,(m,(x0,y0,x1,y1,vx,vy)) in enumerate(zip(M,B))]
def dopahar(f0,h):
    B=[(.06,.315,.18,.39,.03,-.012),(.07,.47,.16,.54,.035,-.015),(.69,.205,.76,.262,-.022,-.012),(.815,.215,.94,.31,-.028,-.012)]; bg,F=birds(f0,h,B,True)
    m=((h[...,0]<16)&(h[...,1]>110)&(gy/H>.17)&(gy/H<.255)&(gx/W>.4)&(gx/W<.68)).astype(np.float32); m=cv2.GaussianBlur(cv2.dilate(m,np.ones((15,15))),(0,0),6); r=np.abs(gx/W-.505)
    return [lambda t:("b",bg),lambda t:("w",m*7*np.sin(r*34-t*6.2)*np.clip(r/.05,0,1),m*17*np.sin(r*30-t*6.2)*np.clip(r/.06,0,1)),rays(.505,.235,26,9,.14,cv2.GaussianBlur(cv2.morphologyEx(cv2.resize(np.clip((h[...,0]-85)/12,0,1),(W//4,H//4)),cv2.MORPH_CLOSE,np.ones((41,41))).repeat(4,0).repeat(4,1),(0,0),3)),glow(.505,.235,.17,26)]+F
def arghya(f0,h):
    B=[(.08,.155,.145,.195,.035,-.008),(.235,.11,.29,.145,.03,-.006),(.205,.21,.265,.24,.032,-.01),(.74,.125,.805,.158,-.03,-.008)]; bg,F=birds(f0,h,B,False); n=noise(90,1); wy=gy/H; water=np.clip((wy-.575)/.03,0,1)*(1-blob(.70,.66,.155,.19,8)*(wy<.815))*(1-np.clip((gx/W-.76)/.03,0,1)*(wy<.72)); d=np.hypot((gx/W-.335)*1.0,(wy-.806)*1.78*2.6); st=blob(.335,.69,.022,.115,6)
    return [lambda t:("b",bg),lambda t:("w",water*(5+9*np.clip((wy-.6)/.3,0,1))*(.7*np.sin(wy*210-t*3.1+3*flow(n,t,18,6))+.6*flow(n,t,30,12)),water*(5*np.exp(-d/.5)*np.sin(d*58-t*7.5))),lambda t:("w",st*3.0*np.sin(wy*240-t*26),st*13*np.sin(wy*95-t*30)),lambda t:("a",(st*34*np.clip(np.sin(wy*150-t*34+gx/W*90),0,1))[...,None]*col(.8,.95,1)),glow(.375,.41,.3,22,3.1),breath(.70,.33,.13,.14,4.5),sway(.80,.52,.035,.13,6,1.5,2.7)]+F
def phone(f0,h):
    lamp=blob(.05,.55,.14,.1); return [breath(.60,.55,.36,.22,6,2.4),sway(.54,.27,.17,.13,7,5,2.1),sway(.40,.38,.10,.09,6.5,4.5,2.1,.1),breath(.62,.80,.2,.08,2.5,2.4,.6),glow(.05,.56,.3,30,1.7),sway(.59,.363,.05,.02,0,5,.36,0,4)]
def paisa(f0,h):
    g=lambda t:(lambda s:s*s*(3-2*s))(np.clip((t-.3)/1.5,0,1)); give=blob(.80,.47,.26,.10,6); take=blob(.33,.62,.36,.14,6); mon=blob(.55,.52,.30,.10,6); al=np.clip(give+mon*.9+take*.9,0,1)
    return [lambda t:("w",al*(16*np.sin(2*np.pi*t/3.4)),al*(13*np.sin(2*np.pi*t/3.4+.8))),lambda t:("w",-give*0,give*6*np.sin(2*np.pi*t/1.7)*.0),glow(.21,.345,.13,45,1.3),glow(.63,.215,.13,45,1.9)]
def chai(f0,h): return [breath(.60,.5,.28,.2,5,3.0),sway(.63,.27,.13,.12,6,3.5,2.8),sway(.27,.64,.22,.13,5,5,2.4),steam([(.255,.735,.19,.05),(.395,.735,.2,.05),(.52,.735,.18,.05)],75),glow(.05,.3,.45,16,3.4)]
def mehman(f0,h):
    leaf=((h[...,0]>28)&(h[...,0]<75)&(h[...,1]>60)&(gy/H<.42)).astype(np.float32); leaf=cv2.GaussianBlur(cv2.dilate(leaf,np.ones((9,9))),(0,0),7); return [leaves(leaf,7),breath(.33,.62,.22,.17,6,2.2),breath(.76,.62,.22,.17,6,2.0,.8),sway(.355,.46,.11,.075,6,5,1.7),sway(.67,.42,.12,.075,-7,5,1.5),steam([(.335,.572,.12,.04),(.602,.573,.12,.04)],60)]
FX=dict(budh=budh,dopahar=dopahar,arghya=arghya,phone=phone,paisa=paisa,chai=chai,mehman=mehman)
if __name__=="__main__":
    im=cv2.imread(sys.argv[1]); h,w=im.shape[:2]; s=max(W/w,H/h); im=cv2.resize(im,(int(np.ceil(w*s)),int(np.ceil(h*s))),interpolation=cv2.INTER_LANCZOS4); y,x=(im.shape[0]-H)//2,(im.shape[1]-W)//2; im=im[y:y+H,x:x+W]; b=cv2.GaussianBlur(im,(0,0),1.6); im=np.clip(im.astype(np.float32)*1.35-b.astype(np.float32)*.35,0,255).astype(np.uint8); run(im,sys.argv[2],sys.argv[3])
