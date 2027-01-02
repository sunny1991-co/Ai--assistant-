"""Real footage of the 1991 film in one look: warm, a little faded, fine grain; 30 frames, real speed."""
import subprocess,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
B="/tmp/claude-0/s/645502887385/scratchpad/sona2/"; os.makedirs(B+"film/clips",exist_ok=True)
L="tanker real/c-tanker-0,bars real/c-vault-1,london real/c-london-3,cloud0 real/c-cloudfly-0,cloud2 real/c-cloudfly-2,mum0 real/c-mumbai-0,mum1 real/c-mumbai-1,mum2 real/c-mumbai-2,fact real/c-factory-2,press real/xw-newspaper_printing_press-8.webm,desert real2/c-desert-3,money1 real2/c-money-1,money3 real2/c-money-3,hammer real2/c-hammer-0,bangles real2/c-bangles-2,takeoff real2/c-takeoff-0,tea real2/c-tea-1,weld real2/c-weld-1,mill real2/c-mill-0,market real2/c-gateway-1,shutter real2/c-shutter-1,wheel real2/c-wheel-0,gold1 real/c-gold-1"
G="eq=contrast=1.06:saturation=.82:brightness=-.015,colorbalance=rs=.05:bs=-.06:rh=.04:bh=-.05"
def go(x):
    n,c=x.split(); o=f"{B}film/clips/r{n}.mp4"
    if os.path.exists(o[:-4]+".png"): return n          # done before
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",f"{B}{c}.mp4","-t","9","-an","-vf",f"fps=30,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,{G},noise=alls=6:allf=t,setsar=1","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",o,"-vf","fps=1/3,scale=300:-2,tile=3x1","-frames:v","1",o[:-4]+".png"],check=True); return n
with ThreadPoolExecutor(3) as e: R=list(e.map(go,L.split(",")))
m=Image.new("RGB",(2*910,11*172))
for i,n in enumerate(R): m.paste(Image.open(f"{B}film/clips/r{n}.png"),(i%2*910,i//2*172)); ImageDraw.Draw(m).text((i%2*910+6,i//2*172+4),n,fill="yellow")
m.save(B+"real.jpg")
