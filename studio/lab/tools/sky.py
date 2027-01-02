import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops
L=Image.open("np3/mesh-l.jpg").convert("RGB"); G=Image.open("pics/mesh-g.jpg").convert("RGB"); W,H=L.size
a=np.asarray(L).astype(float); rows=np.array([np.median(a[r,:40],axis=0) for r in range(H)]); rows=np.stack([np.convolve(np.pad(rows[:,c],30,"edge"),np.ones(61)/61,"valid") for c in range(3)],1)
rng=np.random.default_rng(4); sky=np.repeat(rows[:,None,:],W,1)+rng.normal(0,1.5,(H,W,1)); im=Image.fromarray(np.clip(sky,0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
for _ in range(70):
    x,y,b,r=rng.integers(0,W),rng.integers(0,600),int(rng.integers(90,220)),rng.choice([.6,1,1.4]); d.ellipse((x-r,y-r,x+r,y+r),fill=(b,b,min(255,b+15)))
m=Image.new("L",(W,H),0); ImageDraw.Draw(m).rectangle((0,-90,W,640),fill=255); base=Image.composite(im,L,m.filter(ImageFilter.GaussianBlur(30)))
for (cx,cy,r),(nx,ny),R in (((178,500,20),(150,400),46),((383,597,137),(385,430),128),((607,443,71),(610,290),80)):
    c=G.crop((cx-r,cy-r,cx+r,cy+r)).resize((2*R,2*R),Image.LANCZOS); mk=Image.new("L",(8*R,8*R),0); ImageDraw.Draw(mk).ellipse((12,12,8*R-12,8*R-12),fill=255); mk=mk.resize((2*R,2*R),Image.LANCZOS)
    col=np.asarray(c)[R//2:-R//2,R//2:-R//2].reshape(-1,3).mean(0); gl=Image.new("RGB",base.size); ImageDraw.Draw(gl).ellipse((nx-R*1.2,ny-R*1.2,nx+R*1.2,ny+R*1.2),fill=tuple(int(v*.5) for v in col))
    base=ImageChops.screen(base,gl.filter(ImageFilter.GaussianBlur(R*.35))); base.paste(c,(nx-R,ny-R),mk)
base.save("pics/mesh-l.jpg",quality=95)
