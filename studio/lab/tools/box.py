from PIL import Image,ImageDraw,ImageFilter
import numpy as np
D="studio/lab/day/p/"; S="/tmp/claude-0/s/645502887385/scratchpad/"; Z=4
def lin(size,p0,p1,c0,c1):
    y,x=np.mgrid[0:size[1],0:size[0]].astype(float); d=np.array(p1,float)-p0; t=np.clip(((x-p0[0])*d[0]+(y-p0[1])*d[1])/(d@d),0,1)[...,None]; g=np.array(c0)*(1-t)+np.array(c1)*t; g*=1+.13*np.sin(t*7.5+1.1)+.07*np.sin(t*19); return Image.fromarray(g.clip(0,255).astype("uint8"))
def box(f,b,L,C,R,B,h,lid,hand,bg,handle=True):
    """L,C,R upper points of left, corner, right; B back point; h=(left,corner,right heights); hand: polygons that stay in front; bg: old tin outline to be filled"""
    a=Image.open(D+f+".webp").convert("RGB"); W=(b[2]-b[0]); c=a.crop(b).resize((490*Z//2,490*Z//2),3); s=Z/2; P=lambda ps:[(x*s,y*s) for x,y in ps]; sz=c.size; org=c.copy()
    import cv2
    m=Image.new("L",sz,0); ImageDraw.Draw(m).polygon(P(bg),fill=255); hm=Image.new("L",sz,0)
    for p in hand: ImageDraw.Draw(hm).polygon(P(p),fill=255)
    mm=np.array(m)&~np.array(hm); c=Image.fromarray(cv2.inpaint(np.array(c),cv2.dilate(mm,np.ones((9,9))),9,cv2.INPAINT_TELEA))
    def face(ps,g): q=Image.new("L",sz,0); ImageDraw.Draw(q).polygon(P(ps),fill=255); c.paste(g,(0,0),q.filter(ImageFilter.GaussianBlur(1.2)))
    dn=lambda p,k:(p[0],p[1]+k); T=lambda p:(p[0]*s,p[1]*s)
    face([L,C,dn(C,h[1]),dn(L,h[0])],lin(sz,T(L),T(C),(150,112,74),(158,150,140)))
    face([C,R,dn(R,h[2]),dn(C,h[1])],lin(sz,T(C),T(dn(R,h[2])),(196,200,206),(140,136,132)))
    face([L,C,R,B],lin(sz,T(L),T(R),(186,176,160),(214,216,220)))
    d=ImageDraw.Draw(c); ln=lambda ps,col,w:d.line(P(ps),fill=col,width=w,joint="curve")
    ln([dn(L,lid),dn(C,lid),dn(R,lid)],(120,108,96),5); ln([dn(L,lid+3),dn(C,lid+3),dn(R,lid+3)],(236,232,224),2); ln([L,C,R],(250,248,242),4); ln([C,dn(C,h[1])],(246,244,238),4); ln([dn(L,h[0]),dn(C,h[1]),dn(R,h[2])],(110,96,84),4)
    if handle:
        mx=[(B[i]+C[i])/2 for i in (0,1)]; w=62; box_=[((mx[0]-w)*s,(mx[1]-38)*s),((mx[0]+w)*s,(mx[1]+34)*s)]; d.arc(box_,180,360,fill=(120,112,104),width=17); d.arc(box_,180,360,fill=(236,234,228),width=9)
    c=c.filter(ImageFilter.GaussianBlur(1.6)); org2=Image.composite(org,c,hm.filter(ImageFilter.GaussianBlur(1.5)))
    a.paste(org2.resize((W,W),1),b[:2]); a.save(D+f+"t.webp",quality=95); return a.crop(b).resize((490,490),3)
o=Image.new("RGB",(4*500,500))
H18=[(0,232),(85,214),(150,208),(240,213),(258,232),(248,262),(205,277),(150,272),(196,318),(262,335),(320,338),(310,366),(130,420),(0,330)]
H1=[(0,200),(60,205),(122,195),(118,238),(180,240),(262,246),(286,272),(262,302),(190,292),(240,325),(350,336),(340,352),(180,398),(0,330)]
o.paste(box("q18",(210,350,310,450),(84,150),(262,178),(412,146),(240,122),(150,160,150),40,[H18],[(84,130),(180,104),(320,104),(416,128),(416,344),(318,344),(84,300)]),(0,0))
o.paste(box("q1",(190,360,290,460),(122,150),(292,178),(432,146),(268,122),(146,156,146),42,[H1],[(122,130),(180,112),(370,112),(440,134),(440,344),(345,344),(122,300)]),(500,0))
H20a=[(0,120),(50,60),(78,82),(82,150),(150,170),(235,155),(255,175),(245,195),(170,215),(265,222),(292,240),(275,258),(180,268),(200,300),(180,330),(100,336),(0,330)]
H20b=[(300,205),(335,200),(362,230),(355,262),(355,300),(325,330),(340,372),(280,396),(210,385),(192,355),(250,345),(245,310),(270,290),(290,262)]
o.paste(box("q20b",(260,540,420,700),(70,112),(190,150),(334,128),(215,92),(180,196,170),40,[H20a,H20b],[(75,85),(200,70),(334,120),(334,200),(290,340),(240,356),(100,336)],False),(1000,0))
H21=[(0,130),(60,142),(262,146),(290,178),(270,208),(172,206),(210,240),(300,300),(318,320),(290,352),(120,366),(0,260)]
H21b=[(85,140),(140,95),(200,62),(250,66),(262,98),(215,104),(150,112),(128,140)]
o.paste(box("q21b",(280,650,440,810),(126,116),(300,146),(438,118),(270,94),(180,190,176),40,[H21,H21b],[(126,100),(240,72),(345,72),(438,115),(438,306),(320,316),(126,300)]),(1500,0))
o.save(S+"bx.png")
