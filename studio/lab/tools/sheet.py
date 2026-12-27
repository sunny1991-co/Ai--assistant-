"""sheet.py DIR OUT: three frames of every film in a folder, four films a row, in pages"""
import glob,sys,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
D,O=sys.argv[1:3]; F=sorted(glob.glob(D+"/c-*.mp4"))
def g(f): subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss","0.5","-i",f,"-vf","fps=1/2,scale=200:112:force_original_aspect_ratio=increase,crop=200:112,tile=3x1","-frames:v","1",f+".jpg"])
with ThreadPoolExecutor(4) as e: list(e.map(g,F))
for q in range(0,len(F),60):
    G=[f for f in F[q:q+60] if os.path.exists(f+".jpg")]; o=Image.new("RGB",(4*606,(len(G)+3)//4*128))
    for i,f in enumerate(G): o.paste(Image.open(f+".jpg"),(i%4*606,i//4*128+14)); ImageDraw.Draw(o).text((i%4*606+3,i//4*128+1),os.path.basename(f)[2:-4],fill="yellow")
    o.save(f"{O}{q//60}.jpg"); print(f"{O}{q//60}.jpg",len(G))
