"""thumbw.py PICTURE OUT LINE1 LINE2: 1920x1080 cover, words at the top left"""
import sys,subprocess;from PIL import Image,ImageDraw,ImageFont,ImageEnhance
p,o,a,b=sys.argv[1:5]; im=Image.open(p).convert("RGB").resize((1920,1080),3); im=ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(1.12)).enhance(1.1)).enhance(1.15).convert("RGBA")
F=[f for f in subprocess.check_output(["fc-list",":lang=hi","file"],text=True).replace(": ","").split("\n") if "Devanagari-Bold" in f][0]
g=Image.new("RGBA",im.size); d=ImageDraw.Draw(g)
for i in range(520): d.line((0,i,1920,i),fill=(0,0,0,int(170*(1-i/520))))
im.alpha_composite(g); d=ImageDraw.Draw(im)
f=lambda s:ImageFont.truetype(F,s,layout_engine=ImageFont.Layout.RAQM)
s=300
while d.textlength(a+"  "+b,font=f(s))>1800: s-=4
x=(1920-d.textlength(a+"  "+b,font=f(s)))/2
d.text((x,s+30),a,font=f(s),fill="white",stroke_width=16,stroke_fill=(15,8,4),anchor="ls")
d.text((x+d.textlength(a+"  ",font=f(s)),s+30),b,font=f(s),fill=(255,205,40),stroke_width=16,stroke_fill=(15,8,4),anchor="ls")
im.convert("RGB").save(o,quality=92)
