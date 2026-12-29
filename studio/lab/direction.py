"""How the model channels DIRECT: 75 seconds from the start and 75 from the middle, four pictures a second, our own film by the same ruler.  python studio/lab/direction.py K/N"""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import video_watch,writer
RISHI=["1zDRcsfNzz8","3NEarKULADQ","0sEk4iyQpE4"]; JAY=["vRaUvlebMkA","EH8rYPDqUfM","jTJfm-e7WoY"]
JOBS=[(w,v,a) for a in (0,1) for w,L in (("rishi",RISHI),("jayansh",JAY),("ours",["aIx3zg2nQaA"])) for v in L]
Q=('This is a 75 second part of a Hindi story film. You are a film director making a shot list. Count honestly, invent nothing, no praise; write "unsure" when unsure. One flat JSON object only. '
'"shots": one string for EVERY shot in order: "m:ss | seconds | size (wide, medium, close, detail) | camera (still, push in, pull back, pan, follow, rise, orbit, handheld) and speed (slow, normal, fast) | who does what | where the eyes look (camera, other person, thing, away, no face) | made of (real footage, AI moving, still picture, 3D)", '
'"n_shots": number, "longest": seconds, "into_camera": how many shots with a person looking into the lens, "talk_scenes": number of scenes where people talk to each other, "talk_how": how these are cut in one sentence, "from_behind": number of shots from behind or over a shoulder, '
'"reveal": 3 strings, shots where the camera uncovers something, "light": main light in one sentence, "faults": all visible picture faults with time (hands, fingers, legs, things vanishing, faces changing, frozen people), "best_shot": time and why, "copy_idea": 3 concrete directing ideas (not pictures) worth learning')
key=video_watch.keys("quiz")[:1]; k,n=map(int,sys.argv[1].split("/"))
post=lambda url,body,headers,timeout=300: writer._post(url,{**body,"generationConfig":{**body["generationConfig"],"mediaResolution":"MEDIA_RESOLUTION_LOW","maxOutputTokens":9000}},headers,timeout=timeout)
for w,v,half in JOBS[k::n]:
    a=(90 if w=="ours" else 400)*half; p={**video_watch.youtube_part(v),"video_metadata":{"start_offset":f"{a}s","end_offset":f"{a+75}s","fps":4}}; r=None
    for t in range(3):
        try: r=video_watch.ask(p,key,models=("gemini-flash-lite-latest",),prompt=Q,pause=15,post=post); break
        except Exception as e: r={"error":f"{type(e).__name__} {str(e)[:160]}"}; time.sleep(25)
    print("DIR",w,v,a,json.dumps(r,ensure_ascii=False),flush=True); time.sleep(12)
