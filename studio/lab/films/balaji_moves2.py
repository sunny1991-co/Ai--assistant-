"""Movements of pictures 70-115: adds batches wW wX wY wZ w1..w9 w0 to khoj-cine.json and writes p/vNN.webp.  python balaji_moves2.py [picture folder names, best first]"""
import glob,json,sys; sys.path[:0]=["/home/user/Ai--assistant-/studio/lab/films"]
from PIL import Image
from balaji_pics2 import P; from balaji_moves import HB,S,D
HERO={72,73,74,75,79,87,88,91,97,107}; NAMES=["wW","wX","wY","wZ"]+[f"w{i}" for i in range(1,10)]+["w0"]
AGAIN=[70,72,79,81,89,93,99,102,104,106,109]          # pictures made again on 30 Dec, their batches last
ORDER=[k for k in P if k not in AGAIN]+AGAIN; p=D+"khoj-cine.json"; J=json.load(open(p)); R=832/480; F=sys.argv[1:] or ["q3","q2","q1"]
for k in ORDER:
    f=[x for d in F for x in sorted(glob.glob(f"{S}{d}/c{k}-*.jpg"))]
    if not f: print("no picture",k); continue
    im=Image.open(f[0]).convert("RGB"); w,h=im.size
    im=im.crop(((w-h*R)/2,0,(w+h*R)/2,h)) if w/h>R else im.crop((0,(h-w/R)/2,w,(h+w/R)/2)); im.resize((832,480),Image.LANCZOS).save(D+f"p/v{k}.webp",quality=94)
for i,b in enumerate(NAMES): J[b]={f"v{k}":P[k][1]+(HB if k in HERO else "") for k in ORDER[i*3:i*3+3]}
json.dump(J,open(p,"w"),ensure_ascii=False,indent=1); print([(b,list(J[b])) for b in NAMES])
J["w0"]["v37"]="The hand holds the burnt slice completely still between two fingers in the warm light, the slice stays whole and keeps its shape, thin steam rises from the plate. The camera comes slowly nearer to the slice."      # 29 Dec: first take broke and vanished
J["w0"]["v105"]="The old man keeps his eyes down on the packet in his hands the whole time, he looks into it, turns it a little, raises his eyebrows and nods to himself with closed lips. He never looks up. The camera comes slowly nearer from the side."      # 29 Dec: first take looked into the camera
J["w0"]["v112"]="An empty dark table with stacks of old coins and one coin lying in front, nothing else in the picture until the end. A narrow beam of warm light travels slowly over the stacks and the metal glints, dust floats in the beam. The camera glides slowly sideways along the coins, close to the table."      # 29 Dec: first take let a strange man come up behind the coins
json.dump(J,open(p,"w"),ensure_ascii=False,indent=1)
Image.open(S+"v11f.png").convert("RGB").resize((832,480),Image.LANCZOS).save(D+"p/v11.webp",quality=96)       # first take lost the box on the shoulder: starts again from its own clean frame
J["w7"]["v76"]="Three empty metal tin boxes stand on the shelf, they stay empty bare metal the whole time, nothing comes out of them and nothing appears in them, no person and no face anywhere. The bulb swings a little and the shadows move. The camera glides slowly forward to the middle box."
J["w8"]["v11"]="The three young men walk on away from us down the lane at an easy pace, the left one keeps his suitcase in his hand, dust hangs in the light. The camera follows them slowly from behind."+HB
J["w9"]["v12"]="The two men stay in the doorway and slowly lower the heavy sack until it stands on the floor, their black hair and dark clothes keep their colour, the light behind stays soft and does not grow. The camera comes slowly nearer from behind."+HB
json.dump(J,open(p,"w"),ensure_ascii=False,indent=1)
J["w7"]["v55"]="The empty tin box stands alone on the wooden counter in the light of the bulb, behind it there is only an empty dark wall, no person and no face comes into the picture. The bulb swings slowly and the shadow of the box moves. The camera glides slowly forward to the box."      # a ghostly man grew behind it
J["tail"]=" Feature film look, natural speed, true physics, natural light, fine film grain, one continuous shot. Nobody looks into the camera, people look at each other or at their work. Hands, clothes and things stay the same, only what the picture already shows is seen, nobody appears or vanishes."      # "real human movement" made people grow in empty pictures
json.dump(J,open(p,"w"),ensure_ascii=False,indent=1)
