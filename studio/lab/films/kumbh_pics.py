"""Real-looking scenes with people of India for the Kumbh film of 2027 (free archives have hardly any). python kumbh_pics.py SEED: adds them to day/khoj.json beside what is in "pics" """
import json,sys
T=" Real photograph taken in India today, film still, 35 mm lens, natural colours, soft light, fine skin and cloth detail, soft background. Everybody is busy with the thing in the picture and looks at it, nobody looks towards us. Each person has two hands with five fingers. No letters, no signs, no text anywhere, no logo."
P={
"kb1":"Dusk under a big old peepal tree with a stone platform round its trunk: an Indian woman of fifty in a dark blue cotton saree, seen from behind at an angle, bends down and sets one small burning clay oil lamp on the platform among the roots, warm lamp light on her hands.",
"kb2":"Evening in a small Indian grocery shop full of sacks and glass jars without labels: the shopkeeper, a man of forty-five with a moustache in a light checked shirt, sits behind the wooden counter in side view and writes with a pen in a long red account book, one bulb above him.",
"kb3":"Night in a simple Indian bedroom: a man of forty in a white vest sits sleepless on the edge of his bed, seen from behind at an angle, head lowered, blue moonlight through the window falls on him, a ceiling fan above.",
"kb4":"Daylight at the window of an Indian home: a woman of thirty-eight in a green and yellow cotton saree sits in side view at an old black sewing machine and guides orange cloth under the needle with both hands, thread rolls beside her.",
"kb5":"Before sunrise in a small Indian room: a student of eighteen, a young man in a grey sweater, sits in side view at a wooden table under a small lamp and writes in a notebook, books piled beside him, first blue light in the window.",
"kb6":"Morning on the verandah of a small Indian house: a grandmother of seventy with white hair in a cream saree sits on a wooden cot in side view, holds a phone at her ear and smiles happily, tulsi plant in the courtyard behind.",
"kb7":"Cold winter evening beside an Indian road: a man of forty in a brown jacket, side view, lays a thick grey woollen blanket round the shoulders of a poor old man with a white beard who sits on the pavement, warm street light.",
"kb8":"Doorway of an old Indian family house in warm afternoon light: two brothers of about forty, one in a white kurta and one in a blue shirt, embrace each other tightly, side view, eyes closed, a travel bag stands on the ground.",
"kb9":"Evening in an Indian home: a family of four, father, mother, boy and girl, sits on the floor seen from behind before a small wooden home shrine with one burning brass lamp and marigold flowers, hands folded, warm light. The shrine is plain, no figure is seen.",
"kb10":"Very near on a wooden table: the brown hands of an Indian woman with red glass bangles put folded plain orange and violet paper notes without any print into a small steel box, warm lamp light.",
"kb11":"Late evening in an Indian office: a man of thirty-five in a white shirt sits alone at his desk in side view before a high pile of plain files and turns over a sheet of paper, one desk lamp, empty dark desks behind him.",
"kb12":"Evening in an Indian living room: husband in a blue shirt and wife in a maroon saree, both about forty, sit at the two ends of a sofa turned away from each other, she looks to the window, he looks down at the floor, seen from the side.",
"kb13":"Morning at the gate of an Indian house: a woman of forty in an orange saree gives a folded plain violet paper note into the hand of a street sweeper, a man of fifty in a blue work shirt with a long broom in his other hand, side view, both smile at each other.",
"kb14":"Golden evening in the courtyard of an Indian village house: a grandson of twenty in a mustard shirt sits beside his grandfather with white beard and white turban on a string cot, both hold small steel tea glasses and talk with each other, side view.",
}
MV={
"kb1":"The woman draws her hand back from the lamp, folds both hands before her chest and bows her head, the flame flickers, leaves move. The camera glides slowly nearer.",
"kb2":"The shopkeeper writes a line in the account book, turns the page over and writes on. The bulb swings a little. The camera moves slowly sideways along the counter.",
"kb3":"The man breathes out, lowers his hands slowly from his face to his knees and lifts his head a little, light of the moon moves on the wall. The camera comes slowly nearer.",
"kb4":"The needle runs up and down, the woman pushes the orange cloth slowly on with both hands. The camera moves slowly in an arc around the sewing machine.",
"kb5":"The student writes on in his notebook with calm movements, stops, thinks and writes again. The camera glides slowly nearer past the lamp.",
"kb6":"The grandmother listens to the phone, nods and laughs softly, the tulsi leaves move in the wind. The camera comes slowly nearer in an arc.",
"kb7":"The man lays the blanket round the old man, the old man pulls it closer with one hand and nods thankfully. The camera comes slowly nearer.",
"kb8":"The two brothers hold each other and one pats the back of the other. The camera moves slowly in an arc around them.",
"kb9":"The family sits with folded hands and bows the heads slowly, the lamp flame flickers. The camera glides slowly forward over their shoulders to the lamp.",
"kb10":"The hand drops the coin into the clay pot, takes another coin from the heap and drops it in as well. The camera comes slowly nearer.",
"kb11":"The man turns one sheet of paper over, reads, leans back and rubs his neck. The camera moves slowly sideways past the pile of files.",
"kb12":"The wife looks out of the window and breathes out, the husband lowers his head, neither looks at the other. The camera moves slowly away from them.",
"kb13":"The woman puts the note into the hand of the sweeper, he closes his fingers over it, both nod and smile at each other. The camera comes slowly nearer.",
"kb14":"The grandson says something, the grandfather laughs and nods, both hold their tea glasses, steam rises. The camera moves slowly in an arc nearer to them.",
}
T2=" Real photograph taken in India today, film still, 35 mm lens, natural colours, soft light, fine skin and cloth detail. The rest of the picture is empty of people: no other person anywhere, not even far away. Two hands with five fingers. No letters, no signs, no text anywhere, no logo."
REDO={      # 30 Dec 16:45: a crowd sat in the bedroom, the woman was there twice, paper cards instead of savings
"kb1":"Dusk in an empty village place: one single Indian woman of fifty in a dark blue cotton saree kneels at the left in side view before the thick trunk of an old peepal tree at the right and holds her hand over one small burning clay oil lamp among the roots, warm lamp light on her face.",
"kb3":"Night in a small simple Indian bedroom: one single man of forty in a white vest sits sleepless on the edge of his bed in side view, elbows on his knees, head lowered into his hands, blue moonlight from the window falls on him, bare wall behind.",
"kb10":"Very near on a wooden table: the brown right hand of an Indian woman with red glass bangles drops a silver coin into the slot of a round red clay money pot, a small heap of silver coins lies beside it, warm lamp light, dark background."}
B="/home/user/Ai--assistant-/studio/lab/day/"
if __name__=="__main__" and sys.argv[1]=="moves":                           # python kumbh_pics.py moves FOLDER kb1:5601 ...: the chosen pictures become batches wk0..
    from PIL import Image
    n=[]
    for a in sys.argv[3:]:
        k,seed=a.split(":"); im=Image.open(f"{sys.argv[2]}/{k}-{seed}.jpg").convert("RGB"); w,h=im.size; c=int(w*9/16); y=max(0,(h-c)//2); im.crop((0,y,w,min(h,y+c))).resize((1280,720),Image.LANCZOS).save(f"{B}p/{k}.webp",quality=94); n.append(k)
    f=B+"khoj-cine.json"; J=json.load(open(f)); b=[]
    z=4 if "wk0" in J else 0
    for i in range(0,len(n),3): q=f"wk{z+i//3}"; J[q]={k:MV[k] for k in n[i:i+3]}; b.append(q)
    json.dump(J,open(f,"w"),ensure_ascii=False,indent=1); print(*b)
elif __name__=="__main__":
    f=B+"khoj.json"; J=json.load(open(f)); J["pics"].update({k:["",v+T2] for k,v in REDO.items()}); J["todo"]=list(J["pics"]); J["seeds"]=[int(sys.argv[1])]; J["talks"]=[]; J["run"]=f"drawn redo and kumbh people {sys.argv[1]}"; json.dump(J,open(f,"w"),ensure_ascii=False,indent=1); print(len(J["todo"]),J["todo"])
