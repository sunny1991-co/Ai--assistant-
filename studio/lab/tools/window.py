"""Drawn clips for the airplane-window Short: window.py MODE OUT SECONDS (hook, look, layers, push, hole, fog)"""
import sys,subprocess,math,numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageDraw,ImageFilter,ImageFont
M,OUT,SEC=sys.argv[1],sys.argv[2],float(sys.argv[3]); W,H,FPS=1080,1920,30; N=round(SEC*FPS); SS=2
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
font=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM); GOLD=(255,222,60); ease=lambda x:(lambda x:x*x*(3-2*x))(min(1,max(0,x)))
def tag(im,t,x,y,s,fill=(255,255,255),bg=(12,20,48,235)):
    d=ImageDraw.Draw(im); f=font(s); b=d.textbbox((x,y),t,font=f,anchor="mm"); d.rounded_rectangle((b[0]-24,b[1]-16,b[2]+24,b[3]+16),22,fill=bg); d.text((x,y),t,font=f,anchor="mm",fill=fill)
# --- the window seen from the seat -------------------------------------------------
BX=(190,230,890,1210); HOLE=(540,1080)
def seat():
    wall=Image.new("RGB",(W,H)); a=np.zeros((H,W,3)); y=np.linspace(0,1,H)[:,None]; x=np.abs(np.linspace(-1,1,W))[None,:]; s=1-.28*y-.16*x**2; a[:]=np.array([226,222,214])*s[...,None]; wall=Image.fromarray(a.astype("uint8")).convert("RGBA")
    def rr(m,c,blur=0,rad=300):
        l=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(l).rounded_rectangle((BX[0]-m,BX[1]-m,BX[2]+m,BX[3]+m),rad+m,fill=c); return l.filter(ImageFilter.GaussianBlur(blur)) if blur else l
    for m,c,b in ((104,(120,114,106,150),18),(92,(240,237,231,255),1),(64,(196,190,181,255),7),(52,(222,217,209,255),4),(30,(150,146,140,255),10),(16,(96,96,98,255),4),(8,(38,40,46,255),2)): wall.alpha_composite(rr(m,c,b))
    k=Image.new("L",(W*SS,H*SS),255); ImageDraw.Draw(k).rounded_rectangle([v*SS for v in BX],300*SS,fill=0); wall.putalpha(Image.fromarray(np.minimum(np.asarray(wall.getchannel("A")),np.asarray(k.resize((W,H),Image.LANCZOS))))); return wall
def hole(im,x,y,r=13):
    g=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(g); d.ellipse((x-r*4.2,y-r*3.6,x+r*4.2,y+r*3.6),fill=(255,255,255,95)); g=g.filter(ImageFilter.GaussianBlur(10)); im.alpha_composite(g)
    s=4; b=Image.new("RGBA",(r*4*s,r*4*s),(0,0,0,0)); d=ImageDraw.Draw(b); c=r*2*s; d.ellipse((c-r*s*1.25,c-r*s*1.25,c+r*s*1.25,c+r*s*1.25),fill=(235,240,246,255)); d.ellipse((c-r*s,c-r*s,c+r*s,c+r*s),fill=(28,34,46,255)); im.alpha_composite(b.resize((r*4,r*4),Image.LANCZOS),(x-r*2,y-r*2))
def ring(im,x,y,r,a=255,w=12): 
    g=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(g).ellipse((x-r,y-r,x+r,y+r),outline=(*GOLD,a),width=w); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(9))); im.alpha_composite(g)
def view(im,z,cx,cy):
    w,h=W/z,H/z; x=min(max(0,cx-w/2),W-w); y=min(max(0,cy-h/2),H-h); return im.resize((W,H),Image.BICUBIC,box=(x,y,x+w,y+h))
# --- the three panes -----------------------------------------------------------------
PW,PH=300,820
def pane(col,edge,hl=False,fill=70):
    s=2; q=Image.new("RGBA",(700*s,860*s),(0,0,0,0)); d=ImageDraw.Draw(q); d.rounded_rectangle((20*s,20*s,680*s,840*s),230*s,fill=(*col,fill),outline=(*edge,255),width=16*s); d.line((150*s,330*s,330*s,130*s),fill=(255,255,255,120),width=16*s); d.line((150*s,430*s,410*s,140*s),fill=(255,255,255,70),width=9*s)
    if hl: c=(350*s,650*s); r=30*s; d.ellipse((c[0]-r*1.4,c[1]-r*1.1,c[0]+r*1.4,c[1]+r*1.1),fill=(*GOLD,255)); d.ellipse((c[0]-r,c[1]-r*.8,c[0]+r,c[1]+r*.8),fill=(10,16,34,255))
    k=.42; sh=.16   # squeeze sideways and lean, so it reads as a sheet of glass standing in depth
    w,h=int(700*k),int(860+700*sh*1); inv=(s/k,0,0,-sh*s/k,s,-0.0); return q.transform((w,h),Image.AFFINE,(s/k,0,0,-sh*s/k*1.0,s,0),Image.BICUBIC)
OUTER,MID,INNER=[pane((120,190,255),(150,210,255)),pane((255,240,170),(255,236,150),True),pane((210,225,235),(225,235,245))]; OUTG=pane((255,200,60),(255,214,70),fill=120)
cen=lambda x,y:(x-147,y-486)      # paste corner for a pane centred at x,y
HO=(0,650+350*.16-486)            # the hole relative to a pane's centre
def back():
    a=np.zeros((H,W,3)); y=np.linspace(0,1,H)[:,None,None]; x=np.linspace(0,1,W)[None,:,None]; a[:]=(np.array([24,70,130])*(1-x)+np.array([74,52,40])*x)*(1.05-.55*y); return Image.fromarray(a.clip(0,255).astype("uint8")).convert("RGBA")
