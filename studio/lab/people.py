"""How PEOPLE move in the films of the model channels and in ours: walking, crowd, sitting, talking, hands.  python studio/lab/people.py K/N"""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import video_watch,writer
JOBS=[("rishi","1zDRcsfNzz8",150),("jayansh","vRaUvlebMkA",150),("jayansh","EH8rYPDqUfM",200),("rishi","0sEk4iyQpE4",250),("rishi","3NEarKULADQ",200),("jayansh","jTJfm-e7WoY",150),("ours","aIx3zg2nQaA",20),("ours","aIx3zg2nQaA",110)]
Q=('This is a 80 second part of a Hindi story film. You are an animation and acting director. Look ONLY at how people move. Count honestly, invent nothing, no praise; write "unsure" when unsure. One flat JSON object, short simple English: '
'"walk": how people walk (speed, do feet touch the ground, from where to where, from which side seen), up to 6 strings with time, "crowd": how a crowd is staged (how many, each doing something of his own or all alike, which way they look, near or blurred), up to 5 strings with time, '
'"sit": how people sit (on what, back straight or bent, what the hands do meanwhile), up to 5 strings with time, "talk": how people face each other while talking, mouths moving or not, what the listener does, up to 5 strings with time, "hands": what hands do and with which thing, up to 6 strings with time, '
'"face": feelings shown and by which small sign (eyes down, jaw, breath), up to 5 strings with time, "background_life": what moves behind the main person, up to 5 strings, "wrong": every unnatural movement with time, "rules": 5 short rules another director could take over')
key=video_watch.keys("quiz")[:1]; k,n=map(int,sys.argv[1].split("/"))
post=lambda url,body,headers,timeout=150: writer._post(url,{**body,"generationConfig":{**body["generationConfig"],"mediaResolution":"MEDIA_RESOLUTION_LOW","maxOutputTokens":6000}},headers,timeout=timeout)
for w,v,a in JOBS[k::n]:
    p={**video_watch.youtube_part(v),"video_metadata":{"start_offset":f"{a}s","end_offset":f"{a+80}s","fps":4}}; r=None
    for t in range(3):
        try: r=video_watch.ask(p,key,models=("gemini-flash-lite-latest",),prompt=Q,pause=10,post=post); break
        except Exception as e: r={"error":f"{type(e).__name__} {str(e)[:160]}"}; time.sleep(20)
    print("PEO",w,v,a,json.dumps(r,ensure_ascii=False),flush=True); time.sleep(6)
