"""scene list of the Rashifal of 30 Dec, written after looking at all clips and the sheet of the film: kal30_scenes.py day30.py -> scenes.json (run in its folder)"""
import json,sys; d={}; exec(open(sys.argv[1]).read(),d); N="no people here"
W={"i1":("boat full of marigolds and lamps under the full moon",N,"boat glides towards us, flames flicker"),
"x_wheel":("zodiac wheel",N,"wheel turns"),"x_mist":("mountains at first light with clouds",N,"clouds flow over the ridge"),"x_dawn":("first morning light",N,"light and clouds move"),
"i2":("old man drinks tea at the river","right hand holds the glass, left on the knee","lifts the glass, drinks, lowers it"),
"i3":("woman puts the phone into the drawer at bedtime","one hand at the drawer, other on her knee","closes the drawer, smiles sleepily"),
"x_sat":("planet Saturn",N,"camera flies past it"),"i4":("man with a shopping list at the vegetables","both hands hold the slip, bag on one arm","reads, looks up"),
"i5":("travel seller with a toy aeroplane, woman says no","he holds the toy, her arms are folded","he lifts it, she shakes her head"),
"i6":("woman with a finger at her lips","right finger at the lips, left arm folded","lowers the finger, smiles"),
"i7":("grandmother pours ghee on khichdi","right hand with the spoon, left on the table","ghee runs down, spoon goes back"),
"i8":("young man on the roof takes a phone call","right hand with the phone, left in the lap","lifts the phone, talks, laughs"),
"i9":("mother cooks in a brass pot","right hand stirs, left hand at the pot side","stirs, steam rises"),
"x_star":("stars in the night sky",N,"sky turns"),"i10":("young man talks with his old employer at the desk","his hands open, then folded; old man's hands folded","talks, old man nods"),
"i11":("woman in gold saree hangs a marigold garland","both hands hold the garland","moves it to the window, laughs"),
"x_jup":("planet Jupiter",N,"planet turns"),"i12":("small home shrine with lamp and garlands, no statue",N,"flame flickers, smoke rises"),
"i13":("student with a blue file before a door","both arms hold the file","breathes in, smiles"),"x_sun":("dark red planet with the sun behind its edge",N,"sun comes round the edge"),
"i14":("student puts the file in her bag","both hands hold the file","reads it, puts it in the bag"),
"i15":("man in green kurta thanks at the ghat, the boat has come","both hands folded","bows, looks up with joy"),
"i16":("man and woman agree on a partnership, red ledger","both shake right hands","they shake hands and smile"),
"i17":("same man rows the boat with lamps","both hands on one paddle","paddle goes through the water"),
"i18":("temple steps with durva grass, modak and lamp",N,"flag waves, flame flickers"),"x_aarti":("priests at the evening aarti, people sit and watch","far away, priests hold the lamps","flame is swung, smoke rises")}
S=d["SHOTS"]; L=[]
for j,s in enumerate(S):
    a,b=round(s[0],2),round(S[j+1][0] if j+1<len(S) else d["D"],2)
    if s[1]=="sign": L.append(dict(**{"from":a},to=b,seen=f"zodiac card number {s[2]}",hands=N,moves="card shines and comes nearer",ok=True)); continue
    q=W[s[2].split("god-")[1][:-4]]; L.append(dict(**{"from":a},to=b,seen=q[0],hands=q[1],moves=q[2],ok=True))
L[0]["from"]=0; json.dump(L,open("scenes.json","w"),indent=1); print(len(L))
