import subprocess
from concurrent.futures import ThreadPoolExecutor
B="/tmp/claude-0/s/645502887385/scratchpad/kal28/"
L=[("z_wheel","astro-2",0,.5),("z_lamps","temple-2",0,.5),("z_mars","mars-1",0,.5),("z_fan","fan-0",0,.5),("z_guru","jupiter-0",0,.5),("z_bazaar","market-0",0,.5),("z_dawn","sunrise-1",0,.3),("z_wheel2","astro-3",1,.62),("z_lotus","lotus-0",0,.5),("z_train","train-2",0,.4),("z_sun","sun-1",0,.5),("z_aarti","aarti-0",0,.2)]
G="eq=contrast=1.05:saturation=1.08,colorbalance=rh=.03:bh=-.03"
def go(x):
    n,c,t,cx=x; o=f"{B}clips/{n}.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(t),"-i",f"{B}real/c-{c}.mp4","-t","3.6","-an","-vf",f"fps=30,crop=ih*480/832:ih:(iw-ih*480/832)*{cx}:0,scale=480:832:flags=lanczos,{G},setsar=1","-c:v","libx264","-crf","12","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
    subprocess.run(["ffmpeg","-v","error","-y","-ss","1","-i",o,"-frames:v","1","-vf","scale=1080:1920",f"{B}new/god-{n}.jpg"],check=True); return n
with ThreadPoolExecutor(4) as e: print(list(e.map(go,L)))
