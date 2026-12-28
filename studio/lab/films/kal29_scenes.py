"""scene list of the Rashifal of 29 Dec, written after looking at 216 frames: kal29_scenes.py day29.py -> scenes.json (run in its folder)"""
import json,sys; d={}; exec(open(sys.argv[1]).read(),d); N="no people here"
W={"i1":("golden key on a palm under the moon at the river","one right hand, five fingers, carries the key","fingers close a little, lights glimmer on the water"),
"y_moon":("real moon over hills",N,"clouds drift"),"y_mars":("planet Mars",N,"it turns"),"y_wheel":("zodiac wheel with the sun",N,"wheel turns, sparks fly"),"y_lamp":("brass incense burner",N,"smoke rises"),"y_boat":("boat with people on the river, birds","people sit far away","boat glides, water moves"),"y_temple":("painted temple behind grass",N,"grass waves, clouds pass"),
"i3":("woman in blue saree with one red chilli over a plate","right hand holds the chilli, left hand on the table","looks down, smiles, lowers the chilli, stops above the plate"),
"i4":("old father scolds, son sits at the table","father's one finger raised, other hand on the table; son's two hands on a cup","father lowers the finger, son looks down and stays quiet"),
"i5":("young driver at a red light in the car","left hand on the wheel, right hand taps to the song","sings, moves his head"),
"i6":("man refuses the cards and coins on a table","right palm raised as a no, left hand on the knee","lowers the hand, smiles"),
"i7":("postman on a bicycle, woman sweeps at the door","he waves with one hand, holds the handlebar with the other; she holds the broom with both","he rides on and lowers the hand"),
"i8":("young woman on the phone between marigolds","right hand holds the phone, left hand in the lap","laughs, talks, looks down"),
"i9":("brother gives his sister a bowl of kheer","his two hands hold the bowl, hers take it","she takes the bowl and smiles"),
"i10":("man pays an instalment to the old shopkeeper","he gives the note with both hands, the old man takes it; then his hand on the ledger","money changes hands, both smile"),
"y_dawn":("first sun on a snow mountain",N,"light and clouds move"),"i11":("young man before a carved door with a file","right hand at the chin, left hand holds the file","thinks, looks up"),
"i12":("cloth seller greets an old woman customer","both have folded hands","they bow to one another"),"y_sun":("surface of the sun",N,"fire boils"),"y_sat":("planet Saturn",N,"camera flies past it"),
"i13":("old man advises a young man under a banyan","old man speaks with both hands, young man's hands on his knees","hands move, young man listens"),"y_jup":("planet Jupiter with a moon",N,"moon passes, planet turns"),
"i14":("woman in green saree before a mirror","both hands at the earrings, then she lowers them","turns her head and smiles"),"i15":("man in maroon kurta opens a carved door with a key","right hand on the key, other arm down","looks in with joy"),
"i2":("temple at night, moon and Mars above",N,"flag waves, torches flicker"),"i16":("same man planes a board","both hands on the plane","plane goes forward and back, shavings curl"),"i18":("same man with a glass of tea at sunset","both hands hold the glass","lifts the glass slowly"),
"i17":("temple with sindoor, marigolds and a lamp",N,"flag waves, flame flickers, mist"),"y_diya":("many lamps from above",N,"flames move")}
S=d["SHOTS"]; L=[]
for j,s in enumerate(S):
    a,b=round(s[0],2),round(S[j+1][0] if j+1<len(S) else d["D"],2)
    if s[1]=="sign": L.append(dict(**{"from":a},to=b,seen=f"zodiac card number {s[2]}",hands=N,moves="card shines and comes nearer",ok=True)); continue
    q=W[s[2].split("god-")[1][:-4]]; L.append(dict(**{"from":a},to=b,seen=q[0],hands=q[1],moves=q[2],ok=True))
L[0]["from"]=0; json.dump(L,open("scenes.json","w"),indent=1); print(len(L))
