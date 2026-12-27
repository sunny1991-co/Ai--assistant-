import subprocess,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
B="/tmp/claude-0/s/645502887385/scratchpad/sona/"; os.makedirs(B+"film/clips",exist_ok=True)
L="rbars c-vaultdoor-1.mp4 0,rlaunch xw-sounding_rocket_launch-1.webm.mp4 5.5,rgears c-gears-1.mp4 0,rmill xw-cotton_mill_machinery-0.webm.mp4 0,rcrowd c-fireworks2-0.mp4 0,rpalms c-kerala-0.mp4 0,rchulha c-stovefire-3.mp4 0"
G="eq=contrast=1.06:saturation=.82:brightness=-.015,colorbalance=rs=.05:bs=-.06:rh=.04:bh=-.05"
CR={"rmill":"trim=0:3.4,setpts=PTS-STARTPTS,crop=1240:698:0:200,scale=1920:1080:flags=lanczos,","rlaunch":"eq=brightness=.02,"}
def go(x):
    n,c,t=x.split(); o=f"{B}film/clips/g{n}.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",t,"-i",f"{B}real3/{c}","-t","8","-an","-vf",f"fps=30,scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,{CR.get(n,"")}crop=1920:1080,{G},noise=alls=4:allf=t,setsar=1","-c:v","libx264","-crf","15","-preset","veryfast","-pix_fmt","yuv420p",o],check=True)
    d=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",o]))
    subprocess.run(["ffmpeg","-v","error","-y","-ss","1.5","-i",o,"-vf","scale=480:270","-frames:v","1",o[:-4]+".png"],check=True); return n,d
with ThreadPoolExecutor(3) as e: R=list(e.map(go,L.split(",")))
m=Image.new("RGB",(5*480,4*270))
for i,(n,d) in enumerate(R):
    m.paste(Image.open(f"{B}film/clips/g{n}.png"),(i%5*480,i//5*270)); ImageDraw.Draw(m).text((i%5*480+6,i//5*270+4),f"{n} {d:.1f}",fill="yellow"); print(n,round(d,1))
m.save("/tmp/claude-0/s/645502887385/scratchpad/chk/gg2.jpg")
