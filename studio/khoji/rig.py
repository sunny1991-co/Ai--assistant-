"""Khoji puppet rig: cuts the Khoji picture (khoji.jpg) into parts (head, arm, legs, body) and draws
mouth shapes, blinks and moods (happy, sad, angry, shy) on the head. Output: parts dict + pivots."""
import os,pickle
from PIL import Image,ImageDraw,ImageFilter,ImageChops
HERE=os.path.dirname(os.path.abspath(__file__));SRC=os.path.join(HERE,"khoji.jpg")
def _build():
    k=Image.open(SRC).convert("RGB");bg=k.getpixel((5,5))
    alpha=Image.new("L",k.size);kp=k.load();ap=alpha.load()
    for y in range(k.height):
        for x in range(k.width):
            r,g,b=kp[x,y];d=abs(r-bg[0])+abs(g-bg[1])+abs(b-bg[2]);ap[x,y]=0 if d<38 else (255 if d>78 else int((d-38)*255/40))
    for y in range(930,k.height):
        for x in range(k.width):
            r,g,b=kp[x,y]
            if r+g+b>480 or (y>990):ap[x,y]=0  # the light floor shadow under the shoes
    alpha=alpha.filter(ImageFilter.GaussianBlur(1.2))
    full=k.copy();full.putalpha(alpha)
    def poly_mask(pts,blur=2):
        m=Image.new("L",k.size,0);ImageDraw.Draw(m).polygon(pts,fill=255);return m.filter(ImageFilter.GaussianBlur(blur))
    ARM=[(165,360),(300,360),(305,520),(290,575),(345,590),(350,668),(320,668),(250,605),(205,575),(170,520),(160,440)]
    armm=poly_mask(ARM)
    HEAD=[(295,0),(830,0),(830,470),(790,500),(700,530),(620,548),(500,552),(400,545),(330,520),(300,470)]
    headm=poly_mask(HEAD,3)
    def part(mask):
        p=full.copy();a=Image.composite(full.getchannel("A"),Image.new("L",k.size,0),mask);p.putalpha(a);return p
    arm=part(armm);head=part(headm)
    LEGL=[(330,858),(525,858),(525,1010),(330,1010)];LEGR=[(545,858),(675,858),(675,1010),(545,1010)]
    leglm=poly_mask(LEGL,1);legrm=poly_mask(LEGR,1)
    legl=part(leglm);legr=part(legrm)
    # body keeps the top of the legs (y<885) so a swinging leg never shows a gap
    cut=Image.new("L",k.size,0);ImageDraw.Draw(cut).rectangle((330,885,675,1024),fill=255);cut=cut.filter(ImageFilter.GaussianBlur(1))
    body=full.copy();ba=body.getchannel("A")
    ba=ImageChops.subtract(ba,armm);ba=ImageChops.subtract(ba,headm);ba=ImageChops.subtract(ba,cut)
    body.putalpha(ba)
    neck=Image.new("RGBA",k.size,(0,0,0,0));nd=ImageDraw.Draw(neck);skin=k.getpixel((500,520))
    nd.ellipse((420,490,580,600),fill=skin+(255,));neck=neck.filter(ImageFilter.GaussianBlur(2))
    body=Image.alpha_composite(neck,body)
    # mouth shapes on the head (original coordinates), and blink
    def head_var(vis,blink,mood="normal"):
        h=head.copy();d=ImageDraw.Draw(h);cx,cy=475,478;skin=k.getpixel((475,505));sk2=k.getpixel((475,300))
        if mood in("sad","angry"):
            # replace the eyebrows: cover them with forehead skin, then draw new ones
            for bx0,by0,bx1,by1 in ((355,205,470,275),(505,205,650,280)):d.ellipse((bx0,by0,bx1,by1),fill=sk2+(255,))
            if mood=="sad":d.line((370,255,455,232),fill=(40,30,30,255),width=22);d.line((520,232,630,262),fill=(40,30,30,255),width=22)
            else:d.line((370,228,460,262),fill=(40,30,30,255),width=24);d.line((515,262,635,226),fill=(40,30,30,255),width=24)
        if mood=="angry":
            red=Image.new("RGBA",h.size,(0,0,0,0));ImageDraw.Draw(red).ellipse((330,400,460,500),fill=(230,60,50,90));ImageDraw.Draw(red).ellipse((560,400,690,500),fill=(230,60,50,90))
            h.alpha_composite(red.filter(ImageFilter.GaussianBlur(14)));d=ImageDraw.Draw(h)
            vx,vy=650,170
            for a1,a2 in ((0,90),(90,180),(180,270),(270,360)):d.arc((vx-38,vy-38,vx+38,vy+38),a1+20,a2-20,fill=(220,40,40,255),width=12)
        if mood=="shy":
            pink=Image.new("RGBA",h.size,(0,0,0,0));ImageDraw.Draw(pink).ellipse((330,410,450,490),fill=(255,90,120,110));ImageDraw.Draw(pink).ellipse((570,410,690,490),fill=(255,90,120,110))
            h.alpha_composite(pink.filter(ImageFilter.GaussianBlur(12)));d=ImageDraw.Draw(h)
            d.polygon([(700,200),(675,260),(725,260)],fill=(120,200,255,255));d.ellipse((675,235,725,285),fill=(120,200,255,255));d.ellipse((690,245,705,260),fill=(240,250,255,255))
        if mood=="happy":
            for ex,ey in ((400,358),(555,360)):d.ellipse((ex-52,ey-50,ex+52,ey+46),fill=sk2+(255,));d.arc((ex-44,ey-20,ex+44,ey+50),200,340,fill=(50,35,30,255),width=10)
        if mood=="sad":
            for ex in (400,555):d.ellipse((ex-14,410,ex+14,445),fill=(110,190,255,230));d.rectangle((ex-6,395,ex+6,430),fill=(110,190,255,200))
        if vis!="rest":
            d.ellipse((cx-90,cy-28,cx+90,cy+24),fill=skin+(255,))  # hide the drawn smile
            if vis=="A":d.ellipse((cx-62,cy-20,cx+62,cy+52),fill=(95,28,30,255));d.rectangle((cx-48,cy-20,cx+48,cy-6),fill=(250,250,245,255));d.ellipse((cx-40,cy+20,cx+40,cy+50),fill=(214,95,105,255))
            if vis=="E":d.ellipse((cx-70,cy-14,cx+70,cy+26),fill=(95,28,30,255));d.rectangle((cx-58,cy-14,cx+58,cy+2),fill=(250,250,245,255))
            if vis=="O":d.ellipse((cx-32,cy-20,cx+32,cy+40),fill=(95,28,30,255));d.ellipse((cx-20,cy+12,cx+20,cy+38),fill=(214,95,105,255))
            if vis=="M":d.line((cx-50,cy+4,cx+50,cy+4),fill=(120,50,45,255),width=8)
            if vis=="SAD":d.arc((cx-45,cy+2,cx+45,cy+50),200,340,fill=(110,40,40,255),width=9)
            if vis=="WOW":d.ellipse((cx-45,cy-24,cx+45,cy+60),fill=(95,28,30,255));d.ellipse((cx-30,cy+22,cx+30,cy+56),fill=(214,95,105,255))
        if blink and mood!="happy":
            sk=k.getpixel((475,420))
            for ex,ey in ((400,358),(555,360)):d.ellipse((ex-52,ey-50,ex+52,ey+46),fill=sk+(255,));d.arc((ex-50,ey-30,ex+50,ey+40),200,340,fill=(60,40,30,255),width=7)
        return h
    S=0.42;SZ=int(1024*S)
    def sc(im):return im.resize((SZ,SZ),Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT)

    parts={"arm":sc(arm),"body":sc(body),"legl":sc(legl),"legr":sc(legr)}
    for v in ["rest","A","E","O","M","WOW","SAD"]:
        for b in (0,1):
            parts[f"head_{v}_{b}"]=sc(head_var(v,b))
            for md in ("happy","sad","angry","shy"):parts[f"head_{v}_{b}_{md}"]=sc(head_var(v,b,md))
    flip=lambda x,y:((1023-x)*S,y*S)
    piv={"arm":flip(345,630),"head":flip(500,555),"legl":flip(430,862),"legr":flip(610,862)}
    return parts,piv,SZ
def load(cache_dir):
    """Build once and keep a cached copy (about 10 seconds the first time)."""
    os.makedirs(cache_dir,exist_ok=True);f=os.path.join(cache_dir,"rig.pkl")
    if os.path.exists(f) and os.path.getmtime(f)>os.path.getmtime(SRC) and os.path.getmtime(f)>os.path.getmtime(__file__):
        return pickle.load(open(f,"rb"))
    r=_build();pickle.dump(r,open(f,"wb"));return r
