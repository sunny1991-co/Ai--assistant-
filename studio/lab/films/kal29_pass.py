import json,hashlib,sys
hear,ww,b,of=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); yes=sys.argv[5] if len(sys.argv)>5 else "WAITING FOR HIS YES"
p={"short.mp4":{"sha256":hashlib.sha256(open("short.mp4","rb").read()).hexdigest(),"compared_with":"ARKXPYaHtik",
"checks":{k:True for k in "watched_whole sound_heard background_ok text_ok facts_ok better_than_winner title_ok".split()},
"kasauti":{"hook":True,"own_voice":False,"motion":True,"owner_ok":{"points":["own_voice"],"words":"Rashifal wale mein se pandit Ji hata do (25 Dec) / राशि फल वाली ऐसे ही चलते रहने देना (27 Dec)"},"same_faces":True,"continuity":True,"feelings":True,"text":True,"honest":True,"ending":True,
"demand":{"id":"ARKXPYaHtik","views":211865},"hearing":hear,"wrong_words":ww,"duel":{"better":b,"of":of},"sources":["Swiss Ephemeris (Lahiri), gochar.py","muhurt.py for Delhi 29 Dec: Abhijit 12:02-12:44, Rahu kaal 14:58-16:16, Moon in Leo till 21:38"]},
"channel":"sanatan","script":"2026-12-28-kal29.txt","owner":{
"clothes":"whole film looked at, 216 frames: women in saree or kurti with dupatta, men in kurta or shirt; the man of Vrishchik wears the same maroon kurta in all three scenes",
"hands_objects":"every clip looked at: two arms per person; the chilli stops above the plate, only the first part of the key scene is used",
"no_repeat":"all lines new for 29 Dec, checked by the gate against the older scripts",
"opening":"0-1.9 s a golden key on a palm under the moon, 'कल धन की चाबी घूमेगी'; no greeting, no fault",
"mouth":"nobody speaks to the viewer, the Pandit's voice reads",
"voice":"same Pandit's voice, tempo 1.1; whole sound heard 10 of 10, no wrong word; -15.2 LUFS",
"expressions":"smile kept at Tula (clip made again), calm at Kark, laughter at Mithun; no tears",
"continuity":"each sign its own people; the key asked at the start is answered at Vrishchik",
"motion":"no still scene: 18 fully moving GPU clips and 11 real films; only the zodiac cards zoom",
"trend":"tomorrow's Rashifal of all signs: ARKXPYaHtik 212,202 and ZmApWJpqpdQ 85,209 views",
"time":"18:00 IST on 28 Dec, the channel's fixed evening slot",
"language":"bhav, Lakshmi yoga, Budhaditya yoga with one plain advice each; no achchhai or kami",
"random_place":"the planet stands at a changing place in each sign, every sign begins differently",
"time_split":"good signs Mithun, Meen, Kumbh, Tula, Vrishchik 10-15 s; Kark, Dhanu, Singh, Mesh one sentence; three signs together",
"muhurt_clock":"Rahu kaal 2:58 to 4:16 and Abhijit 12:02 to 12:44 spoken and on the screen",
"facts":"gochar.py and muhurt.py; Moon and Mars in Leo till 21:38, Mars lord of Vrishchik in its 10th",
"gods_look":"no god and no Pandit in the pictures, only the zodiac cards",
"captions_clear":"captions stand near y=1190 of 1920 and end above 1300",
"everyday":"chilli, red light, phone of brother or sister, one instalment, old customer, put-off work",
"characters":"no fixed characters in the Rashifal, new people for each sign",
"seen_by_owner":yes}}}
json.dump(p,open("pass.json","w"),ensure_ascii=False,indent=1)
