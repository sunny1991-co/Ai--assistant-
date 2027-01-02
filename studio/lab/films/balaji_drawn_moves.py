"""Movements of the drawn Balaji film: chosen pictures -> day/p/nNN.webp, words -> khoj-cine.json, batches of three (names begin with w = 65 drawings).
python balaji_drawn_moves.py PREFIX SEED:names.. (e.g. b 5301:cr1,2,5 5101:1,6)  prints the batch names"""
import json,re,sys
from PIL import Image
sys.path.insert(0,"/home/user/Ai--assistant-/studio/lab/films"); S="/tmp/claude-0/s/645502887385/scratchpad/"; D="/home/user/Ai--assistant-/studio/lab/day/"
import balaji_moves as A, balaji_moves2 as B
OLD={int(k):v for k,v in json.load(open(S+"oldmoves.json")).items()}
OLD={**{k:v for k,v in A.M.items() if isinstance(v,str)},**{k:(v if isinstance(v,str) else v[-1]) for k,v in B.P.items() if str(k).isdigit() and isinstance(v if isinstance(v,str) else v[-1],str)},**OLD}
MV={"rchips":"A brown hand comes in from the right, takes one crisp from the tray and goes out again, a few crisps slide after it. The camera comes slowly nearer from above.",
"x15":"The two women on the left step up to the two others, they nod to each other and talk, one laughs and moves her hand, the steel boxes swing a little, their sarees sway. The camera glides slowly sideways.",
"cr1":"The man pedals: his legs push the two pedals round and round in an even rhythm, knees go up and down, his body sways a little, the bag of crisps trembles. The bicycle stays exactly in the middle of the picture at the same place, the green background stays plain green. The camera does not move at all.",
1:"The young man sits before the torn seat and sews with small calm movements of his right arm, his back moves a little. The bulb swings gently, dust floats. The camera glides slowly forward between the dark red seats towards him.",
2:"The hand pulls the needle with the white thread upward out of the red cloth in one long steady stroke, then lowers it again to the seat. The camera comes slowly nearer.",
4:"The young man lifts the lid, looks into the empty tin and lifts his head slowly to the waiting people, the people hold out their coins and move their heads. The bulb swings. The camera glides slowly forward to him.",
5:"The old farmer walks to the left with slow natural steps and pulls the white bullock on the rope behind him, the bullock walks too, dust rises at their feet. The camera travels sideways with them to the left.",
6:"The old farmer looks over his dry field, lowers his head slowly and leans on his stick, his white clothes move in the wind. The camera moves slowly in an arc nearer to him.",
7:"The old thumb presses down firmly on the paper, rolls a little from side to side and lifts slowly, a dark thumb print stays on the paper. The camera comes slowly nearer.",
8:"The old hand lays the small white bundle into the young open palm and lets it go, the young fingers close round it slowly. The camera comes slowly nearer.",
9:"The old father steps forward and holds out the white bundle on both hands, the young man in the sky-blue shirt takes one step to him and takes it with both hands, the lamp flame flickers. The camera glides slowly nearer to the bundle.",
12:"The two men lift the heavy sack and carry it with short heavy steps into the room, dust floats in the sun rays. The camera moves slowly sideways with them.",
14:"The young man pulls the sack open wider, puts one hand in and lifts grey powder, stops, and his shoulders sink. The camera comes slowly nearer over his shoulder.",
16:"The young man pushes the two blue doors shut with both hands, then leans his forehead against them and stays so. The camera moves slowly away from him.",
17:"The young man walks to the right along the evening street with natural steps, he turns his head to one shop and then to the next. The camera travels sideways with him.",
18:"The young man looks up at the big boards and turns his head slowly from one to the other, the rows of bulbs blink in turn like running lights. The camera glides slowly forward past his shoulder.",
19:"The young man strokes the poster smooth on the wall with the brush in long strokes from top to bottom, people walk in the lane behind. The camera moves slowly sideways.",
21:"The young man at the curtain turns his head slowly from the screen to the rows of people, light flickers over all faces, the people laugh. The camera glides slowly past him to the people.",
24:"The old man gives the iron key into the hand of the young man, the young man takes it and closes his fingers round it, both nod and smile. The camera comes slowly nearer.",
29:"The crowd of men and women walks out towards us with quick natural steps, arms swing, they talk with each other and pass at both sides of the standing camera.",
30:"The two hands shake the empty round tin over the counter, the last crumbs fall, the waiting people behind look at each other and shake their heads. The camera comes slowly nearer.",
31:"The young man sits on the steps, breathes out, lets his head sink slowly and lays his hand over his eyes, the lamp light flickers on the wet ground. The camera moves slowly in an arc nearer to him.",
32:"The young man walks slowly away to the dark house with natural steps, his shadow follows him, the lamp over the door flickers. The camera follows him slowly from behind.",
33:"The man at the shed lifts the tin sheet and sets it up against the roof, the man in front walks to him and takes hold of the other end. The camera glides slowly forward.",
35:"The man stirs the hot oil with the long skimmer in slow round strokes, flames flicker, smoke rises, he bends nearer and looks into the pan. The camera moves slowly in an arc around the fire.",
38:"The man lifts both folded hands to his forehead and bows his head before the temple, the orange flag flutters in the wind. The camera glides slowly forward past his shoulder.",
43:"Workers on the scaffolding hammer and carry bricks, dust floats, the man in front turns his head slowly from left to right over the building. The camera moves slowly in an arc around him.",
44:"The man walks slowly to the closed gate with natural steps and lays his hand on the bars, clouds move fast. The camera follows him slowly from behind.",
46:"The three men in dark suits walk from the car towards the man in front with quick natural steps, he stands and waits. The camera glides slowly sideways behind him.",
47:"The man in the middle of the three in suits pushes the paper over the table towards us, the man in the sky-blue shirt lifts his hand from the table and leans back. The camera glides slowly forward between the two men.",
48:"The man in the sky-blue shirt lifts his head slowly from the papers and looks at his brother, the brother shakes his head slowly, the lamp swings a little. The camera moves slowly nearer to the table.",
50:"The hand pushes the pile of papers slowly and firmly away over the table to the man in the dark suit and pulls back. The camera comes slowly nearer.",
51:"The white lorries drive one after another out along the road, people walk between the boxes, long shadows. The camera flies slowly forward from above.",
52:"The workers walk out of the gate towards us with natural steps, talk with each other and laugh, their arms swing. The camera moves slowly backward before them.",
54:"The two men in suits turn to each other, one shows with his hand to the city, the other nods. The camera glides slowly forward.",
60:"The people look up to the screen, laugh and clap, the silver-blue light flickers over their faces. The camera glides slowly sideways along the row.",
65:"The four women bend forward and look down into the dry well, one turns her head to the other and shakes it, their sarees move in the wind. The camera glides slowly forward to the well.",
66:"Strong wind blows dust through the empty village square, the bare branches move. The camera glides slowly forward past the tree.",
70:"The far farmer walks behind the two oxen that pull the plough, dust rises. The old man in front lowers his head slowly. The camera moves slowly in an arc around the old man.",
71:"The flame flickers, the man in the sky-blue shirt bows his head into his hand, the brother beside him lays a hand on his shoulder, the shadows on the wall move. The camera glides slowly nearer to the lamp.",
72:"The man in the white shirt gives the ticket, the young man at the door takes it, nods and lets him pass in, the queue moves on one step. The camera glides slowly nearer.",
74:"The young man sweeps between the seats with calm long strokes and goes one step on, dust floats in the light. The camera glides slowly sideways along the seats.",
75:"The young man takes the round tin with both hands and turns with it to the door, the delivery man lets go and puts his foot on the pedal. The camera comes slowly nearer.",
81:"The fingers turn the thin slice slowly in the lamp light, a drop runs down and falls. The camera comes slowly nearer.",
85:"Thick steam rises from the pan and rolls through the light, the fire flickers, the man stirs slowly and turns his face away from the heat. The camera glides slowly upward with the steam.",
87:"He bows his head slowly before the burning lamp, the smoke rises, the flame flickers. The camera moves slowly in an arc nearer to him.",
89:"He writes, looks up shortly, shakes his head and waves with one hand, then goes on writing. The camera comes slowly nearer over the counter.",
91:"The man walks slowly away from us into the dark lane with tired steps, the bag swings in his hand. The camera follows him from behind.",
97:"The man walks into the hall with calm natural steps and looks round to both sides, steam rises. The camera follows him from behind.",
110:"The women walk towards us with natural steps, talk to each other and laugh, their sarees move in the wind. The camera moves slowly backward before them.",
114:"The light of the screen flickers over the rows, the people laugh, the young man at the wall turns his head slowly from the screen to them. The camera glides slowly from the people to him.",
115:"The two brothers walk on away from us side by side with natural steps, dust rises golden. The camera follows them slowly from behind.",
121:"The old man in white walks slowly with natural steps to the fire under the tree, the men at the fire turn their heads to him, sparks rise. The camera travels sideways with him.",
126:"The man in front sets one more brick on the small stove and wipes his forehead, the brother comes walking from the right with the big black pan and sets it down on the stove. The camera glides slowly nearer.",
129:"The man in the sky-blue shirt walks through the door into the hall and looks round, the workers stir in the big vats, steam rises. The camera follows him from behind.",
130:"The man at the left speaks and moves his open hand, the brother opposite lowers his head slowly and nods, the lantern flame flickers. The camera moves slowly in an arc nearer to the lantern.",
131:"The old man turns the golden chip slowly against the light, looks at it closely, smiles and nods, the chips on the belt move on. The camera moves slowly nearer to his face."}
MV.update({
36:"The hand holds the ladle with the dark burnt crisps over the bubbling oil, oil drips down, the oil bubbles, steam rises. The camera comes slowly nearer.",
41:"The women cut potatoes with quick small hand movements and talk with each other, one bends to the drying slices and turns them over. The camera glides slowly forward from above.",
45:"The conveyor belt carries the round golden crisps towards us without a stop, the two workers sort with quick hands and look only at the belt. The camera glides low over the belt.",
58:"The man behind the counter gives a box to the customer in front of him, the customer takes it and goes away to the side, the queue moves on one step. The camera glides slowly forward along the queue.",
59:"The young woman looks down at the box of popcorn, smiles, turns to the left and reaches it to somebody at the side. The camera moves slowly in an arc around her.",
61:"The knife peels a long strip of skin from the potato, the strip falls into the tub, the water ripples. Two hands only. The camera comes slowly nearer.",
63:"The woman turns the drying potato slices over one after another with quick fingers, the cloths lift a little in the wind. The camera glides slowly forward from above.",
64:"The golden packets ride on the conveyor belt without a stop, light runs over the foil, the workers at the sides pick up packets. The camera glides slowly sideways along the belt.",
67:"The two belts run and carry the crisps, the workers walk between the machines. The camera flies slowly forward high through the hall.",
76:"Dust floats, the bulb swings a little and the shadows of the three tins move over the wall. The camera glides slowly from left to right along the shelf.",
101:"The white lorries drive on towards us one behind the other, the headlights glitter, dust rises. The camera moves slowly sideways.",
105:"The old man looks into the small packet, raises his eyebrows, laughs with closed lips and nods to himself. The camera comes slowly nearer in an arc.",
108:"The lorries move slowly away from the ramps, people carry boxes, mist drifts over the fields. The camera flies slowly forward from above."})
MV.update({
20:"The young man gives the small bag of crisps into the hand of the customer, the customer takes it, nods and smiles, the young man pulls his hand back. The bulb swings a little. The camera glides slowly nearer.",
27:"The young man pulls the door shut, stands a moment, then turns and walks away along the lane with slow steps. The camera glides slowly sideways with him.",
56:"Dust floats in the light, the bulb swings slowly and the shadows of the box move on the counter. The camera glides slowly in an arc nearer to the box full of crisps.",
79:"The young man looks down at the empty tin, breathes out and shakes his head slowly, the people behind go into the dark hall one after another. The camera comes slowly nearer to him.",
82:"The oil bubbles strongly round the thin slices, the slices swim and turn, flames flicker under the pan, steam rises. The camera moves slowly in an arc around the pan.",
94:"The shopkeeper takes the bag from the line and reaches it over the counter to the left, the hanging bags swing a little. The camera glides slowly sideways.",
96:"The three men sort the crisps on the trays with quick hands and talk with each other, the bulbs swing. The camera glides slowly down nearer to them.",
98:"The silver packets come out of the machine one after another and ride down the belt to the right without a stop, the roller turns. The camera glides sideways with the packets.",
99:"The two hands press the silver packet a little from both sides, it bulges and springs back, light runs over the foil. The camera comes slowly nearer.",
102:"The three brothers look up to the big bright board, one lifts his arm and shows to it, the others nod. The black and yellow taxi stands still. The camera glides slowly forward behind them.",
103:"The hand drops more round crisps into the jar one after another, the needle of the scale moves a little. The camera comes slowly nearer.",
104:"The two hands pull the packet open a little wider and tilt it, the crisps slide forward. The camera comes slowly nearer.",
107:"The old man walks to the right between the machines with calm natural steps and turns his head to a machine. The camera travels sideways with him.",
122:"The flames flicker, sparks rise, the old man at the left speaks and moves his open hand, the others nod. The camera moves slowly in an arc around the fire.",
123:"The old farmer waves slowly with one hand, the old bus drives away from us along the dusty road and gets smaller, dust rises. The camera comes slowly nearer behind him.",
125:"The young man pours tea into the glass, steam rises, his helper speaks to the customers and moves his hand, the woman nods. The camera glides slowly sideways along the counter."})
MV.update({38:"The man stands still with his palms pressed together and bows his head slowly a little deeper, then lifts it again. The orange flag flutters in the wind. Only this one man. The camera moves slowly nearer."})
MV.update({89:"The shopkeeper shakes his head and waves with his flat hand, then bends over his account book and writes; the man before the counter lowers his head and his shoulders sink. They look only at each other and at the book. The camera comes slowly nearer from the side."})
MV.update({
"rproj":"The two big film reels turn steadily, dust drifts through the white beam of light, the beam flickers. The camera moves slowly in an arc around the projector.",
"rdiya":"The flame of the lamp dances in a light wind, its light moves over the stone and the petals, one petal is blown away. The camera comes slowly nearer.",
"rseats":"The light of the screen flickers over the seats, dust drifts in the beam. The camera glides slowly low along the rows of seats.",
"rpack":"The silver packets ride without a stop on the steel belt from left to right, light runs over the foil. The camera glides slowly sideways with them.",
"rshake":"The two hands shake each other firmly up and down two times and stay together. The camera moves slowly in an arc nearer to the hands.",
"rsteam":"Thick white steam rises from the black pot and drifts away, the wood fire flickers, small sparks fly, the bulb swings a little. The camera comes slowly nearer.",
"x1":"The man thinks, breathes out slowly, his eyes move, then he lifts his head a little. The lantern flame flickers on his face. The camera comes slowly nearer to his face.",
"x3":"The old farmer looks down with wet eyes, blinks slowly and shakes his head a little. The camera comes slowly nearer to his face.",
"x4":"The stout man chews the round crisp, raises his eyebrows, nods and smiles with closed lips. The camera moves slowly in an arc nearer to him.",
"x5":"The young man counts the notes in his hand slowly, lowers them and looks at the lamp. The lamp flame flickers, his shadow moves on the wall. The camera glides slowly nearer from the side.",
"x6":"The two men peel potatoes with small knife movements, one says something, both laugh, a potato falls into the tub. The bulb swings a little. The camera moves slowly in an arc around them.",
"x9":"The man shakes his head calmly two times and pushes the pile of papers slowly away from himself. The camera comes slowly nearer to him.",
"x10":"The man in the suit smiles, pushes the pile of papers forward over the table and leans back. The camera glides slowly sideways past the window.",
"x11":"The old man walks to the two women, folds his hands, they smile and bow their heads a little. The camera travels sideways with him.",
"x12":"The old man looks into the distance, breathes in deeply and smiles a little, leaves move in the wind, birds fly far away. The camera moves slowly in an arc around him towards the sunrise."})
MV.update({      # second drawings of 30 Dec (seed 5601)
11:"The three young men walk away from us down the old lane with natural steps, their arms and bags swing a little, dust in the light. The camera follows slowly behind them.",
23:"The hand takes the last round crisps out of the tin one after another, the bulb swings a little, the light moves on the table. The camera comes slowly nearer from above.",
25:"The young man hands the small bag to the first customer, the customer takes it and gives a coin, the people in the queue move up and talk with each other. The camera glides slowly sideways along the queue.",
26:"The two hands turn the clear bag slowly in the light, the crisps slide inside. The camera moves slowly in an arc around the bag.",
37:"The hand turns the dark burnt crisp slowly between two fingers and lays it down on the plate. The camera comes slowly nearer.",
52:"The workers walk one behind the other from left to right with natural steps, some talk with each other, their arms swing. The camera travels slowly sideways with them, the sun rises behind the trees.",
73:"The young man walks to the right with a small torch in his hand, its beam moves over the seats, the couple follows him with natural steps. The camera travels sideways with them.",
92:"The hand lifts the burnt crisp out of the tray and puts it aside, then takes the next one. The camera glides slowly over the tray.",
109:"The belt carries the crisps slowly on, steam rises, the two workers turn crisps with their hands and look down at them. The camera travels slowly sideways along the belt.",
124:"The young man walks to the right through the lobby with natural steps, the people behind talk and move slowly, the bulbs flicker a little. The camera travels sideways with him."})
MV.update({      # third drawings (seed 5701)
"rcrack":"Dust blows low over the cracked earth from left to right, the dry twigs tremble in the wind. The camera glides slowly low forward over the cracked ground.",
"rfire":"The flames flicker and dance, sparks fly up to the stars, light moves on the mud walls. The camera moves slowly in an arc around the fire.",
"rmud":"The oil boils and bubbles in the pan, the flames below flicker, thin smoke rises. The camera comes slowly nearer.",
"x13":"The young man walks to the right with natural steps and holds the tray with the tea glasses level before him, the three people behind talk with each other. The camera travels sideways with him.",
"x14":"The people push forward to the lit counter, wave their raised hands and move their heads, we see only their backs. The camera glides slowly forward behind them.",
"x2":"The young man takes the round crisp from his lips, looks at it, chews and nods with a growing smile. The bulb swings a little. The camera comes slowly nearer to him.",
"x8":"The shopkeeper pushes one bag to the boy, the boy takes it with both hands and smiles, the man and the woman behind him move nearer. The camera moves slowly sideways along the counter."})
CROP={"x15":(.86,.75,1),1:(.92,0,1),17:(.89,0,1),129:(.94,0,0)}      # letters at the edge cut away: (size, left.., top..)
def words(k):
    t=MV.get(k) or OLD[k]; t=t.replace(" The man in front is seen from behind the whole time, his face never comes into view.","").replace("Camera still, very near from above.","The camera comes slowly nearer.").replace("Camera still, very near.","The camera comes slowly nearer.").replace("Camera still.","The camera moves slowly sideways.")
    return t
