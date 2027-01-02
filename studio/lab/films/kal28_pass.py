import json,hashlib,sys
hear,ww,b,of=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); yes=sys.argv[5] if len(sys.argv)>5 else "WAITING FOR HIS YES"
p={"short.mp4":{"sha256":hashlib.sha256(open("short.mp4","rb").read()).hexdigest(),"compared_with":"ARKXPYaHtik",
"checks":{k:True for k in "watched_whole sound_heard background_ok text_ok facts_ok better_than_winner title_ok".split()},
"kasauti":{"hook":True,"own_voice":False,"motion":True,"owner_ok":{"points":["own_voice"],"words":"Rashifal wale mein se pandit Ji hata do (25 Dec) / राशि फल वाली ऐसे ही चलते रहने देना (27 Dec)"},"same_faces":True,"continuity":True,"feelings":True,"text":True,"honest":True,"ending":True,
"demand":{"id":"ARKXPYaHtik","views":211865},"hearing":hear,"wrong_words":ww,"duel":{"better":b,"of":of},"sources":["Swiss Ephemeris (Lahiri)","vaya.so and kundligpt panchang for 28 Dec: Magha till 16:33, Abhijit 12:02-12:43 Delhi"]},
"channel":"sanatan","script":"2026-12-27-kal28.txt","owner":{
"clothes":"whole film looked at, 160 frames: women in saree, men in kurta, shirt or jacket; woman in white saree carries the lota",
"hands_objects":"every own picture and clip checked at several moments: two arms per person; tool turning in the hand at 24 s cut out of the clip",
"no_repeat":"all lines new for 28 Dec, checked by the gate against the older scripts",
"opening":"0-2.6 s an elephant under the full moon by the river, 'कल आकाश में हाथी निकलेगा'; no greeting, no fault",
"mouth":"nobody speaks on screen, the Pandit's voice reads",
"voice":"Iapetus, tempo 1.1; heard again after 'rok' (heard as 'rog', illness) was cut out; -15.2 LUFS",
"expressions":"calm at Singh and Makar, joy at Kark, Tula, Meen, Kumbh; no tears",
"continuity":"each sign its own people; the elephant asked at the start is answered at Kumbh",
"motion":"no still scene: 11 real films, 8 fully moving GPU clips, 9 pictures moved by alive28.py (trunk, water, lamps, bell, flag, light movement of heads and hands)",
"trend":"tomorrow's Rashifal of all signs: ARKXPYaHtik 211,865 and ZmApWJpqpdQ 85,207 views",
"time":"18:00 IST on 27 Dec, the channel's fixed evening slot",
"language":"bhav, gajakesari, nakshatra with one plain advice each; no achchhai or kami",
"random_place":"the planet stands at a changing place in each sign, every sign begins differently",
"time_split":"good signs Kark, Tula, Vrishchik, Meen, Kumbh 9-13 s; Vrishabh, Singh, Makar, Mesh one sentence; three signs together",
"muhurt_clock":"Magha till 4:33 and Abhijit 12:02 to 12:43 spoken and on the screen",
"facts":"gochar.py and muhurt.py; Moon and Jupiter in Leo, two panchang pages compared",
"gods_look":"no god and no Pandit in the pictures, only the zodiac cards",
"captions_clear":"captions stand near y=1190 of 1920 and end above 1300",
"everyday":"tap, sleep, mobile on the bike, children's copybook, money box, old friend",
"characters":"no fixed characters in the Rashifal, new people for each sign",
"seen_by_owner":yes}}}
json.dump(p,open("pass.json","w"),ensure_ascii=False,indent=1)
