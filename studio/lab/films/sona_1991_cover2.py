import re
s=open('cov/c.py').read(); exec(s[:s.index('b=grab(')].replace('put(a,760,190,"देश का",130,W); put(a,760,340,"सोना",170,Y); put(a,760,520,"गिरवी!",150,W); put(a,1010,50,"1991",96,Y); a.convert("RGB").save("cov/cover_a.jpg",quality=92)','pass'))
import random; random.seed(4)
def strip(im,x,y,w,h,col,tilt=-2.5):
    k=Image.new("RGBA",im.size); d=ImageDraw.Draw(k); top=[(x+i*w/24,y+random.randint(-5,5)) for i in range(25)]; bot=[(x+i*w/24,y+h+random.randint(-5,5)) for i in range(25)][::-1]
    d.polygon(top+[(x+w+18,y+h/2)]+bot+[(x-14,y+h/2)],fill=col); k=k.rotate(tilt,center=(x+w/2,y+h/2),resample=Image.BICUBIC); sh=Image.new("RGBA",im.size,(0,0,0,255)); sh.putalpha(k.split()[3].filter(ImageFilter.GaussianBlur(10))); im.alpha_composite(sh); im.alpha_composite(k)
def mid(im,cx,cy,t,s,fill,st=0,sf=(15,8,2,255),tilt=0):
    k=Image.new("RGBA",im.size); ImageDraw.Draw(k).text((cx,cy),t,font=ft(s),fill=fill,anchor="mm",stroke_width=st,stroke_fill=sf); im.alpha_composite(k.rotate(tilt,center=(cx,cy),resample=Image.BICUBIC))
strip(a,1050,34,190,92,(255,206,50,255),3); mid(a,1145,90,"1991",84,(20,10,5,255),tilt=3)
put(a,722,142,"देश का सोना",106,W)
strip(a,740,318,500,190,(205,16,20,255),2.5); mid(a,990,437,"गिरवी!",168,(255,226,60,255),8,tilt=2.5)
strip(a,810,548,390,138,(255,206,50,255),-2); mid(a,1005,640,"पर क्यों?",92,(20,10,5,255),tilt=-2)
a.convert("RGB").save("cov/cover_v2.jpg",quality=92)
