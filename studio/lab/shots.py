"""Every shot of one film of the model channel, in windows of 40 s seen at 3 pictures a second (craft only). python studio/lab/shots.py VIDEO SECONDS"""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import video_watch,writer
v,D=sys.argv[1],int(sys.argv[2]); key=video_watch.keys("quiz")[:1]
post=lambda url,body,headers,timeout=300: writer._post(url,{**body,"generationConfig":{**body["generationConfig"],"maxOutputTokens":9000}},headers,timeout=timeout)
ok=0; W=list(range(0,D-4,40))
for a in W:
    b=min(a+40,D); p={**video_watch.youtube_part(v),"video_metadata":{"start_offset":f"{a}s","end_offset":f"{b}s","fps":3}}
    Q=(f'You are a film editor. This part runs from second {a} to second {b} of a Hindi film; times below are seconds of the whole film. List EVERY shot; a new shot begins at each cut or dissolve. Be exact, never guess a shot you do not see, write ? when unsure. '
       'One flat JSON object: "shots": list of strings, each "start second|length in seconds|size (aerial, wide, medium, close, detail)|camera (still, push, pull, pan, tilt, track)|who and where, 3 to 6 words|what moves inside, 2 to 5 words or nothing|light, 2 words|sound of its own or none|picture fault or ok", '
       '"voice_line": what is told in this part in one short sentence, "feeling": one word, "music": rises, falls, steady, silent, "number_or_name_heavy": yes or no')
    for n in range(4):
        try: r=video_watch.ask(p,key,models=("gemini-flash-lite-latest",),prompt=Q,pause=15,post=post); assert isinstance(r.get("shots"),list); break
        except Exception as e: r={"error":f"{type(e).__name__} {str(e)[:110]}"}; time.sleep(25)
    ok+="shots" in r; print("SHOT",v,a,b,json.dumps(r,ensure_ascii=False),flush=True); time.sleep(9)
print("SHOTEND",v,ok,"of",len(W),"windows")
