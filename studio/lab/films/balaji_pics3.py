"""Third part of the Balaji film (owner, 29 Dec 19:20: what is seen is spoken of; camera moves more than in the model films).
Twelve lines that tell the picture, twelve new pictures 120-131 with following cameras.  python balaji_pics3.py day [names] | script"""
import json,sys; sys.path[:0]=["/home/user/Ai--assistant-/studio/lab/films"]
from balaji_pics import Y,M,F,CIN,CTR,YARD,TAIL
D=[ # after which line, its key, the words
(3,'3+d',"औरतें घड़े लेकर कुएँ तक आई हैं। रस्सी नीचे जाती है, बहुत नीचे... और घड़ा ख़ाली ही ऊपर आ जाता है।"),
('3+d','3+e',"शाम ढली, तो चौपाल पर आग जली। लोग उसे घेरकर बैठे हैं। एक बूढ़ा हुक्का लिए धीरे-धीरे उनकी तरफ़ आ रहा है। और सबके बीच बात एक ही है। बारिश कब आएगी?"),
(6,'6+d',"सुबह की बस आई है। छत पर गठरियाँ बँधी हैं। पिता सड़क के किनारे खड़े हैं, और बस धूल उड़ाती हुई दूर निकल जाती है।"),
('9+0','9+d',"बीच में एक दीया जल रहा है। तीनों भाई उसे घेरकर बैठे हैं, सिर झुके हुए। कोई कुछ नहीं बोलता।"),
(10,'10+d',"बाहर बल्बों की लड़ियाँ जगमगा रही हैं। दीवार पर बड़े-बड़े पोस्टर हैं। टिकट के लिए धक्का-मुक्की है, और उसी भीड़ के बीच से वो अंदर जा रहा है।"),
(14,'14+d',"केतली से भाप उठ रही है। एक भाई गिलास भरता है, दूसरा पैसे गिनता है, और सामने हाथ ही हाथ हैं।"),
(20,'20+d',"एक भाई ईंटें जमाकर चूल्हा बना रहा है। दूसरा बड़ी सी कड़ाही उठाए चला आ रहा है। और कोने में, आलू की बोरी खुली रखी है।"),
(21,'21+d',"रात का वक़्त है। चूल्हे में लकड़ियाँ चटक रही हैं, कड़ाही में तेल उबल रहा है, और भाप के पीछे चंदूभाई का चेहरा भी ठीक से नहीं दिखता।"),
(24,'24+d',"साइकिल के दोनों तरफ़ थैलियाँ टँगी हैं। तंग गली, ऊबड़-खाबड़ रास्ता, और हर मोड़ पर एक नई दुकान।"),
('26+0','26+d',"दरवाज़े से अंदर आइए। बड़े-बड़े कड़ाह हैं, सिर पर टोपी लगाए लोग हैं, और गरम वेफ़र का ढेर पहाड़ जैसा दिखता है।"),
(31,'31+d',"मेज़ के बीच में लालटेन रखी है। एक भाई कुछ कहता है। बाक़ी सब उसे देखते हैं। फिर सबकी नज़रें झुक जाती हैं।"),
('33+0','33+d',"चलते-चलते वो एक मशीन के पास रुकते हैं। पट्टे से एक वेफ़र उठाते हैं, रोशनी में घुमाकर देखते हैं। वही पुरानी आदत।"),
]
ROOM="Eyes on the thing or on each other, nobody looks at the camera. "
P={
120:("At a round stone village well in dry Gujarat two Indian women in faded cotton sarees, seen from the side, one pulls up a rope over the wooden pulley with both hands, an empty brass pot hangs at the rope, cracked ground, morning light.","She pulls the rope hand over hand, the empty brass pot comes up out of the well and swings, she looks into it and lowers her head. The camera rises slowly with the pot."),
121:("Dusk in an Indian village square of the 1970s: seen from behind, an old man in a white turban and dhoti walks along the dusty path, he carries a tall brass hookah in his right hand; ahead of him men sit round a small wood fire under a big neem tree.","He walks slowly toward the fire, his feet touch the dust, sparks and smoke rise, a man at the fire turns his head to him. The camera follows close behind him at walking pace."),
122:("Night, near view over the shoulder of a man in a brown shawl: four old Indian farmers in turbans sit round a small wood fire on low cots, warm fire light on their faces, one speaks with an open hand, the others look at him.","The speaking man moves his hand and shakes his head, the man beside him nods and looks into the flames, sparks rise. The camera glides slowly around the fire from left to right."),
123:("Morning on a dusty village road of the 1970s: an old Indian farmer in a white turban and white dhoti seen from behind at the right, an old small bus with bundles tied on its roof drives away from him down the road, long dust cloud.","The bus drives away and grows small in the dust, the old man lifts one hand slowly and lets it sink. The camera pulls slowly back behind him and the wide dry land is seen."),
124:(f"Evening before {CIN}: {Y}, seen close from behind, walks through a dense crowd of Indian men and women toward the lit entrance, strings of bulbs above, people turn to each other and talk.","He makes his way between the people toward the entrance, a man steps aside, others talk with each other. The camera follows close behind his shoulders through the crowd."),
125:(f"{CTR}: from the side, one young Indian man in a sky-blue shirt pours tea from a steaming kettle into small glasses, his brother in a checked shirt beside him counts coins in his palm, many customers' hands reach over the wooden counter from the right.","Tea runs from the kettle into a glass, steam rises, the brother drops coins into a box, hands take the glasses. The camera glides slowly sideways along the counter."),
126:(f"{YARD} by day: one young Indian man in a sky-blue shirt squats and sets red bricks for a small stove, his brother in a white checked shirt walks towards him from the left with a big black iron pan in both arms, an open jute sack of potatoes in the corner.","The brother walks up with the heavy pan, sets it down on the bricks, the squatting man looks up at him and holds the pan. The camera comes slowly nearer from the side."),
127:("Night in a small courtyard: through thick white steam, near side view, a young Indian man with a moustache in a sky-blue shirt stirs a big black iron pan with a long skimmer, wood fire below, sparks, his eyes on the pan.","He stirs in the bubbling oil, steam rolls over his face, sparks fly up from the wood. The camera moves slowly around the pan to the other side."),
128:("Near low side view of an old black bicycle ridden through a narrow old Indian lane, a white cloth bag full of small transparent snack bags hangs at each side of the rear wheel, the legs of the rider in brown trousers push the pedals, shops behind.","The wheel turns, the legs push the pedals, the bags swing, doors and shops go by behind. The camera travels beside the bicycle at the same speed."),
129:("Inside a small Indian snack factory of about 1990, seen over the shoulder of a man in a white checked shirt who steps through the open door: big round frying vats with steam, workers in white caps, a high heap of golden potato chips on a steel table.","He walks in, workers turn chips with big ladles, steam rises, one worker carries a tray past. The camera follows him through the door and the hall opens up."),
130:("Night, a family of Indian brothers in simple shirts at a wooden table with a lantern in the middle, seen over the shoulder of one of them; the brother opposite speaks with one hand on the table, the others look at him.","The brother opposite speaks quietly and lays his hand flat on the table, the listeners look at him, then they lower their eyes to the lantern. The camera glides slowly from one shoulder to the other."),
131:("In a modern bright snack factory an older Indian man with grey hair in a white checked shirt, seen from behind and a little from the side, bends over a moving belt of golden potato chips and holds one chip up against the light.","He holds the chip up, turns it slowly between two fingers and looks at it, the belt with chips runs on beside him. The camera comes slowly around his shoulder to the hand."),
}
if __name__=="__main__":
    if sys.argv[1]=="script": print("\n".join(f"[{k}] {t}" for _,k,t in D)); sys.exit()
    f="/home/user/Ai--assistant-/studio/lab/day/khoj.json"; d=json.load(open(f)); names=sys.argv[2:] or [f"c{k}" for k in P]+["bn6"]
    A=d["talks"][0]; base=A["how"][:A["how"].index("Quiet and close")] if "Quiet and close" in A["how"] else A["how"].split("#### TRANSCRIPT")[0]
    talk=dict(A,name="bn6",takes=2,how=base+"He stands inside the picture and shows a friend what he sees there, line by line: warm, near, every small thing visible, never listing. A clear pause between the lines.\n#### TRANSCRIPT\n",text="\n".join(t for _,_,t in D))
    d.update(pics={f"c{k}":["",v[0]] for k,v in P.items()},todo=names,seeds=[6121],tail=" "+ROOM+TAIL.strip(),wide=True,talks=[talk] if "bn6" in names else [],run="Balaji third part 6121")
    json.dump(d,open(f,"w"),ensure_ascii=False,indent=1); print(len(names),len(talk["text"]))