if __name__=="__main__":
    names=[]; J=json.load(open(D+"khoj-cine.json"))
    for g in sys.argv[2:]:
        sd,l=g.split(":"); src={"5101":"cf1","5201":"cf2","5301":"cf3","5401":"d2","5501":"d3","5601":"d4","5701":"d5"}.get(sd,sd)
        for x in l.split(","):
            k=int(x) if x.isdigit() else x; n=f"n{k}" if isinstance(k,int) else k; im=Image.open(f"{S}bala/look/{src}/{n}-{sd if sd.isdigit() else ''}.jpg").convert("RGB"); w,h=im.size
            z,lx,ty=CROP.get(k,(.96 if n!="cr1" else 1.0,.5,.5)); a=16/9; ch=h*z; cw=min(ch*a,w*(z if n!="cr1" else 1)); ch=cw/a; x0=(w-cw)*lx; y0=(h-ch)*(.5 if k not in CROP else (1 if ty else 0)); im.crop((int(x0),int(y0),int(x0+cw),int(y0+ch))).resize((1280,720),Image.LANCZOS).save(f"{D}p/{n}.webp",quality=94); names.append((n,words(k)))
    b=[]
    for i in range(0,len(names),3): q=f"w{sys.argv[1]}{i//3}"; J[q]=dict(names[i:i+3]); b.append(q)
    json.dump(J,open(D+"khoj-cine.json","w"),ensure_ascii=False,indent=1); print(" ".join(b))
