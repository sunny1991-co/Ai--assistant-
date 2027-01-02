import sys,cv2,numpy as np,subprocess,mediapipe as mp; from mediapipe.tasks import python as Pp; from mediapipe.tasks.python import vision as V
S="/tmp/claude-0/s/645502887385/scratchpad/"
L=V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=Pp.BaseOptions(model_asset_path=S+"mp/face.task"),num_faces=1,min_face_detection_confidence=.12,min_face_presence_confidence=.12))
c=cv2.VideoCapture("old/q22-aansu.mp4"); F=[]
while 1:
    o,f=c.read()
    if not o: break
    F.append(f)
H,W=F[0].shape[:2]; P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","16","-i","-","-c:v","libx264","-crf","9","-pix_fmt","yuv420p","clips_hd/q22.mp4"],stdin=subprocess.PIPE); x0,x1,y0,y1=430,1000,330,860; last=None; R=[]
for i,f in enumerate(F):
    q=L.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(f[y0:y1,x0:x1,::-1]))).face_landmarks
    if q: last=np.array([(p.x*(x1-x0)+x0,p.y*(y1-y0)+y0) for p in q[0]])
    p=last; m=np.zeros((H,W),np.uint8); poly=np.int32([p[k] for k in (253,263,447,454,323,361,288,397,365,379,378,291,425,330)]); cv2.fillPoly(m,[poly],255); m=cv2.dilate(m,np.ones((9,9),np.uint8)); 
    low=np.zeros_like(m); low[int(p[291][1]):int(p[152][1]+12),int(p[291][0]):int(p[454][0]-4)]=255; m=cv2.bitwise_or(m,low)
    # the eye stays
    for k in ((263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466),): e=np.int32([p[z] for z in k]); em=cv2.dilate(cv2.fillPoly(np.zeros_like(m),[cv2.convexHull(e)],255),np.ones((11,11),np.uint8)); m[em>0]=0
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); K1=np.ones((1,19),np.uint8); op=cv2.morphologyEx(g,cv2.MORPH_OPEN,K1); hv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); skin=((hv[...,0]<17)&(hv[...,1]>75)&(hv[...,2]>120)).astype(np.uint8)
    l=np.roll(skin,11,1); r=np.roll(skin,-11,1); both=cv2.erode(((l>0)&(r>0)).astype(np.uint8),np.ones((3,1),np.uint8)); th=((cv2.GaussianBlur(cv2.subtract(g,op),(0,0),1)>6)&(m>0)&(both>0)).astype(np.uint8)*255; n_,lab,st,_=cv2.connectedComponentsWithStats(th)
    for z in range(1,n_):
        if st[z][3]<14: th[lab==z]=0
    th=cv2.dilate(th,np.ones((7,7),np.uint8)); f2=cv2.inpaint(f,th,7,cv2.INPAINT_TELEA); a=cv2.GaussianBlur(th,(0,0),2)[...,None]/255.; o=(f*(1-a)+f2*a).astype(np.uint8); P.stdin.write(o.tobytes())
    if i%6==0: R.append(np.vstack([cv2.resize(z[380:760,480:860],(300,300)) for z in (f,o)]))
P.stdin.close(); P.wait(); cv2.imwrite("t3.png",np.hstack(R))
