import subprocess
from concurrent.futures import ThreadPoolExecutor
S="/tmp/claude-0/s/645502887385/scratchpad/"
L=[("y_moon","moon-1",0,.12),("y_mars","mars-2",0,.42),("y_wheel","astro-1",1,.5),("y_lamp","incense-0",0,.5),("y_boat","ganga-0",0,.6),("y_temple","temple-1",0,.45),("y_dawn","sunrise-0",0,.5),("y_sat","saturn-1",0,.5),("y_sat2","saturn-0",0,.62),("y_diya","diya-0",0,.5),("y_sun","sun-1",2,.5),("y_jup","jupiter-0",2,.5)]
def go(x):
    n,c,t,cx=x; o=f"clips/{n}.mp4"; src=f"{S}kal28/real/c-{c}.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(t),"-i",src,"-t","4","-an","-vf",f"fps=30,scale=480:832:force_original_aspect_ratio=increase:flags=lanczos,crop=480:832:(iw-480)*{cx}:(ih-832)/2,eq=contrast=1.05:saturation=1.08,setsar=1","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
    subprocess.run(["ffmpeg","-v","error","-y","-ss","1","-i",o,"-frames:v","1","-vf","scale=1080:1920",f"new/god-{n}.jpg"],check=True)
with ThreadPoolExecutor(4) as e: list(e.map(go,L))
from PIL import Image
for k,s in dict(i1=9301,i2=9301,i3=9301,i4=9301,i5=9301,i6=9402,i7=9301,i8=9402,i9=9402,i10=9402,i11=9301,i12=9402,i13=9402,i14=9301,i15=9301,i17=9402).items():
    im=Image.open(f"pics/{k}-{s}.jpg").convert("RGB"); w,h=im.size; W=round(h*9/16); x=(w-W)//2; im.crop((x,0,x+W,h)).resize((1080,1920),3).save(f"new/god-{k}.jpg",quality=94)
