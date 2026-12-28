"""Scene list of the gold film, written after looking at four frames of every shot (28 Dec). python sona_scenes.py f2.py -> scenes.json"""
import sys,json
s=open(sys.argv[1]).read(); d={}; exec(s.split("#==")[0],d); A=[];t=0
for f,a_,b,gap,*_ in d["SEG"]: t+=gap; A.append(t); t+=b-a_
d.update(A=A,TEND=t,E=lambda k:A[k]+d["SEG"][k][2]-d["SEG"][k][1]); x=s.split("#==")[1]; exec(x[:x.index("Y0=905")],d); T=[q[0] for q in d["SHOTS"]]+[d["D"]]
N="no people here"
L="""s1|open crates of gold before a plane at night, armed guards|guards stand with arms down or on the belt|guards shift, rain shines, camera nears
e1|three men with a crate in the plane, an officer watches|each man holds the crate with both hands|they carry the crate up and inward
rgold|rows of stamped gold bars|N|light wanders over the bars
e3|petrol pump, long queue of scooters and cars|riders hold the handlebars, one man counts at the left|riders roll slowly forward
s3|officer at his desk beside papers and an empty safe|right hand on the forehead, left hand on the table|he rubs his forehead, head sinks
s4|blue van with open bonnet, guards, taxis behind|every guard holds his gun with both hands|steam rises, heads turn, taxi lights shimmer
s5|guard with moustache beside the van|hands below the picture, rifle on the shoulder|he turns his eyes and head in worry
e2|golden bird on the palace window, river behind|N|the bird looks round, opens its wings and flies
s4|the van again, closer, one guard beside it|he holds the gun with both hands|he looks to the taxis, steam rises
rlamp|burning clay lamp among petals|N|the flame sways and grows
s6|river port of old India with sails and a market|far people, hands not to be seen|boats glide, the crowd walks
rriver|river and old ghats, years run back|N|water flows, the year runs to 1700
s7|spice market of 1700, merchants with scales|one hand holds the scale, others give and take spice|men trade, powder falls, crowd moves
s6|the river port once more, wider|far people, hands not to be seen|sails move, people walk
s8|hand lets fine muslin run through the fingers|one right hand with a ring holds the cloth|cloth slides and floats
s8|the same muslin nearer, ring to be seen|the same hand, five fingers|the hand turns, cloth slides
s36|sailing ship comes from the front, gulls|sailors far at the rail, hands not to be seen|ship rises on the waves, gulls fly
s9|porters with white bales on the quay, chest of silver coins|both hands of each man hold his bale|they walk step by step
s10|two white-haired traders bow before the nawab|first trader gives the red box, the nawab takes it with his hand|they bow and the box changes hands
rquill|quill writes on paper beside a candle|one hand holds the quill|the pen writes, the flame flickers
s11|red-coated line fires at Plassey, elephant and riders behind|every soldier holds his musket with both hands|muskets fire, smoke rolls
e4|clerk writes accounts, coin stacks, men with sacks behind|right hand writes with a quill, left hand holds the book|the hand writes, men stand and look on
s37|women pick cotton in a field|right hand picks, left arm holds the basket|she bends, picks, baskets sway
rgears|big old machine wheel|N|the wheel turns
s13|old weaver at his loom|right hand on the loom, left on the knee|he draws the beam, looks down, hand slows
e6|poor mud house, dim hearth, years run to 1943|N|smoke rises, the door swings slowly
s14|long queue with empty vessels before a closed store|arms down, vessels in the hands|people sway and step slowly
s14|the queue nearer|arms down, vessels in the hands|they step forward slowly
s15|two old hands with a little rice|two hands, a left and a right one, form a bowl|fingers close a little, grains move
s16|crowd at midnight before a lit dome, fireworks|hands raised, two men embrace, others clap|crowd cheers, fireworks burst
rfire|fireworks over a crowd|far heads only|rockets burst
s17|father walks on a road, son on his shoulders|father's arms swing, the boy holds the head|they walk toward us
rearth|the Earth from space|N|the globe turns
s18|farmer squats on cracked soil, thin cow behind|right hand touches the soil, left arm on the knee|he crumbles soil, then looks up
rdry|dead tree on dry ground, birds|N|birds circle, clouds drift
s19|grain ship, sacks on the crane, waiting men|men hold empty sacks or keep hands folded|the crane swings a sack, men shift
e8|leader in white cap speaks into a radio microphone, seen from behind|the reporter opposite writes with the right hand|he speaks, head moves, the pen writes
rchulha|clay hearth with burning wood|N|flames leap
s21|water is poured on the hearth pot, empty plates|one right hand tips the brass cup|water runs, smoke rises
s20|family round a radio by lamp light|hands in the laps|they lean to the radio, lamp flickers
e9|sack of seed at the harbour, scientist and workers|two hands let the seed run, others hold the sack|golden seed falls, they smile
rseed|dry soil, a hand with a tool puts seed in|one hand digs with a small hoe|soil is turned
rwheat|golden wheat ears|N|wind goes through the wheat
s24|men throw grain in the air before big heaps|each holds his shovel with both hands|grain flies in arcs
rwheat2|wide ripe wheat field|N|ears sway in the wind
rpalms|Kerala, palms and green field|N|clouds drift, leaves sway
s25|three young engineers over a small rocket in a church|all hands on the rocket and tools|they work, heads bend
s26|cyclist and helper bring the rocket nose|rider holds the handlebar, helper holds the cone with both hands|bicycle rolls toward us
s27|rocket rises over the beach, three fishermen look|arms down|rocket climbs, smoke swells, heads follow
s5|the guard of 1991 again, years run|hands below the picture|he looks worried at the van
rgold|the gold bars again|N|light wanders over them
s3|the officer lifts his face|right hand leaves the forehead and lies on the table|he looks up with resolve
rweld|welder in a dark hall|gloved hands lead the torch|sparks fly
s28|computer room, young men and women|hands on keyboards, one woman points|they type, laugh and talk
s29|white-bearded man beside the gold on a trolley|right hand on the bars, left arm down|he strokes the bars and smiles
rbars|shining gold bars, close|N|camera glides, light runs
s32|guard walks between shelves of gold|arms swing at his sides|he walks toward us
e13|space control room, women in sarees cheer|raised fists, clapping hands, two women embrace|they clap and embrace
rlunar|Moon ground with the Earth above|N|slow flight over the ground
s31|village cheers round a television|raised arms, all belong to a person|arms go up and down, children jump
s2|crate opens, gold in straw|one right hand lifts the lid|the lid rises, gold shines
s32|the guard nearer|arms at his sides|he steps toward us
rbars|gold bars once more|N|light runs along the edges
s33|girl reads by a small lamp at a mud house, city lights far|both hands hold the book|she reads, flame flickers
s34|the van drives away along the sea at sunrise|N|van drives off, waves roll
rflag|the flag of India over misty hills|N|the flag waves
s35|grandfather with a photo album, girl beside him|his right hand on the album, her hand under the chin|he points and speaks, she looks up
s35|the same two, nearer|his hand on the album, her hand at the chin|he looks at her, she turns to him""".split("\n")
S_=[q[2] for q in d["SHOTS"]]; assert len(L)==len(S_),(len(L),len(S_)); O=[]
for k,l in enumerate(L):
    c,a,h,m=l.split("|"); assert c==S_[k][1:],(k,c,S_[k]); O.append({"from":round(T[k],2),"to":round(T[k+1],2),"seen":a,"hands":N if h=="N" else h if len(h.split())>1 else h+" only","moves":m,"ok":c!="s9"})
json.dump(O,open("scenes.json","w"),ensure_ascii=False,indent=1); print(len(O),"scenes",round(T[-1],1),"s; shortest",round(min(b-a for a,b in zip(T,T[1:])),1),"longest",round(max(b-a for a,b in zip(T,T[1:])),1))
