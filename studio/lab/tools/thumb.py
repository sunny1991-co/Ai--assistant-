"""thumb.py PICTURE OUT cx cy zoom LINE1 LINE2: a clean 1080x1920 cover with two short lines"""
import sys,re; from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance; import subprocess
p,o,cx,cy,z=sys.argv[1],sys.argv[2],*map(float,sys.argv[3:6]); im=Image.open(p).convert("RGB"); w,h=im.size; W=min(w,h*9/16)/z; H=W*16/9; x=(w-W)*cx; y=(h-H)*cy; im=im.crop((int(x),int(y),int(x+W),int(y+H))).resize((1080,1920),3); im=ImageEnhance.Contrast(im).enhance(1.08).convert("RGBA")
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]; g=Image.new("RGBA",im.size); d=ImageDraw.Draw(g)
for i in range(620): d.line((0,1919-i,1080,1919-i),fill=(0,0,0,int(190*(1-i/620))))
im.alpha_composite(g)
def f(t,s): return ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",s) if re.match("[A-Za-z]",t) else ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM)
for t,y,s,c in ((sys.argv[6],1330,150,(255,255,255)),(sys.argv[7],1520,170,(255,214,60))):
    R=re.findall("[A-Za-z]+|[^A-Za-z]+",t); d=ImageDraw.Draw(im); L=lambda s:sum(d.textlength(x,font=f(x,s)) for x in R)
    while L(s)>980: s-=4
    X=540-L(s)/2
    for x in R: d.text((X,y+130),x,font=f(x,s),fill=c,stroke_width=12,stroke_fill=(20,8,4),anchor="ls"); X+=d.textlength(x,font=f(x,s))
im.convert("RGB").save(o,quality=92)