BK=back() if M in("layers","push","hole") else None; ST=seat() if BK is None else None
rng=np.random.default_rng(3); PT=rng.random((150,4))
def arrow(d,x0,x1,y,col,w=20):
    d.line((x0,y,x1+34,y),fill=col,width=w); d.polygon([(x1,y),(x1+52,y-36),(x1+52,y+36)],fill=col)
def frame(i):
    t=i/FPS; u=i/max(1,N-1)
    if BK is None:
        im=(Image.open(f"cl/{i%240+1:03d}.jpg").convert("RGBA"))
        if M=="fog":
            f=Image.new("RGBA",(W,H),(226,234,240,205)); m=np.full((H,W),215.); yy,xx=np.mgrid[0:H,0:W]; r=60+1050*ease((t-.75)/1.7); dd=np.hypot(xx-HOLE[0],(yy-HOLE[1])); m*=np.clip((dd-r)/160,0,1); f.putalpha(Image.fromarray(m.astype("uint8"))); im.alpha_composite(f)
        hole(im,*HOLE); im.alpha_composite(ST)
        if M=="hook":
            z=1+.95*ease((t-.55)/1.1)+.05*u; im=view(im,z,540,HOLE[1]-40 if z>1 else 960)
            if t>1.35: 
                cy=HOLE[1]; w,h=W/z,H/z; yy=(cy-min(max(0,cy-40-h/2),H-h))*z; ring(im,540,int(yy),int(110+14*math.sin(t*9)),w=14)
        elif M=="look": 
            im=view(im,1.02+.10*u,540,900); d=ImageDraw.Draw(im); z=1.02+.10*u; yy=(HOLE[1]-min(max(0,900-H/z/2),H-H/z))*z; b=16*math.sin(t*8); ring(im,540,int(yy),52,w=9); d.polygon([(540,yy-80+b),(500,yy-150+b),(580,yy-150+b)],fill=(*GOLD,255)); d.rectangle((524,yy-250+b,556,yy-146+b),fill=(*GOLD,255))
        else: im=view(im,1.03+.05*u,540,800)
        return im.convert("RGB")
    im=BK.copy(); d=ImageDraw.Draw(im); sp=ease(t/.9) if M=="layers" else 1; xs=[540-300*sp,540,540+300*sp]; cy=760
    push=M=="push"; act=M=="hole"
    if M!="layers":
        for px,py,v,s in PT:                      # air: thin outside (few dots on the left), dense in the cabin
            y=300+py*930; x=(px-t*(.10+.12*v))%1
            if v<.10: X=20+x*190
            else: X=880+x*190 if push else (620+x*440)
            d.ellipse((X-7-4*s,y-7-4*s,X+7+4*s,y+7+4*s),fill=(255,190,130,215) if X>400 else (170,215,255,200))
    b=10*math.sin(t*7)
    im.alpha_composite(OUTG if act and t>1.5 else OUTER,tuple(int(v) for v in cen(xs[0]-(b*.6+8 if push or (act and t>1.5) else 0),cy)))
    if act:
        for k in range(7):                        # the pressure passes through the hole and reaches the outer pane
            p=((t*.9+k/7)%1); X=xs[1]-p*250; Y=cy+HO[1]+(k-3)*70*p*(1 if p>.05 else 0); d=ImageDraw.Draw(im); d.ellipse((X-13,Y-13,X+13,Y+13),fill=(255,190,130,int(240*min(1,t*2))))
    im.alpha_composite(MID,tuple(int(v) for v in cen(xs[1],cy)))
    if act:
        for k in range(4):
            p=((t*.9+k/4)%1); X=xs[1]+130*(1-p); Y=cy+HO[1]+(k-1.5)*40*(1-p); d=ImageDraw.Draw(im); d.ellipse((X-13,Y-13,X+13,Y+13),fill=(255,190,130,240))
    im.alpha_composite(INNER,tuple(int(v) for v in cen(xs[2],cy))); d=ImageDraw.Draw(im)
    if M=="layers":
        for k,(x,n) in enumerate(zip(xs,("1","2","3"))):
            if t>.9+.25*k: tag(im,n,x,255,76,(20,24,40),(*GOLD,255))
        if t>2.55: ring(im,int(xs[1]),int(cy+HO[1]),int(78+10*math.sin(t*9)),w=12)
    if push:
        tag(im,"बाहर",150,255,56); tag(im,"अंदर",930,255,56)
        if t>2.0:
            for y in (560,760,960): arrow(d,1010+b,870+b,y,(255,150,80,255),24)
            for y in (560,760,960): arrow(d,720+b,640+b,y,(255,150,80,255),24)
    if act:
        tag(im,"बाहर वाली",xs[0],255,50,(20,24,40) if t>1.5 else (255,255,255),(*GOLD,255) if t>1.5 else (12,20,48,235))
        if t>3.3: tag(im,"बैकअप",xs[1]+10,255,56,(255,255,255),(24,150,80,255))
    return im.convert("RGB")
def run(k):
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",f"{OUT}.{k}.mp4"],stdin=subprocess.PIPE)
    for i in range(k*N//3,(k+1)*N//3): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
if __name__=="__main__":
    if len(sys.argv)>4: 
        for k,t in enumerate(sys.argv[4].split(",")): frame(int(float(t)*30)).save(f"{OUT}-{k}.jpg")
        sys.exit()
    with ProcessPoolExecutor(3) as e: list(e.map(run,range(3)))
    open(OUT+".txt","w").write("".join(f"file '{OUT.split('/')[-1]}.{k}.mp4'\n" for k in range(3))); subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",OUT+".txt","-c","copy",OUT],check=True)
