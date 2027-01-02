"""Movements of the Balaji film. Order = importance; Hugging Face takes the first ones, Kaggle the rest. python balaji_moves.py -> khoj-cine.json + p/vNN.webp"""
import json,glob,os,sys
from PIL import Image
S="/tmp/claude-0/s/645502887385/scratchpad/bala/"; D="/home/user/Ai--assistant-/studio/lab/day/"
SL="The camera glides slowly and steadily"
M={
1:"The young man sits bent over the torn seat before him and sews with small calm movements of his right hand, only his right elbow moves, no thread is seen. The bulb swings a little, dust floats. The camera glides slowly and steadily forward between the dark red seats towards him.",
2:"The right hand pulls the needle with the white thread out of the red cloth in one long steady stroke, the rip closes a little, then the needle goes in again. Camera still, very near.",
4:f"{SL} forward between the backs of the waiting people towards the lit open tin box on the counter, the people move their heads and shoulders, the bulb swings.",
5:"The farmer in white and the white bullock walk slowly away from us with natural steps, dust rises at their feet and drifts. The camera follows them from behind.",
6:"The old farmer looks over his dry field, lowers his head slowly and leans on his stick, his clothes move in the wind. The camera comes slowly nearer from behind.",
7:"The old thumb presses down firmly on the paper, rolls from side to side and lifts slowly, a dark thumb print stays, the hand trembles. Camera still, very near.",
8:"The old hand lays the red cloth bundle into the young open palm and closes the young fingers over it, then holds them for a moment. Camera still, very near, lamp light flickers.",
9:f"{SL} forward between the two standing sons towards the old father who lifts the small red bundle and holds it out to them. The lamp flickers.",
10:"The hand opens slowly and the dry earth runs through the fingers and blows away in the wind. Low sun. Camera still, very near.",
11:"The three brothers walk away from us down the street with natural steps, people and bicycles pass, dust floats in the light. The camera follows behind them.",
12:"The two men carry the heavy sack through the door into the light with short heavy steps and set it down, dust rises. Camera still.",
13:"The two brass pans of the scale swing slowly up and down, dust floats in the sun rays. The camera glides slowly forward to the scale.",
14:"The young man pulls the sack open wider, puts one hand in, stops, and his shoulders sink. The camera comes slowly nearer over his shoulder.",
15:"The hands open and the grey powder with small stones runs down into the sack, dust rises. Camera still, very near.",
16:"The young man pushes the two blue doors shut with both hands, leans his forehead against them and stays so. The camera moves slowly away from him.",
17:"The young man walks slowly away from us along the evening street, he turns his head to one shop and then the next. The camera follows behind him.",
18:"The young man in front looks up at the cinema, the crowd moves in slowly through the door, the bulbs twinkle. The camera glides slowly forward past his shoulder to the lit entrance.",
19:"The young man strokes the poster smooth on the wall with the brush in long strokes from top to bottom. The camera moves slowly sideways.",
20:"The hand gives the paper cone over the counter to the customer's hand, the customer takes it and pulls it back, the bulb swings. Camera still.",
21:"The young man stands still in the shadow and turns his head slowly from the screen to the rows of people, their faces flicker in the changing screen light. The camera comes slowly nearer to him from behind.",
22:"The customers stretch their hands with notes and coins further over the counter, talk and push forward impatiently. The camera moves slowly backward.",
23:"The hand takes two crisps out of the tin box and leaves, then comes back and takes two more. Camera still, very near from above.",
24:"The old hand lays the iron key into the young open palm, the young fingers close round it. Camera still, very near.",
25:"The crowd walks towards the counter, the young man behind it straightens his back and lays both hands on the counter. The camera glides slowly forward past his shoulder.",
26:"The hands shake the bag softly so that the golden crisps settle, then fold the top of the bag over. Camera still, very near.",
27:"The young man leans out of the door, looks left and right along the empty street, then lets his hand sink. Hot air shimmers. The camera comes slowly nearer from behind.",
28:"The bell on the wall shakes fast and rings, the double door below opens and light falls out. Camera still.",
29:"The dense crowd walks fast out of the hall towards the standing camera and passes it at both sides, clothes swing. Camera still.",
30:"The hands turn the empty tin box upside down and tap its bottom, only a few crumbs fall; the waiting people behind look at each other and shake their heads. Camera still.",
31:"The young man takes the empty tin box in his hands, turns it slowly and looks into it, then lifts his head quickly as if he has an idea. The camera comes slowly nearer from behind.",
32:"The young man walks away over the dark empty square, his shadow grows long, the one window goes dark. The camera rises slowly.",
33:"The man on the roof hammers on the tin sheet, the man below lifts his arm and points, then hands up a tool. Morning light. The camera glides slowly forward.",
35:"The man stirs the hot oil with the long ladle in slow circles, steam and sparks rise, fire light moves on the wall. The camera glides slowly round him.",
36:"The hand lifts the ladle with the dark burnt crisps out of the bubbling oil, oil drips down, steam rises. Camera still, very near.",
37:"The fingers turn the burnt slice before the lamp and break it in two, a crumb falls on the plate. Camera still, very near.",
38:"The man bows his head before the small temple with folded hands, the orange flag flutters, the bell swings a little. The camera glides slowly forward past his shoulder.",
39:"The man rides the loaded bicycle away from us through the lane, the pedals turn, the bags swing. The camera follows behind him.",
40:"The old shopkeeper turns the small packet in his fingers, looks at it over his glasses with doubt, then raises his eyebrows and nods slowly. Camera still.",
41:"The women cut potatoes quickly, one stands up and carries a tub to the shed, another turns the drying slices. The camera glides slowly forward from above.",
42:"The hand signs the paper with the fountain pen in one flowing line, stops and lifts the pen. Camera still, very near.",
43:"Workers move on the scaffolding, dust blows over the field, the man in front stands and looks up at the building. The camera rises slowly behind him.",
44:"The man stands before the closed gate, clouds move fast, the lit window flickers, he takes one slow step forward. The camera comes slowly nearer from behind.",
45:"The conveyor belt carries the golden crisps towards us without a stop, the workers at the sides sort with quick hands. The camera glides low over the belt.",
46:"The men in dark suits walk from the gate towards the man in front, he stands and waits. Camera still.",
47:f"{SL} forward between the two men in checked shirts towards the thick contract on the table, the men in suits lean forward.",
48:"The family sits in silence round the lamp, one man lifts his head and looks at the others, a woman lays her hand on the table. The camera moves slowly towards the lamp.",
49:"Moonlight and clouds move over the empty courtyard, the lamp swings in the wind. The camera glides slowly forward to the old black iron pan at the wall.",
50:"The hand pushes the thick contract slowly and firmly away over the table to the other side and pulls back. Camera still, very near.",
51:"The lorries drive one after another out along the road in the morning sun. The camera glides slowly forward from above.",
52:"The workers walk out of the gate towards the standing camera, talk and laugh, swing their lunch boxes. Camera still.",
53:"The mother turns the round bread on the pan, steam rises, the two children look up from their books and smile. The camera comes slowly nearer from the door.",
54:"The two men in suits look out over the city, turn to each other and shake hands. The camera glides slowly forward over the table.",
55:"Dust floats through the light of the single bulb that swings slowly, the shadow of the empty tin box moves on the counter. The camera glides slowly forward to the box.",
56:"Dust floats through the light, the bulb swings slowly, light runs over the golden crisps. The camera glides slowly forward to the full tin box.",
57:"The old father presses his son's shoulder and pats it twice, both look at the field, their clothes move in the wind. The camera moves slowly away from them.",
58:f"{SL} forward past the waiting people towards the young man behind the snack counter, he fills a box and lifts his head.",
59:"The young woman holds the box of popcorn out to us, smiles warmly and tilts her head a little. The camera comes slowly nearer.",
60:"The people look up at the screen, laugh and clap, the silver-blue light flickers over their faces. The camera glides slowly sideways along the row.",
61:"The knife peels a long strip of skin from the potato, the strip falls into the tub, water ripples. Camera still, very near.",
62:"The hand pushes the potato up and down over the slicer, thin slices fall one after another into the water and make rings. Camera still, very near.",
63:"The woman turns the drying potato slices over one after another with quick fingers, the cloth lifts a little in the wind. The camera glides slowly forward from above.",
64:"The golden packets ride on the conveyor belt towards us without a stop, light runs over the foil. The camera stays low.",
65:"The two women lean forward and look down into the dry well, then one turns her head to the other and shakes it. The camera glides slowly forward between them to the well.",
66:"Wind blows dust through the empty village square, the bare branches move. The camera glides slowly forward.",
67:"The belts run, the workers walk between the machines. The camera flies slowly forward high above the hall.",
}
TAIL=" Live-action feature film, real human movement at natural speed, true physics, natural light, fine film grain, one continuous shot. Hands, clothes and things stay the same, nobody appears or vanishes."
HERO={1,14,16,17,18,19,21,25,27,31,32,35,38,39,43,44,46,47,57}; HB=" The man in front is seen from behind the whole time, his face never comes into view."
ORDER=[1,9,4,18,21,29,30,31,35,28,47,50, 5,6,7, 8,10,65, 66,11,12, 13,14,15, 16,17,19, 20,60,22, 23,24,25, 26,27,32, 33,61,62, 63,36,37, 38,39,40, 41,42,43, 44,45,46, 48,49,51, 52,53,54, 55,56,57, 58,59,64, 67,2]
if __name__=="__main__":
    assert sorted(ORDER)==sorted(M),set(M)^set(ORDER)
    for k in M:
        f=[p for d in ("p3","p2","p") for p in sorted(glob.glob(f"{S}{d}/c{k}-*.jpg"))]; f=f[0]
        if k in (28,): f=glob.glob(S+"p2/c28-*.jpg")[0]
        im=Image.open(f).convert("RGB"); w,h=im.size
        if k==61: im=im.crop((int(w*.16),int(h*.16),w,h))
        w,h=im.size; r=832/480
        im=im.crop(((w-h*r)/2,0,(w+h*r)/2,h)) if w/h>r else im.crop((0,(h-w/r)/2,w,(h+w/r)/2))
        im.resize((832,480),Image.LANCZOS).save(D+f"p/v{k}.webp",quality=94)
    p=D+"khoj-cine.json"; J={"tail":TAIL}
    for i in range(0,len(ORDER),3): J["w"+chr(65+i//3)]={f"v{k}":M[k]+(HB if k in HERO else "") for k in ORDER[i:i+3]}
    J["wC"]={k:J[b][k] for b,k in (("wC","v35"),("wA","v1"),("wV","v2"))}; del J["wV"]["v2"]
    J["now"]=sys.argv[1] if len(sys.argv)>1 else "wA wB wC wD"; json.dump(J,open(p,"w"),ensure_ascii=False,indent=1); print([(b,list(J[b])) for b in J if b[0]=="w" and len(b)==2])
