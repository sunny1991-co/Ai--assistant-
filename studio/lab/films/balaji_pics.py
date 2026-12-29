"""Pictures of the Balaji film (सच समझो, 29 Dec 2026). The hero is an invented actor and only seen from behind, from the side in shade or by his hands: real people are living.
Writes them into studio/lab/day/khoj.json:  python balaji_pics.py SEED [names]"""
import json,sys
Y="a thin young Indian man of about twenty with short black hair, faded sky-blue half-sleeve shirt and brown trousers"      # 1974-76
M="a lean Indian man of about thirty with short black hair, cream half-sleeve shirt with thin brown checks and dark brown trousers"   # 1982-92
F="an old Indian farmer in a white turban, white kurta and dhoti"
CIN="an old single-screen Indian cinema of the 1970s"
CTR="the wooden snack counter of a 1970s Indian cinema lobby, pale green walls, one yellow bulb, round tin boxes on the counter"
YARD="the inner courtyard of a simple Indian house, brick floor, a small open shed with a tin roof on one side"
P={
1:f"Wide view from the last row over the dark backs of empty red seats of {CIN}: far in front {Y} kneels between the rows, seen from behind, and sews a torn seat under one hanging bulb; the big white screen is dark behind. Mystery, deep shadows.",
2:f"Very near from above: a torn dark red velvet cinema seat with a long open rip; a young brown right hand pulls a long shining steel needle with white thread through the edge of the rip, the left hand presses the cover flat. Exactly two hands, sky-blue sleeves at the edge.",
4:f"From behind over the shoulders of a crowd of six Indian cinema-goers of the 1970s, dark and out of focus on both sides, all look at {CTR}; between them one open round tin box on the counter is lit by the bulb.",
5:f"Drought in a Gujarat village in the 1970s: a thin farmer in white turban, seen from behind, leads one thin white bullock over cracked grey earth towards a few mud houses, hot white sky, dust.",
6:f"{F}, seen from behind, stands alone with a wooden stick at the edge of his dry field at sunset and looks over it, low warm light, long shadow.",
7:f"Very near: the wrinkled right hand of an old Indian farmer presses his inked thumb on an old yellow land paper on a wooden table, white kurta sleeve, an ink pad beside it, oil lamp light. No readable writing.",
8:f"Very near: one wrinkled old hand lays a small knotted red cloth bundle into the open empty palm of one smooth young hand, only these two hands in the picture, old sleeve white, young sleeve sky-blue, warm oil lamp light, dark mud wall behind.",
9:f"Mud house at night with one oil lamp on the floor: {F} from the side in half shadow holds out a small red cloth bundle; before him stand three young brothers with their backs to us, left in a white shirt, middle in a sky-blue shirt, right in a grey shirt.",
10:f"Very near: one brown hand of a farmer lets dry earth run through the fingers over a cracked field, low golden sun behind.",
11:f"Three young Indian brothers of the 1970s seen from behind, the one in the middle in a sky-blue shirt carries a tin trunk on his shoulder, walk into a busy street of an old Gujarati town, bicycles, old shop houses with wooden balconies, morning haze.",
12:f"Three young Indian men in long trousers, shirts and sandals, seen from behind, one in a sky-blue shirt, carry one big jute sack together into a small empty shop with blue wooden doors, more jute sacks stand at the wall, sun rays with dust.",
13:f"Small Indian farm supply shop of the 1970s, no people: an iron beam scale with two brass pans hangs in the middle in front and swings a little, closed plain jute sacks of fertiliser stand in rows behind, blue wooden doors, soft morning light.",
14:f"From behind over the shoulder of {Y}: he has opened a jute sack and looks into it, both hands hold the edges of the sack, grey powder inside, a dim shop.",
15:f"Very near from above: two cupped young brown palms side by side, full of dull grey stony powder with small stones, some falls through the fingers back into an open jute sack below, sky-blue sleeves, dim shop light.",
16:f"{Y}, seen from behind, closes the two blue wooden doors of a small empty shop at dusk in an old Indian street, both hands on the doors, three empty jute sacks lie folded on the step.",
17:f"{Y}, seen from behind, walks alone at blue dusk along a street of an old Gujarati town with a small cloth bag on his shoulder: small open shops with awnings, electric poles with many wires, parked bicycles, a hand cart, dusty road, warm bulbs go on.",
18:f"Front of {CIN} at blue dusk with warm bulbs in rows and big painted film picture boards without any letters, a crowd before the door; in front, near and from behind, a young man in a sky-blue shirt looks up at it.",
19:f"{Y}, seen from behind, stands on a small wooden ladder and smooths a big painted film poster of a hero and heroine, no letters, on an old street wall with a brush, glue bucket on the ladder, morning.",
20:f"{CTR}, seen from the side: the hands of a young man in a sky-blue shirt pass a small paper cone of snacks to the hand of a customer, faces out of the picture.",
21:f"Dark hall of {CIN}: {Y} stands at the side curtain in half shadow, seen from behind at the edge of the picture, and watches the rows of people whose faces are lit by the screen light.",
22:f"Seen from behind the counter, over a row of round tin boxes: ten hands of Indian customers of the 1970s stretch towards us over the wooden counter with coins and old notes, their faces behind blurred, one yellow bulb, pale green wall.",
23:f"Very near from above: a round open tin box, at the bottom only five thin curled uneven golden potato crisps, paper-thin slices, not biscuits, one brown hand reaches for them, wooden counter, yellow bulb light.",
24:f"Very near: the hand of an older Indian man in a white shirt gives an old iron key with a folded paper into the open hand of a young man in sky-blue sleeve, over a wooden counter.",
25:f"From behind {Y}, who stands with both hands on his own counter: before him {CTR} with a crowd of cinema-goers coming towards him, warm light.",
26:f"Very near: two brown hands hold open a small plain transparent bag that is half full of thin curled uneven golden potato crisps, paper-thin slices, not biscuits; exactly two hands, wooden counter, yellow light.",
27:f"{Y}, seen from behind, stands at the open door of {CIN} by day and looks along a long empty street, one hand on the door frame, waiting.",
28:f"An old round metal electric school bell with a small hammer and a red box, screwed high on the pale green wall of a 1970s Indian cinema lobby, near; below, out of focus, a double door with light behind it.",
29:f"{CIN} lobby at the interval: a dense crowd of Indian men and women of the 1970s walks fast out of the double door towards us, warm light, natural clothes, slightly out of focus.",
30:f"Very near: two brown hands with sky-blue sleeves turn an empty round tin box upside down over an old wooden counter, only a few crumbs fall; behind, blurred, waiting Indian men in light shirts and a woman in a saree of the 1970s before a pale green wall, yellow bulb.",
31:f"{Y}, seen from behind, sits alone at night on wide stone steps with an empty round tin box beside him, one street lamp, wet empty street before him, dark plain wall at the left. No signs.",
32:f"Wide night view: {CIN} dark and closed, only one small window with warm light, the small figure of a young man in sky-blue shirt walks away over the empty square, seen from behind.",
33:f"{YARD}, early 1980s, morning: {M}, seen from behind, and another man fix a sheet of tin on the roof of the small wooden shed, tools on the ground.",
35:f"{YARD} at night: {M}, seen from behind and from the side in shade, stands at a big black iron pan with hot oil on a wood fire and stirs with a long steel ladle, steam and orange fire light.",
36:f"Very near: one round flat steel ladle with holes lifts a heap of dark brown burnt thin potato crisps out of bubbling oil in a big wide black Indian iron pan, one brown hand on the handle, steam, wood fire light, night courtyard.",
37:f"Very near: one brown hand holds a single burnt potato wafer against the lamp, a steel plate with uneven, half raw wafers below.",
38:f"{M}, seen from behind with folded hands, stands before a small old Hindu stone temple with an orange flag and brass bell at dawn, the plain side wall of a cinema beside it. The shrine inside is dark, no statue seen.",
39:f"{M}, seen from behind, rides an old black bicycle through a narrow lane of an old Gujarati town, big transparent bags full of small packets of wafers tied at the back carrier, morning sun rays.",
40:f"A small Indian grocery of the 1980s: an elderly shopkeeper with glasses and white moustache behind his counter takes a small plain transparent packet of wafers from the hand of a man in a checked cream shirt, seen from behind over the shoulder, and looks at it doubtfully.",
41:f"{YARD} in the late 1980s, full of work: five Indian women in sarees and two men sit and stand and cut potatoes into big steel tubs, heaps of potatoes, wet wafers dry on cloths, seen from above at an angle.",
42:f"Very near: the right hand of an Indian man in a cream checked sleeve signs the bottom of a yellow printed bank form with a fountain pen, round rubber stamp, ink pad and thick old ledgers beside, wooden bank desk of the 1980s. The print is too small to read.",
43:f"A plain new factory hall of brick with an iron roof frame is being built on a bare field outside an Indian town, late 1980s, a few workers on bamboo scaffolding, {M} stands in front seen from behind, morning.",
44:f"{M}, seen from behind and small, stands at dusk before the closed iron gate of a new plain factory with one lit window, long shadow, heavy clouds.",
45:f"Clean Indian snack factory of the 1990s: a long steel conveyor belt full of thin curled uneven golden potato crisps, paper-thin slices, not biscuits runs from the back towards us, workers with white caps at the sides out of focus.",
46:f"Yard of a plain Indian factory in the 1990s, seen from behind {M} who stands in front at the edge of the picture: before him a black car has stopped at the open gate and three men in dark suits get out and walk towards him, small and out of focus.",
47:f"Seen from behind two Indian men in simple checked shirts who sit at a long polished wooden table: opposite them three men in dark suits out of focus against the bright window, on the table in the middle one thick contract and a fountain pen. Serious silence.",
48:f"Evening in a simple Indian family room of the 1990s: four men and two women of one family sit round a low table with one lamp, seen from behind and from the side, faces in shade, a thick paper lies on the table, nobody speaks.",
49:f"{YARD} at night, empty: a big old black iron frying pan leans on the wall of the small tin-roof shed in moonlight, one warm lamp.",
50:f"Very near from the side: exactly one brown hand with a simple cream checked sleeve pushes a thick contract with a fountain pen lying on it away over a polished table, the other side of the table with a dark suit out of focus.",
51:f"A long row of plain white and yellow Indian lorries without any letters leaves the gate of a very big modern factory at sunrise, seen from above at an angle.",
52:f"Shift change at a modern Indian factory: many women and men workers in blue uniforms with lunch boxes walk out of the gate towards us in golden evening light, happy and tired, natural faces.",
53:f"Warm small Indian kitchen in the evening: a mother in a green saree puts a round flat bread on the gas stove, her two children sit at the side with school books and look at her, seen from the door.",
54:f"Modern glass office high above an Indian city at sunset: two men in suits seen from behind stand at the window, a paper and a pen lie on the table in front.",
55:f"The old wooden cinema counter in darkness, one yellow bulb above, on it a single empty round tin box with open lid, dust in the light, no people.",
56:f"The same old wooden cinema counter in darkness under one yellow bulb, on it one round tin box heaped full of thin curled uneven golden potato crisps, paper-thin slices, not biscuits, dust in the light, no people.",
57:f"{F}, the turban wound loosely of white cloth, seen from behind, lays his right hand on the shoulder of {Y}, also seen from behind; both look over a dry field at sunrise, warm light.",
58:f"Lobby of a modern Indian cinema today: seen from behind a line of people waiting at a bright snack counter, a young Indian man in black cap and apron works behind it, soft lights, no letters.",
59:f"A young Indian woman in a black cap and apron behind the bright snack counter of a modern cinema holds out a paper box of popcorn with both hands and smiles kindly, soft lights behind, no letters.",
}
TAIL=" Photograph from a feature film, 35 mm, natural true colours, soft grain, real skin, correct hands with five fingers, nothing written anywhere, no letters, no logo, no watermark. Wide picture."
if __name__=="__main__":
    f="/home/user/Ai--assistant-/studio/lab/day/khoj.json"; d=json.load(open(f)); names=sys.argv[2:] or [f"c{k}" for k in P]
    d.update(pics={f"c{k}":["",v[0].upper()+v[1:]] for k,v in P.items()},todo=names,seeds=[int(sys.argv[1])],tail=TAIL,wide=True,run=f"Balaji pictures {sys.argv[1]}"); json.dump(d,open(f,"w"),ensure_ascii=False,indent=1); print(len(names))
