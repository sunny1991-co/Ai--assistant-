"""Scenes of the 3 January film (story of Lumpak, tulsi, talk at home): python kumbh_pics2.py SEED adds them to day/khoj.json; python kumbh_pics2.py moves FOLDER kc1:SEED ... makes the batches wm0.. ready for motion"""
import json,sys
A=" Real photograph, film still, 35 mm lens, natural colours, fine skin and cloth detail. No other person anywhere, not even far away. Two hands with five fingers. No letters, no signs, no text, no logo."
OLD=" Ancient India, nothing modern anywhere, no wires, no lamps of today."
P={
"kc1":"Cold winter night in an ancient forest: one single young Indian man of twenty-five with tangled shoulder-long black hair sits under a huge old peepal tree in side view, wrapped in a thin torn brown shawl, knees drawn to his chest, arms round his knees, he shivers, pale fog, blue moonlight on the bark."+OLD+A,
"kc2":"Early morning at the foot of a huge old peepal tree: one single young Indian man of twenty-five with tangled shoulder-long black hair and a torn brown shawl kneels in side view and lays wild fruits, small mangoes and berries, on a big green leaf among the roots, soft golden light through fog."+OLD+A,
"kc3":"Evening before a great carved stone gate of an ancient Indian palace: one single young Indian man of twenty-five with shoulder-long black hair in fine torn silk walks away from the gate on a stone road, seen from behind, head lowered, long shadow, warm torches at the gate."+OLD+A,
"kc4":"Dusk in the courtyard of a small Indian home today: one single Indian woman of fifty in a maroon cotton saree kneels in side view before a small brick planter with a bushy green tulsi basil plant and sets a small burning clay lamp down beside it, warm light on her face."+A,
"kc5":"Winter evening on an Indian street side today: an Indian man of forty in a blue sweater bends down in side view and lays two yellow bananas into the open hands of a thin old man with white beard who sits on the ground in a grey blanket, both look at the fruit, warm street light, soft dark background."+A.replace("No other person anywhere","Only these two people, no other person anywhere"),
"kc6":"Sunday morning in a simple Indian living room today: an Indian couple of forty sits at a small wooden table in side view facing each other, she in a green saree points with a finger at an open plain notebook, he in a white kurta holds a glass of tea and listens to her, soft window light."+A.replace("No other person anywhere","Only these two people, no other person anywhere"),
}
MV={
"kc1":"The young man shivers, pulls the thin shawl tighter round his shoulders and bends his head to his knees, fog drifts slowly past. The camera glides slowly nearer.",
"kc2":"The young man lays the last fruit gently on the leaf, folds both hands before his chest and bows his head, light moves through the fog. The camera moves slowly in an arc around him.",
"kc3":"The young man walks away from the gate with slow natural steps, head lowered, the torches flicker, dust moves at his feet. The camera follows him slowly.",
"kc4":"The woman sets the lamp down, draws her hands back, folds them before her chest and bows her head, the flame flickers, the leaves of the plant tremble. The camera comes slowly nearer.",
"kc5":"The man lays the bananas into the open hands of the old man, the old man closes his fingers round them and nods, the man smiles. The camera comes slowly nearer.",
"kc6":"The woman moves her finger down the page and speaks calmly, the man nods and takes a sip of tea, steam rises from the glass. The camera glides slowly sideways.",
}
B="/home/user/Ai--assistant-/studio/lab/day/"
if sys.argv[1]=="moves":
    from PIL import Image
    n=[]
    for a in sys.argv[3:]:
        k,seed=a.split(":"); im=Image.open(f"{sys.argv[2]}/{k}-{seed}.jpg").convert("RGB"); w,h=im.size; c=int(w*9/16); y=max(0,(h-c)//2); im.crop((0,y,w,min(h,y+c))).resize((1280,720),Image.LANCZOS).save(f"{B}p/{k}.webp",quality=94); n.append(k)
    f=B+"khoj-cine.json"; J=json.load(open(f)); b=[]
    for i in range(0,len(n),3): q=f"wm{i//3}"; J[q]={k:MV[k] for k in n[i:i+3]}; b.append(q)
    json.dump(J,open(f,"w"),ensure_ascii=False,indent=1); print(*b)
else:
    f=B+"khoj.json"; J=json.load(open(f)); J["pics"].update({k:["",v] for k,v in P.items()}); J["todo"]=list(P); J["seeds"]=[int(x) for x in sys.argv[1:]]; J["talks"]=[]; J["run"]=f"kumbh 3 january pictures {sys.argv[1]}"; json.dump(J,open(f,"w"),ensure_ascii=False,indent=1); print(J["todo"],J["seeds"])
