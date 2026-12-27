import subprocess,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
B="/tmp/claude-0/s/645502887385/scratchpad/sona/"; os.makedirs(B+"film/clips",exist_ok=True)
L="rgold gold-1 0,rsail sail-0 2,rriver varanasi-0 0,rquill ledger-2 0,rcotton cotton-1 0,rfire fireworks-0 0,rearth earth-0 0,rdry drought-0 0,rstove stove-0 0,rseed seed-1 0,rwheat wheat-1 0,rwheat2 wheat-2 0,rmoon moon2-0 0,rlunar moon-0 0,rweld factory-0 0,rlamp lamp-0 0,rflag flag-3 0,rfarmer villager-0 0,rrain rainroad-0 0"
G="eq=contrast=1.06:saturation=.82:brightness=-.015,colorbalance=rs=.05:bs=-.06:rh=.04:bh=-.05"
def go(x):
    n,c,t=x.split(); o=f"{B}film/clips/g{n}.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",t,"-i",f"{B}real/c-{c}.mp4","-an","-vf",f"fps=30,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,{G},noise=alls=4:allf=t,setsar=1","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
    d=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",o]))
    subprocess.run(["ffmpeg","-v","error","-y","-ss","1.5","-i",o,"-vf","scale=480:270","-frames:v","1",o[:-4]+".png"],check=True); return n,d
with ThreadPoolExecutor(3) as e: R=list(e.map(go,L.split(",")))
m=Image.new("RGB",(5*480,4*270))
for i,(n,d) in enumerate(R):
    m.paste(Image.open(f"{B}film/clips/g{n}.png"),(i%5*480,i//5*270)); ImageDraw.Draw(m).text((i%5*480+6,i//5*270+4),f"{n} {d:.1f}",fill="yellow"); print(n,round(d,1))
m.save("/tmp/claude-0/s/645502887385/scratchpad/chk/gg.jpg")
