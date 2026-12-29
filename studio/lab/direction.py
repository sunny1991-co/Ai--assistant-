"""How the two model channels MAKE their films (owner, 30 Dec): parts of the films, read by Gemini.  python studio/lab/direction.py K/N"""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import video_watch,writer
JOBS=[("animoney balaji","1yZ8WpHgAeU",0,120),("animoney balaji","1yZ8WpHgAeU",120,300),("hinexp balaji","0dqWtmufWk4",0,150),("kumbh","Z4u5IFJ3qY8",0,180),("mesh","wtEFfsZfeyU",0,180),("kumbh middle","Z4u5IFJ3qY8",900,1020),("animoney sumo","6ZjHoNZ_PME",0,100),("singh","wtmTh0nNSqw",0,150)]
Q=('This is a part of a Hindi YouTube film (the time range is given by the clip). Tell exactly how it is MADE, so that a film maker can learn the method. Count honestly, invent nothing, no praise; write "unsure" when unsure. One flat JSON object, texts in simple English. '
'"said": what the voice says, retold line by line with m:ss, first 40 seconds word for word in Hindi, "picture_list": one string for each picture or shot: "m:ss | seconds | what is seen | made of (real footage, real photo, AI still, AI moving, cartoon or drawn animation, 3D, screen text, god picture)", '
'"n_shots": number, "longest": seconds, "old_times": how scenes of the past look (colour, faded, black and white, sepia, grain, borders) and how the viewer knows the year, "colour_change": does the film change from black and white to colour or the reverse and where, "people": how the main person is shown (real photo, made face, drawn, from behind), '
'"motion": what moves in still pictures and how, "text_on_screen": size, place, how often, language, "voice": man or woman, tempo, emotion, pauses, "sound": music and effects, "hook": what exactly makes the viewer stay in the first 30 seconds, "faults": visible faults with time, "learn": 4 concrete things worth learning, "avoid": 3 things not to copy')
key=video_watch.keys("quiz")[:1]; k,n=map(int,sys.argv[1].split("/"))
post=lambda url,body,headers,timeout=300: writer._post(url,{**body,"generationConfig":{**body["generationConfig"],"mediaResolution":"MEDIA_RESOLUTION_LOW","maxOutputTokens":9000}},headers,timeout=timeout)
for w,v,a,b in JOBS[k::n]:
    p={**video_watch.youtube_part(v),"video_metadata":{"start_offset":f"{a}s","end_offset":f"{b}s","fps":2}}; r=None
    for t in range(3):
        try: r=video_watch.ask(p,key,models=("gemini-flash-lite-latest",),prompt=Q,pause=15,post=post); break
        except Exception as e: r={"error":f"{type(e).__name__} {str(e)[:160]}"}; time.sleep(25)
    print("DIR",w,v,a,json.dumps(r,ensure_ascii=False),flush=True); time.sleep(12)
