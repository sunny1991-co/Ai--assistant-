"""The Balaji film as MOVING DRAWINGS (owner, 30 Dec: look 7, people really move). Takes the old photo words, puts in the drawn people with their reference pictures.
python balaji_drawn.py list | day SEED names..."""
import json,re,sys; sys.path[:0]=["/home/user/Ai--assistant-/studio/lab/films"]
import balaji_pics as A, balaji_pics2 as B, balaji_pics3 as C
P={}
for m in (A,B,C):
    for k,v in m.P.items(): P[k]=v if isinstance(v,str) else v[0]
used=sorted({int(x) for x in re.findall(r'"v(\d+)"',open("/home/user/Ai--assistant-/studio/lab/films/balaji_film.py").read())})
YN="the young man of the reference picture"; MN="the man of the reference picture"; FN="the old farmer of the reference picture"
HAVE={39:"k1",40:"k2",88:"k3",90:"k4",127:"k6",93:"k7"}      # already moving in the small film
REF={8:"",9:"father+young",11:"young+brother",12:"young+brother",18:"young",20:"young",24:"young",71:"young+brother",102:"adult+brother",125:"young+brother",126:"adult+brother",48:"adult+brother",47:"adult",114:"young",115:"adult+brother",130:"adult+brother",131:"old",85:"adult",129:"adult",107:"old",44:"adult",46:"adult",128:"adult",40:"adult",57:"father+young",123:"father",121:""}
BEHIND={1,4,5,11,32,38,46,57,65,91,97,100,114,115,122,123,124,54,47}          # here the back is right
NEW={9:"Inside a mud house at night, one oil lamp on a stool: the old farmer of the first reference picture stands at the left, side view, with sad eyes and holds out a small white tied cloth bundle on both hands; before him at the right stand three grown young men of twenty, as tall as he is, side view: the first is the young man of the second reference picture in the sky-blue shirt, behind him one in a white checked shirt and one in an olive shirt, both with thin moustaches. They look at the bundle.",
8:"Very near: one wrinkled dark old hand with a white sleeve lays a small white tied cloth bundle into the open palm of one smooth young hand with a sky-blue sleeve, only these two hands in the picture, warm oil lamp light, dark mud wall behind.",
48:"Evening in a simple Indian family room of the 1990s: four men and two women of one family sit round a low table with one lamp, all seen from the side, their faces are seen and serious; a thick paper lies on the table, all look down at it, nobody speaks.",
47:"Seen from behind two Indian men, one in a sky-blue shirt and one in a white checked shirt, who sit at a long polished wooden table: opposite them three men in dark suits against the bright window, on the table in the middle one thick contract and a fountain pen.",
85:"The inner courtyard of a simple Indian house, brick floor, a small open shed with a tin roof on one side, evening: thick white steam rises from a big black iron pan on a fire and fills the light of a bulb, the man of the reference picture stands behind it in the steam and looks into the pan.",
102:"Three Indian brothers, one in a sky-blue shirt, one in a white checked shirt, one in a brown shirt, seen from the side, stand together at a roadside at dusk in the early 1990s and look up at a huge empty white lit advertising board, old round cars and cycle rickshaws pass.",
131:"In a modern bright snack factory the man of the reference picture, side view, bends over a moving belt of golden potato chips and holds one chip up against the light, his eyes on the chip, a small smile."}
STYLE=" Hand-drawn 2D animated film frame, clean dark ink outlines, soft flat painted colours, warm %s palette, detailed painted background, fills the whole picture to all edges. Nobody looks at the viewer. Every hand has five fingers. India. Not a photograph. Bare walls: no signs, no writing, no letters, no labels, no posters with words, no logo."
OLDT=set(range(1,33))|{57,60,65,66,70,71,72,73,74,75,76,77,79,114,121,122,123,124,125,55,56}
def words(k):
    t=NEW.get(k) or P[k]; r=[]
    for a,b,n in ((A.F,FN,"father"),(A.M,MN,"adult"),(A.Y,YN,"young")):
        if a in t: t=t.replace(a,b); r.append(n)
    if k in REF: r=[x for x in REF[k].split("+") if x]
    if k not in BEHIND: t=re.sub(r"(all |both |, )?seen from behind( and from the side in shade| and a little from the side| with folded hands)?",lambda m:(m[1] or "")+"seen from the side, the face is seen"+(" , with folded hands" if m[2] and "folded" in m[2] else ""),t)
    t=re.sub(r",? ?(slightly |small and |small, )?(out of focus|blurred)( behind)?","",t); t=re.sub(r"cream sleeves? with thin brown checks|(simple )?cream checked sleeve|cream sleeves","sky-blue sleeve",t); t=t.replace("in a checked cream shirt","in a sky-blue shirt").replace("in half shadow","").replace("in shade","")
    t=t.replace("curtain , seen","curtain, seen").replace("the face is seen and small","the face is seen")
    names={"young":"The man in the sky-blue shirt is exactly the young man of the reference picture: same face, hair, shirt, brown trousers.","adult":"The man in the sky-blue shirt is exactly the man of the reference picture: same face, moustache, hair, shirt, brown trousers.","father":"The old farmer is exactly the one of the reference picture: same dark face, white beard, turban, white clothes.","brother":"His brother is the man of the other reference picture in the white checked shirt.","old":"The man is exactly the one of the reference picture."}
    return "+".join(f"bw-{x}.jpg" for x in r), t[0].upper()+t[1:]+" "+" ".join(names[x] for x in r)+STYLE%("sepia and earthy brown" if k in OLDT else "natural")
