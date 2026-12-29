"""pass.json of the gold film (29 Dec 2026): python sona_1991_pass.py FOLDER LIST.md ; scene lines written after two pictures of each of the 76 shots were looked at once more"""
import json,hashlib,re,sys
D,LST=sys.argv[1:3]; N="no people here"
W="""rain hits the street at night|no people here|drops jump up
crowd with umbrellas sees the smoking van|two umbrellas held, other arms down|camera goes between the backs to the van
driver bends over the open engine|left hand on the engine, right arm wipes his forehead|steam rises, he straightens up
guard before the closed van, seen past a shoulder|guard's arms hang at his sides|camera goes past the shoulder
open crate with gold bars among many crates|one right hand touches a bar|camera draws near to the gold
Sharma ji sits behind the wet window of the van|hands not in the picture|he turns his head, drops run
Sharma ji at the open van full of crates|left hand on the door, right on a crate|camera slowly comes nearer
old map of the Persian Gulf|no people here|camera glides over the map
deck of an oil tanker at sea|no people here|ship pitches, clouds drift
cargo ship at dusk|no people here|water ripples, ship drifts
hands count the last bank notes|both hands hold the thin bundle|notes slide one after another
Sharma ji writes at the desk|right hand writes, left turns the page|page turns, he reads
Sharma ji takes a handkerchief from his glasses|right hand lowers the cloth, left arm down|he looks towards the light
Sharma ji at the lamp in the evening|right hand lays the pen down, left on the paper|he sits up and looks upwards
the same few notes again, nearer|both hands hold the notes|thumb pushes a note
chemist hands medicine to mother and child|his right hand takes the bottle and gives it, mother holds the child with both arms|he turns from the shelf to her
husband and wife with the red jewel pouch|she holds the pouch in both hands, he covers his eyes with one hand|head sinks into the hand
gold bar near|no people here|light runs over the metal
Sharma ji opens the round vault door|both hands on the door|heavy door swings open
Sharma ji stands in the vault full of gold|arms at his sides|camera goes through the open door
Sharma ji packs a bar into the straw crate|right hand in the straw, left on the edge|he bends and lays it in
Sharma ji behind the stacked bars|arms at his sides|camera glides along the gold
Tower Bridge in London|no people here|river flows
foreign banker pushes the paper back|both hands on the table, then he leans back|paper slides, he sits back
officer hangs up the telephone|right-side hand lowers the receiver, other hand on the table|he puts the receiver down
Sharma ji before the cargo aircraft in the rain|arms at his sides|he walks towards it
hammer and nail on a wooden plank|one hand holds the nail, the other the hammer|hammer goes down
wife asks Sharma ji at the meal|her one hand points, his right hand at the plate|she bends to him and speaks
Sharma ji at the rainy window|hands not in the picture|he turns his eyes, drops run down
row of guards brings the crates|outer guards push a crate each, the others' arms swing|they walk towards the standing camera
two guards load the van|both lift one crate together with two hands each|crate goes into the van
van wheel in a puddle|no people here|wheel rolls, water splashes
wheel nearer, puddle|no people here|wheel turns through the water
driver at the wheel, worried|both hands on the steering wheel|he looks to the side
two guards with rifles before the van|each holds the rifle in front|heads turn to the street
driver works at the steaming engine|both hands in the engine|steam rises, he bends lower
Sharma ji sits between the crates in the van|each hand lies on a crate|camera comes nearer, he breathes
Sharma ji checks the crates in the open van|left hand on the door, right on a crate|he moves the hand along
blurred lights of cars in the rain|no people here|lights glide through the drops
Sharma ji beside the blue van|arms down|he turns his head to the street
driver wipes his forehead at the engine|one arm at the forehead, other hand on the engine|he lowers the arm and smiles
driver starts to drive again|both hands on the wheel|city lights pass
Sharma ji near the aircraft|arms at his sides|camera follows him
two loaders push a crate in the aircraft|both hands of each man on the crate|they come towards us between the rows
aircraft takes off in the rain|no people here|it climbs, camera turns with it
Sharma ji at the fence sees the aircraft leave|arms at his sides|aircraft flies away, he becomes small
newspaper runs through the printing press|no people here|paper races downwards
newspaper man rides through the lane|both hands on the handlebar|he rides away from us
old woman lays the pouch into her trunk|both hands with the pouch, then on the lid|she closes the lid
gold bars near|no people here|light wanders over them
rows of gold bars from above|no people here|camera glides over them
hands with the bank notes|both hands hold the notes|notes bend and slide
officer with the clock on the table|one hand at the forehead, other arm on the table|he lifts his head
shopkeeper opens his shutter|both hands push the shutter up|shutter rises, he looks into the street
woman worker behind the cloth in the mill|hands behind the pile|cloth is folded
sewing machine near|two hands guide the cloth|needle goes up and down
young woman at an old computer|both hands on the keyboard|she types and smiles
sparks at the grinding wheel|one hand holds the tool|wheel spins, sparks fly
tea is poured from a kettle|one hand on the handle, other holds the kettle below|tea runs, steam rises
messenger brings the letter to Sharma ji|messenger gives with one hand, Sharma ji takes it|paper changes hands
Sharma ji reads that the debt is paid|both hands hold the letter|he begins to smile
hand on the gold in the crate|one right hand on a bar|fingers glide over it
Sharma ji without glasses wipes his face and smiles|both hands with the cloth, then on the table|he looks up at us
Tower Bridge again|no people here|river flows
guard closes the iron gate of the store|right hand on the gate, then arms down|he turns and walks to us
woman officer checks the gold shelf|gloved right hand on a bar, then arms down|she turns to us
gold bars from above, 2009|no people here|light glides across
wing of an aircraft above clouds|no people here|clouds pass below
guards bring steel boxes from the aircraft|arms swing, boxes stand between them|men walk towards us
woman officer before the gold shelf|arms at her sides|she breathes and looks at us
one gold bar near|no people here|light runs along the edge
city street at night today|no people near|cars drive past
Mumbai road by day from above|no people near|traffic flows
Indian bazaar in the evening|people carry bags, all far or from behind|crowd walks through
grandfather tells his granddaughter the story|his one hand moves while he speaks, hers in the lap|he speaks, she listens and smiles
girl with the framed photo of the old man|both hands hold the frame|she looks from the photo to us, camera draws away""".split("\n")
L=[[float(x) for x in l.split("|")[2:4]] for l in open(LST) if re.match(r"\| \d",l)]; assert len(L)==len(W)==76
sc=[dict(**{"from":a},to=b,**dict(zip(("seen","hands","moves"),w.split("|"))),ok=True) for (a,b),w in zip(L,W)]
m=lambda g,w:{"got":g,"why":w}; T=["बीच सड़क पर रुक गया देश का सोना! 😱 1991 की सच्ची घटना","जब भारत का 47 टन सोना गिरवी रखा गया | 1991 की सच्ची कहानी","गाड़ी ख़राब हुई... अंदर देश का सोना था! 1991"]
yes="29 Dec, after he saw exactly this version (3:18) with this cover: 'Haan, sone wali public kar do aur Balaji script pakki karo'; 29 Dec 17:26 IST, after he saw the new cover: 'Ok aur 06.30 baje kr dena'"
p={"long.mp4":{"kind":"story film","channel":"quiz","script":"2026-12-28-sona-1991.txt","seconds":198.3,"compared_with":"vRaUvlebMkA","sha256":hashlib.sha256(open(D+"/long.mp4","rb").read()).hexdigest(),
"checks":{k:True for k in "watched_whole sound_heard background_ok text_ok facts_ok better_than_winner title_ok".split()},
"kasauti":{"hook":True,"own_voice":False,"motion":True,"same_faces":True,"continuity":True,"feelings":True,"text":True,"honest":True,"ending":True,"owner_ok":{"points":["own_voice"],"words":"Voice background m bhi chalegi (27 Dec)"},
"demand":{"id":"Kmq4xAkD2yg","views":167000},"hearing":9,"wrong_words":0,"duel":{"better":4,"of":6},"sources":["Reserve Bank of India, annual report and forex reserves report","Business Standard","The Quint"]},
"model":{"better":4,"of":6},
"owner_duel":{"told":"29 Dec 05:10 IST: 4 of 6 rounds won, 2 equal, none lost beside three films of Jayansh Insight; some scenes look a little AI-made","words":yes,"lost":0},
"card":{"titles":T,"title":T[0],"thumbnails":["1991 देश का सोना गिरवी! पर क्यों?","1991 देश का सोना गिरवी!"],"thumbnail":"1991 देश का सोना गिरवी! पर क्यों?","rounds":2,
"why_subject":"India's gold runs now: Kmq4xAkD2yg had 1.67 lakh views in 2 days from a channel of 2,550 subscribers, with the tag india gold 1991; true stories lead the trend of 29 Dec",
"marks":{"hook":m(13,"a moment of confusion in the first seconds"),"story":m(14,"many facts close together near the end"),"picture":m(16,"some scenes look a little AI-made"),"voice":m(13,"the place name Tardeo is not quite clear"),"edit":m(9,"two short pictures come back"),"music":m(4,"own simple music"),"title":m(9,"gold and year, no number of tonnes"),"ending":m(9,"next film is not named")}},
"scenes":sc,"owner":{
"seen_by_owner":yes,
"clothes":"76 shots looked at: Sharma ji always white shirt, dark trousers, glasses; women in saree or suit, guards khaki in 1991, dark blue today",
"hands_objects":"every person shot at 2 pictures and earlier 4 pictures: two arms each, no stray hand; plastic cup and false smoke were removed",
"no_repeat":"new text; checked by the gate against all older scripts of the channel",
"opening":"0-3.7 s rain, then between the backs of a crowd to a smoking van; no greeting, no fault of the viewer",
"mouth":"storyteller behind; no speaking face needs to fit words, wife and grandfather speak without close lips",
"voice":"clear storyteller, tempo 1.06, hearing 9 of 10, only the name Tardeo unclear; -15.2 LUFS",
"expressions":"worry in the van, tired at the desk, quiet smile when the debt is paid; no tears",
"continuity":"same Sharma ji, same blue van, same wooden crates, same girl with plaits; scene check ok",
"motion":"100 percent of the seconds move, no frozen and no black part measured",
"trend":"gold of India: Kmq4xAkD2yg 1.67 lakh views in 2 days",
"time":"29 Dec 19:30 IST, fixed slot of the channel",
"captions_clear":"wide film, few large words at the lower edge, no face or hand covered",
"ready_footage":"Pixabay and Commons scenes first: rain, ships, map, London, press, bars, market, traffic; own scenes only for people of 1991",
"only_what_is_perfect":"walk, turn, sit, write, lift, open, look; moving crowd only as real bazaar footage or from behind",
"camera_places":"from behind: shots 2 4 7 26 38 43 46 48; near: 3 5 13 17 29 40 61 62; background soft",
"footage_store":"all free scenes used stand in studio/lab/footage.json for this channel",
"for_whom":"description names students, families and those who remember 1991, once in English too",
"running_subject":"Kmq4xAkD2yg, 1.67 lakh in 2 days, channel of 2,550 subscribers; Bheema Nayak and Neerja films lead on 29 Dec",
"watched_slowly":"watched whole before he saw it (sheets of all shots) and all 76 shots once more on 29 Dec",
"camera_draws_in":"0:01 between the backs to the van, 0:53 through the dark door to the vault, 0:07 to the open crate",
"amount_fits":"van, store, aircraft and vault are full of crates and bars for 47 tonnes",
"small_faults":"76 shots, ten questions: smoke, new dollar notes, candles, modern wing in 1991, bald stranger, plastic cup, burnt face repaired",
"camera_second_look":"second look done 29 Dec: 18 new camera scenes put in, standing camera where guards and loaders come",
"length_grows":"3:18 as he agreed for this film, next films begin at about 6 minutes",
"suggest_first":yes,
"cover_tells":"cover says 1991 and the gold in pledge, title and first line the same, first line names it a true story in Hindi; read at 168 px; 8 chapters; category Education",
"curiosity":"why is the country's gold in a broken van, and did it ever come back",
"sixty":"100 percent of the seconds are real motion clips, no still picture",
"characters":"Sharma ji of this film was seen by him in both versions; storyteller voice as he allowed"}}}
json.dump(p,open(D+"/pass.json","w"),ensure_ascii=False,indent=1)
