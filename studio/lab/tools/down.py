import sys; from PIL import Image,ImageFilter
p,o,k=sys.argv[1],sys.argv[2],float(sys.argv[3]); a=Image.open(p).convert("RGB"); w,h=a.size; d=int(h*k)   # more room above the head: the wall or sky goes on upwards
top=a.crop((0,0,w,d)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(14)); b=Image.new("RGB",(w,h)); b.paste(top,(0,0)); b.paste(a.crop((0,0,w,h-d)),(0,d))
s=b.crop((0,d-26,w,d+26)).filter(ImageFilter.GaussianBlur(9)); m=Image.new("L",s.size,0); [m.paste(int(255*(1-abs(y-26)/26)),(0,y,w,y+1)) for y in range(52)]; b.paste(s,(0,d-26),m); b.save(o,quality=95)