GR=" The whole background and the ground are one plain flat pure green colour (#00FF00) without any shadow, nothing else in the picture. Hand-drawn 2D animated film, clean dark ink outlines, soft flat painted colours. Not a photograph. No writing."
CY="Exact side view, the whole bicycle and the whole rider in the picture, riding to the right: the man of the reference picture sits on an old black Indian roadster bicycle, both hands on the handlebar, one foot on each pedal, he looks ahead to the right. %s Nothing hangs at the front of the bicycle. Both wheels are seen whole, perfectly round circles of the same size."
LN="Flat straight-on side view of one side of a narrow old street in a Gujarati town in the 1980s, like the background of an animated film: %s, a strip of empty dusty road along the whole lower quarter of the picture, exactly level. No people, no vehicles."
EXTRA={"cy1":["bw-adult.jpg",CY%"A big full white cloth sack hangs at the rear carrier over the rear wheel's upper half."+GR],"cy2":["bw-adult.jpg",CY%"On the rear carrier behind the saddle lies one big clear bag full of golden potato chips, tied with a rope."+GR],
"cy3":["bw-adult.jpg","Exact side view from far enough that everything is seen whole: "+CY%"On the rear carrier behind the saddle stands a flat basket with many small clear bags of golden potato chips."+GR],
"ln1":["",LN%"old plastered houses with wooden doors, wooden balconies, small open shops with wooden shelves and awnings"+STYLE%"natural"],"ln2":["",LN%"small open wooden shop fronts with glass jars and jute sacks, a blue door, a brick wall, a neem tree between two houses"+STYLE%"natural"],"ln3":["",LN%"a tea stall with a kettle, a closed wooden shutter, a cream wall with peeling plaster, a small grocery shop with baskets"+STYLE%"natural"],
"old1":["bw-adult.jpg","Character sheet picture, half body, turned a little to the side: the man of the reference picture forty years older, now sixty-five: same face and same nose, short grey hair, grey moustache, soft wrinkles round the eyes, a calm kind smile, a plain white shirt with fine blue checks, plain light background."+STYLE%"natural"],
"old2":["bw-adult.jpg","Side view, half body: the man of the reference picture as an old man of sixty-five with white-grey hair, grey moustache, wrinkles, the same nose and face, simple sky-blue shirt, plain light background."+STYLE%"natural"]}
def todo(): return [k for k in used if k in P and k not in HAVE]
if __name__=="__main__":
    if sys.argv[1]=="list":
        for k in todo(): print(k,words(k)[0],words(k)[1][:260])
        print(len(todo()))
    else:
        f="/home/user/Ai--assistant-/studio/lab/day/khoj.json"; d=json.load(open(f)); n=[x if x in EXTRA else int(x) for x in sys.argv[3:]] or todo(); nm=lambda k: k if k in EXTRA else f"n{k}"
        d.update(pics={nm(k):EXTRA.get(k) or list(words(k)) for k in n},todo=[nm(k) for k in n],seeds=[int(sys.argv[2])],tail="",talks=[],wide=True,run=f"Balaji drawn {sys.argv[2]} {n[0]}"); json.dump(d,open(f,"w"),ensure_ascii=False,indent=1); print(len(n))
