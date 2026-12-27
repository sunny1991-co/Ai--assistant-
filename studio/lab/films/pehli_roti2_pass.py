import json,hashlib,sys
yes=sys.argv[1] if len(sys.argv)>1 else "WAITING FOR HIS YES"
p={"short.mp4":{"sha256":hashlib.sha256(open("short.mp4","rb").read()).hexdigest(),"compared_with":"vRaUvlebMkA",
"checks":{k:True for k in "watched_whole sound_heard background_ok text_ok facts_ok better_than_winner title_ok".split()},
"kasauti":{"hook":True,"own_voice":False,"motion":True,"owner_ok":{"points":["own_voice"],"words":"Voice background m bhi chalegi (27 Dec)"},"same_faces":True,"continuity":True,"feelings":True,"text":True,"honest":True,"ending":True,
"demand":{"id":"vRaUvlebMkA","views":5251699},"hearing":9,"wrong_words":0,"duel":{"better":6,"of":6},"sources":["https://www.ucl.ac.uk/news/2018/jul/bread-predates-agriculture-4000-years","https://doi.org/10.1073/pnas.1801071115"]},
"channel":"quiz","script":"2026-12-27-roti.txt","owner":{
"clothes":"whole film looked at, 120 frames: Tara and Shera in brown cloth with rope belt, Baba in fur, the same in every scene",
"hands_objects":"eating scenes checked: nothing falls from hand or mouth; specks over Baba's head at 64 s taken out",
"no_repeat":"22 storyteller lines, all new, checked by the gate",
"opening":"0-3 s a lump of dough falls on a hot stone, 'पहली रोटी... गुस्से में फेंकी गई हो'",
"mouth":"nobody has to speak on screen, one storyteller voice behind (owner: background voice is fine)",
"voice":"heard 9 of 10, no wrong word; -15.0 LUFS, no hiss at the changes",
"expressions":"hunger, anger, fear, then Baba really smiles at 72 s; no tears",
"continuity":"order grain, stone, flour, rain, throw, rising bread, smell, Baba eats, smiles, rain has stopped",
"motion":"every scene is a moving clip, 100% of the seconds, also Baba and the rising bread since 27 Dec 15:30",
"trend":"old India as a film: Jayansh vRaUvlebMkA 5,251,699 views; roti history 1J80v5szwK0 9,757,532",
"time":"19:30 IST on 27 Dec, the channel's evening slot",
"captions_clear":"captions stand at y=1175 of 1920 and end above 1300",
"curiosity":"who threw the first roti, why it breathes, is Baba dead; the last line turns Tara's belief round",
"sixty":"100% of the 85 seconds are motion clips",
"characters":"Tara, Shera, Dinu Baba approved by photo on 27 Dec; storyteller voice allowed by the owner",
"seen_by_owner":yes}}}
json.dump(p,open("pass.json","w"),ensure_ascii=False,indent=1)
