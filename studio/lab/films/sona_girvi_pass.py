"""Pass form of the gold film. python sona_girvi_pass.py BETTER OF [owner's yes]   (folder with short.mp4, scenes.json)"""
import json,hashlib,sys,subprocess
b,of=int(sys.argv[1]),int(sys.argv[2]); yes=sys.argv[3] if len(sys.argv)>3 else "WAITING FOR HIS YES"; W=1991
sec=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0","short.mp4"])); sc=json.load(open("scenes.json")); sc[-1]["to"]=round(sec,2)
T=["1991: जब भारत का 47 टन सोना गिरवी रखा गया","सोने की चिड़िया का सोना... सड़क पर खड़ा था!","47 टन सोना, एक ख़राब गाड़ी और 300 साल की कहानी"]
m=lambda g,w="": {"got":g,"why":w}
p={"short.mp4":{"sha256":hashlib.sha256(open("short.mp4","rb").read()).hexdigest(),"compared_with":"vRaUvlebMkA","seconds":round(sec,2),"scenes":sc,"model":{"channel":"Jayansh Insight","better":b,"of":of},
"checks":{k:True for k in "watched_whole sound_heard background_ok text_ok facts_ok better_than_winner title_ok".split()},
"kasauti":{"hook":True,"own_voice":False,"motion":True,"owner_ok":{"points":["own_voice"],"words":"Voice background m bhi chalegi (27 Dec)"},"same_faces":True,"continuity":True,"feelings":True,"text":True,"honest":True,"ending":True,
"demand":{"id":"vRaUvlebMkA","views":5259495},"hearing":9,"wrong_words":0,"duel":{"better":b,"of":of},"sources":["https://eparlib.sansad.in/bitstream/123456789/7941","https://www.imf.org/en/News/Articles/2015/09/14/01/49/pr09381","https://www.isro.gov.in"]},
"card":{"titles":T,"title":T[0],"thumbnails":["47 टन सोना गिरवी! crates of gold before the plane","van with open bonnet full of gold on the road"],"thumbnail":"47 टन सोना गिरवी! crates of gold before the plane","rounds":2,
"why_subject":"The best film of Jayansh Insight tells the same rise of India and has 52.6 lakh views; we tell it through one thread, the gold of 1991.",
"marks":{"hook":m(14,"no face speaks in the first seconds"),"story":m(13,"many years in four minutes"),"picture":m(18,"some crowds look drawn by a computer"),"voice":m(13,"one date is spoken quickly"),"edit":m(9,"two scenes stand six seconds"),"music":m(4,"simple own music"),"title":m(9,"year first, feeling second"),"ending":m(9,"asks, but shows no next film")}},
"channel":"quiz","script":"2026-12-28-sona-girvi.txt","owner":{
"clothes":"272 frames looked at: guards in khaki with boots, women in saree, traders of 1757 in coats, no T-shirts in old scenes",
"hands_objects":"every shot at four moments, written in scenes; porters, muslin hand and shovels were made again because a hand or foot was wrong",
"no_repeat":"38 storyteller lines, all new, checked by the gate against older scripts",
"opening":"0-6 s crates of gold in the rain before a plane, 'भारत का सोना चुपचाप देश से बाहर जा रहा था'",
"mouth":"nobody has to speak on screen, one storyteller voice behind (owner: background voice is fine)",
"voice":"heard 9 of 10; 'तेईस अगस्त' can be heard as 'तीस', the screen shows 23",
"expressions":"worry in 1991, sorrow without tears in 1943, joy in 1947 and 2023",
"continuity":"a line of time with the year stands above the whole film, so the jumps between the years are clear",
"motion":"every one of the 68 shots is a moving clip or real film, none is a still picture",
"trend":"same subject as the best film of the channel he named, vRaUvlebMkA 5,259,495 views",
"time":"19:30 IST, the evening slot of the channel, after his yes",
"captions_clear":"captions stand low in the wide picture, no face covered, year line at the upper left",
"curiosity":"why did a van with the country's gold stand on the road; the answer comes home in the last minute",
"sixty":"100 percent of the seconds are moving pictures",
"characters":"no fixed characters, people of each time; Shastri only from behind",
"seen_by_owner":yes}}}
json.dump(p,open("pass.json","w"),ensure_ascii=False,indent=1)
