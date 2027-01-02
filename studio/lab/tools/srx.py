"""srx.py CLIP... : every frame through Real-ESRGAN (free, on the CPU) -> clips_hd/NAME.mp4, 1108x1920; used by film.py in place of the soft enlargement"""
import sys,os,cv2,numpy as np,subprocess,time,torch
from torch import nn
S="/tmp/claude-0/s/645502887385/scratchpad/"
class Net(nn.Module):
    def __init__(s,nf=64,nc=16,up=4):
        super().__init__(); b=[nn.Conv2d(3,nf,3,1,1),nn.PReLU(nf)]
        for _ in range(nc): b+=[nn.Conv2d(nf,nf,3,1,1),nn.PReLU(nf)]
        b.append(nn.Conv2d(nf,3*up*up,3,1,1)); s.body=nn.ModuleList(b); s.up=nn.PixelShuffle(up)
    def forward(s,x):
        o=x
        for l in s.body: o=l(o)
        return s.up(o)+nn.functional.interpolate(x,scale_factor=4,mode="nearest")
torch.set_num_threads(int(os.environ.get("TH","2"))); n=Net(); n.load_state_dict(torch.load(S+"sr/realesr-animevideov3.pth",weights_only=True,map_location="cpu")["params"]); n.eval().to(memory_format=torch.channels_last)
os.makedirs("clips_hd",exist_ok=True)
for c in sys.argv[1:]:
    o="clips_hd/"+os.path.basename(c)
    if os.path.exists(o) and os.path.getmtime(o)>os.path.getmtime(c): continue
    t=time.time(); v=cv2.VideoCapture(c); fps=v.get(5); G=(1920,1108) if v.get(3)>v.get(4) else (1108,1920); P=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{G[0]}x{G[1]}","-r",str(fps),"-i","-","-c:v","libx264","-crf","9","-preset","veryfast","-pix_fmt","yuv420p",o+".part.mp4"],stdin=subprocess.PIPE); k=0
    with torch.inference_mode(), torch.autocast("cpu",dtype=torch.bfloat16,enabled=os.environ.get("BF")=="1"):
        while 1:
            ok,f=v.read()
            if not ok: break
            y=n(torch.from_numpy(f[:,:,::-1].copy()).permute(2,0,1)[None].float().contiguous(memory_format=torch.channels_last)/255)[0].float().clamp(0,1).permute(1,2,0).numpy()[:,:,::-1]*255
            y=cv2.resize(y,G,interpolation=cv2.INTER_AREA); y=y*.88+cv2.resize(f,G,interpolation=cv2.INTER_CUBIC)*.12; P.stdin.write(y.clip(0,255).astype(np.uint8).tobytes()); k+=1
            if os.environ.get("ONE") and k==3: break
    P.stdin.close(); P.wait(); os.replace(o+".part.mp4",o); print(c,k,"frames",round(time.time()-t),"s",flush=True)
