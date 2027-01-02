# drawn still -> camera that really travels: depth by Depth Anything (CPU), near things move more than far ones
import cv2,sys,numpy as np,onnxruntime as ort,subprocess
F=lambda x:x.astype(np.float32)
def depth(a,m):
    s=ort.InferenceSession(m); h,w=a.shape[:2]; x=cv2.resize(a,(924,518),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255; x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)
    d=s.run(None,{s.get_inputs()[0].name:x})[0][0]; lo,hi=np.percentile(d,[2,98]); d=np.clip((d-lo)/(hi-lo),0,1).astype(np.float32); depth.raw=cv2.resize(d,(960,540),interpolation=cv2.INTER_CUBIC).clip(0,1); d=cv2.dilate(d,np.ones((9,9)))      # a little wider than the figure: the outline stays whole
    return cv2.GaussianBlur(cv2.resize(d,(960,540),interpolation=cv2.INTER_CUBIC),(0,0),4)
def fill(x,hole,r=6):      # carry the surroundings into the hole
    return cv2.inpaint(x,hole.astype(np.uint8)*255,r,cv2.INPAINT_TELEA)
def layers(a,model,T=None):
    D=depth(a,model); W,H=960,540; s=cv2.resize(a,(W,H),interpolation=cv2.INTER_AREA); raw=depth.raw
    t=T or cv2.threshold((raw*255).astype(np.uint8),0,255,cv2.THRESH_OTSU)[0]/255; fg=(raw>t).astype(np.uint8); fg=cv2.morphologyEx(fg,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(fg); fg=np.isin(lab,[i for i in range(1,n) if st[i,4]>900]).astype(np.uint8)
    gc=np.where(cv2.erode(fg,np.ones((9,9)))>0,cv2.GC_FGD,np.where(cv2.dilate(fg,np.ones((13,13)))==0,cv2.GC_BGD,np.where(fg>0,cv2.GC_PR_FGD,cv2.GC_PR_BGD))).astype(np.uint8); cv2.grabCut(s,gc,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK); fg=np.isin(gc,(1,3)).astype(np.uint8); fg=cv2.dilate(cv2.medianBlur(fg,5),np.ones((3,3)))
    hole=cv2.dilate(fg,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))); bg=fill(s,hole>0); big=cv2.resize(bg,(2880,1620),interpolation=cv2.INTER_CUBIC); hb=cv2.GaussianBlur(cv2.resize(hole.astype(np.float32),(2880,1620)),(0,0),3)[...,None]
    d8=(raw*255).astype(np.uint8); db=cv2.GaussianBlur(fill(d8,hole>0).astype(np.float32)/255,(0,0),14); df=cv2.GaussianBlur(fill(d8,cv2.erode(fg,np.ones((5,5)))==0).astype(np.float32)/255,(0,0),14); return fg.astype(np.float32),db,df,big,hb
def shot(img,out,sec,z0,z1,c0,c1,sway,push,model,fps=25):
    a=cv2.imread(img); h,w=a.shape[:2]; a=a[int(.03*h):int(.97*h),int(.03*w):int(.97*w)]; al,db,df,bigb,hb=layers(a,model); a=cv2.resize(a,(2880,1620),interpolation=cv2.INTER_LANCZOS4); a=cv2.addWeighted(a,1.3,cv2.GaussianBlur(a,(0,0),2),-.3,0); B=(a*(1-hb)+bigb*hb).astype(np.uint8); al=cv2.GaussianBlur(cv2.resize(al,(2880,1620),interpolation=cv2.INTER_CUBIC),(0,0),2.5); al=np.clip((al-.35)/.4,0,1)
    N=int(sec*fps); yy,xx=np.mgrid[0:270,0:480].astype(np.float32); xx=(xx+.5)/480; yy=(yy+.5)/270; rng=np.random.default_rng(3); P=np.c_[rng.uniform(0,1920,40),rng.uniform(0,1080,40),rng.uniform(1.2,3,40),rng.uniform(-1.2,.4,40),rng.uniform(-.8,-.1,40)]
    o=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1920x1080","-r",str(fps),"-i","-","-c:v","libx264","-crf","17","-preset","veryfast","-threads","2","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for k in range(N):
        q=k/(N-1); e=.25*q+.75*q*q*(3-2*q); z=z0*(z1/z0)**e; cx=c0[0]+(c1[0]-c0[0])*e; cy=c0[1]+(c1[1]-c0[1])*e; half=.5/z; cx=np.clip(cx,half+.02,.98-half); cy=np.clip(cy,half+.012,.988-half); cx+=.0012*np.sin(k*.11); cy+=.0010*np.sin(k*.083+1)
        u=cx+(xx-.5)/z; v=cy+(yy-.5)/z; sw=(e-.5)*sway; p=(e-.5)*push; mp=[]
        for D in (db,df):
            X,Y=u,v
            for _ in range(5): d=cv2.remap(D,F(X*960-.5),F(Y*540-.5),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)-.45; X=u-sw*d-(u-cx)*p*d; Y=v-(v-cy)*p*d
            mp.append((F(cv2.resize(F(X),(1920,1080))*2880-.5),F(cv2.resize(F(Y),(1920,1080))*1620-.5)))
        f=cv2.remap(B,*mp[0],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); g=cv2.remap(a,*mp[1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32); m=cv2.remap(al,*mp[1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[...,None]; f=f*(1-m)+g*m; m=np.zeros((1080,1920),np.float32)
        for r in P: cv2.circle(m,(int((r[0]+r[3]*k)%1920),int((r[1]+r[4]*k)%1080)),int(r[2]),.8,-1,cv2.LINE_AA)
        o.stdin.write(np.clip(f+cv2.GaussianBlur(m,(0,0),1.5)[...,None]*np.array([80,110,130]),0,255).astype(np.uint8).tobytes())
    o.stdin.close(); o.wait()
if __name__=="__main__":
    M=sys.argv[1]; which=sys.argv[2]
    {"a":lambda:shot("hf/d1-4101.jpg","pa.mp4",4.4,1.75,1.12,(.30,.40),(.5,.5),.05,.10,M),"b":lambda:shot("hf/d1-4101.jpg","pb.mp4",3.6,1.7,2.05,(.80,.36),(.76,.34),-.04,.10,M),"c":lambda:shot("hf/d2-4101.jpg","pc.mp4",4.2,1.1,1.42,(.47,.5),(.52,.46),-.05,.12,M),"d":lambda:shot("hf/d2-4101.jpg","pd.mp4",3.6,1.9,2.3,(.60,.70),(.53,.62),.05,.12,M)}[which]()
