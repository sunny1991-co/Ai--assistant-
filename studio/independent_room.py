"""Uncropped room views and a clearly labelled illustrative furniture layout."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"

# The original preview only shows part of a bedroom. This is a proposed
# arrangement, not a surveyed floor plan or a reconstruction of unseen walls.
PREVIEW = [
    [["बिस्तर",5,36,42,57],["कुर्सी",72,60,22,29],["सामान",72,21,24,26],["खिड़की",52,1,42,8]],
    [["बिस्तर",5,36,42,57],["सामान",76,21,20,24],["खिड़की",52,1,42,8]],
    [["बिस्तर",5,36,42,57],["मेज़",5,17,22,15],["खिड़की",52,1,42,8]],
    [["बिस्तर",5,36,42,57],["मेज़",5,17,22,15],["कालीन",53,48,19,43],["खिड़की",52,1,42,8]],
]

def validate_layout(layout):
    if not isinstance(layout,list) or not 1<=len(layout)<=8:
        raise ValueError("Room layout must contain 1–8 furniture items")
    for item in layout:
        if not isinstance(item,list) or len(item)!=5:
            raise ValueError("Each layout item needs [Hindi label,x,y,w,h]")
        label,x,y,w,h=item
        if not isinstance(label,str) or not label.strip() or len(label)>20:
            raise ValueError("Invalid furniture label")
        if any(type(n) not in (int,float) for n in (x,y,w,h)) or not (0<=x<=100 and 0<=y<=100 and 4<=w<=100 and 4<=h<=100 and x+w<=100 and y+h<=100):
            raise ValueError("Furniture must fit inside the conceptual room")
    return layout

def compose(image, destination, width, height, layout, index, total):
    validate_layout(layout)
    im=Image.new("RGB",(width,height),"#152b32")
    d=ImageDraw.Draw(im)
    portrait=height>width
    def font(size):
        return ImageFont.truetype(FONT,max(12,round(size)))
    def title(x,y,s,size,fill="#fff5dd"):
        d.text((x,y),s,font=font(size),fill=fill,anchor="mm")
    def fit_photo(bounds):
        x0,y0,x1,y1=bounds
        with Image.open(image) as src:
            pic=ImageOps.contain(src.convert("RGB"),(x1-x0,y1-y0))
        im.paste(pic,(x0+(x1-x0-pic.width)//2,y0+(y1-y0-pic.height)//2))
    if portrait:
        title(width/2,height*.05,f"नया रूप  •  चरण {index+1}/{total}",width*.045)
        fit_photo((round(width*.04),round(height*.09),round(width*.96),round(height*.50)))
        title(width/2,height*.53,"प्रस्तावित कमरे का नक्शा",width*.042)
        bounds=(width*.12,height*.56,width*.88,height*.76)
        title(width/2,height*.785,"ऊपर से दृश्य • वास्तविक माप नहीं",width*.029)
    else:
        title(width/2,height*.055,f"नया रूप  •  चरण {index+1}/{total}",height*.045)
        fit_photo((round(width*.03),round(height*.11),round(width*.59),round(height*.80)))
        title(width*.79,height*.16,"प्रस्तावित नक्शा",height*.043)
        bounds=(width*.64,height*.23,width*.94,height*.74)
        title(width*.79,height*.78,"वास्तविक माप नहीं",height*.029)
    x0,y0,x1,y1=bounds
    d.rounded_rectangle(bounds,radius=10,fill="#efe3cd",outline="#d0a864",width=4)
    colors=["#b7cbb7","#e5be8f","#c7b8a5","#bacdd6","#dcc8ad"]
    for i,(label,x,y,w,h) in enumerate(layout):
        bx=x0+(x1-x0)*x/100
        by=y0+(y1-y0)*y/100
        ex=bx+(x1-x0)*w/100
        ey=by+(y1-y0)*h/100
        d.rounded_rectangle((bx,by,ex,ey),radius=5,fill=colors[i%len(colors)],outline="#4a514d",width=2)
        fs=min(width*.032 if portrait else height*.03,(ey-by)*.55)
        while fs>12 and d.textlength(label,font=font(fs))>ex-bx-5:
            fs-=1
        title((bx+ex)/2,(by+ey)/2,label,fs,"#172d31")
    Path(destination).parent.mkdir(exist_ok=True,parents=True)
    im.save(destination,quality=95)
