"""Test only: pictures by FLUX.2 klein 4B (Apache-2.0) on the free Kaggle GPU, a way that has no daily picture count.
python studio/lab/pics/pics.py STUDIO_OF_MAIN OUT"""
import ast, base64, json, os, re, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import gpu_clip
here, out = Path(__file__).resolve().parent, Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
src = (here.parent / "kumbh.py").read_text(encoding="utf-8"); got = {}
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and node.targets[0].id in ("LOOK", "PICS"):
        got[node.targets[0].id] = ast.literal_eval(node.value)
FILM = " High-end 3D animated feature film still, soft cinematic light with depth, rich detail, vertical composition, faces in the upper half, calm lower third. No text, no letters, no logos."
HUT = " The place is a cosy mud-walled kitchen in ancient India with brass pots, a clay stove and morning sun through a small window."
H = "the baby monkey god on the left of image 1 (same face, fur, golden crown, red dhoti)"
A = "the mother on the right of image 1 (same face, same red and gold saree)"
L = "Indian boondi laddoo sweet, a golden-orange ball the size of a small fist, pressed together from hundreds of tiny shiny gram-flour pearls, bumpy, with pistachio slivers"
PH = " Photorealistic cinematic film still, vertical composition, Indian setting, dramatic warm light, rich colour, face and main subject in the upper half, calm dark lower third, no text, no letters, no watermark."
M = "an Indian man about thirty five with a moustache and a mustard yellow kurta"
W = "his wife about thirty in a teal green saree with a red bindi"
HAAR = " Edit image 1: put on the little monkey god (the one with the golden crown) a thick fresh garland of orange marigold flowers that hangs from his neck over his bare chest down to his belly, and a wide golden necklace with a red ruby above it. "
KEEP = " Everything else stays exactly as in image 1: same face, same eyes, same crown, same pose and hands, same other persons and animals, same laddoos, same background, same light. Only he wears the garland. High-end 3D animated feature film still, no text."
JOBS = [("haar-2", ["l2"], HAAR + "His cheeks stay full and the yellow laddoo crumbs stay around his mouth." + KEEP), ("haar-3", ["l3"], HAAR + "He is the small one on the left; the mother does not change." + KEEP),
        ("haar-4", ["l4"], HAAR + KEEP), ("haar-6", ["l6"], HAAR + "He is the big one on the left; the small monkeys wear nothing." + KEEP),
        ("haar-7", ["l7"], HAAR + "His hands with the round orange laddoo are in front of the garland." + KEEP), ("haar-8", ["l8"], HAAR + "The mother hugs him, so only a part of the garland is seen at his neck and shoulder." + KEEP),
        ("haar-7b", ["l7"], HAAR + "His hands with the round orange laddoo are in front of the garland." + KEEP), ("haar-2b", ["l2"], HAAR + "His cheeks stay full and the yellow laddoo crumbs stay around his mouth." + KEEP)]
K3 = " High-end 3D animated feature film still, detailed skin and cloth, dramatic cinematic light, vertical composition, faces in the upper half, calm lower third. Dignified and divine, never a caricature. No text, no letters, no logo."
SH = "Lord Shiva from image 1 (same face, blue skin, long black hair with top knot and crescent moon, three white lines and red mark on the forehead, serpent around the neck, rudraksha beads, leopard cloth)"
PA = "Goddess Parvati, a graceful Indian goddess about thirty, fair golden skin, golden crown, red bindi, long black hair, emerald green and gold silk saree, gold jewellery"
JOBS = [("parvati", [], f"Portrait to the knees: {PA}, calm and strong, on snowy mount Kailash in morning light, looks into the camera." + K3),
        ("k1", ["shiv"], f"Close shot: {SH} stands in terrible anger on snowy mount Kailash, eyes wide open and blazing, brows drawn together, the red mark on his forehead glows like fire, hair flies in the storm, dark thunder clouds and lightning behind him. His hands are empty." + K3),
        ("k2", [], "Nandi, a big gentle white bull with golden horn rings, a bell and a red and gold cloth on his back, peeks frightened from behind a snowy rock on mount Kailash, wide worried eyes, ears down, stormy blue light with lightning far away." + K3),
        ("k3", ["parvati"], f"The goddess from image 1 (same face, golden crown, emerald green saree) steps forward out of a snowy cave door on mount Kailash, one hand raised: stop; stern raised eyebrow, not afraid at all; storm wind moves her saree, warm light behind her, dark clouds above." + K3),
        ("k4", ["shiv", "parvati"], f"Face to face in profile on snowy mount Kailash: on the left {SH}, furious, leaning forward; on the right the goddess from image 2 (same face, golden crown, emerald green saree), calm, arms folded, looks straight into his eyes. Lightning in the dark sky between them." + K3),
        ("k5", ["ganesh"], "The little elephant-headed god from image 1 (same face, golden crown, yellow and maroon clothes, one trunk, two arms) sits in the snow on mount Kailash; next to him a tall iron trident stands stuck in the snow, a red shawl hangs over the trident like a small tent, and under this tent a tiny shivering brown mouse is wrapped in a warm cloth. The little god bends lovingly over the mouse and shelters it with his hand. Soft snowfall, small warm glow under the shawl." + K3),
        ("k6", ["shiv", "ganesh"], f"{SH} kneels in the snow in front of the little elephant-headed god from image 2 (same face, golden crown, yellow and maroon clothes); all his anger is gone, soft loving smile, wet eyes, he lays his hand tenderly on the little one's head. The clouds open, a first golden ray falls on them, snow glitters." + K3),
        ("k7", ["shiv", "ganesh", "parvati"], f"Family on snowy mount Kailash at golden sunrise: {SH} carries the little elephant-headed god from image 2 on his arm, beside them the goddess from image 3 (golden crown, emerald green saree) leans on his shoulder and smiles; a tiny brown mouse in a red shawl sits on the little god's shoulder; the white bull Nandi looks happily over a rock behind them." + K3)]
B3 = " High-end 3D medical animation still, photoreal materials, soft studio light, vertical composition, main subject in the middle, dark calm background. Clean and beautiful, no blood, no gore. No text, no letters, no labels, no arrows."
JOINT = "Cutaway view inside one human finger joint: exactly two smooth ivory-white finger bone ends, one above and one below, each covered with pale blue glossy cartilage, facing each other with a gap between them; the gap is filled with clear shining honey-like fluid held in a thin translucent pink capsule on both sides"
JOBS += [("b1", [], "Extreme close-up of two adult Indian hands cracking a knuckle: one hand pulls and bends the finger of the other hand, natural correct five-fingered hands, deep blue dark background, warm rim light, small light ring at the joint." + B3),
         ("b2", [], "One adult human hand seen upright from the back, skin turned to translucent glowing glass so that all the white hand bones and finger joints are clearly visible inside, correct anatomy with five fingers, the middle joint of the index finger glows orange, deep blue black background." + B3),
         ("b3", [], JOINT + "." + B3),
         ("b4", ["b3"], "The same finger joint as in image 1, same camera, same bones and capsule, but the two bones are pulled a little further apart and in the clear fluid between them one large round shining silvery gas bubble has just formed, with a bright burst of light around it and a few tiny bubbles." + B3),
         ("b5", [], "A modern white MRI scanner in a dim blue hospital room; a person's hand and forearm rest on the table inside the bright round opening; in front, seen from behind, a scientist in a white coat looks at a monitor that shows a plain grey scan image of a hand." + B3)]
G3 = " High-end 3D animated feature film still, big expressive eyes, soft fur and cloth, warm cinematic light, vertical composition, whole faces visible in the upper half, calm lower third. Sweet, innocent, respectful, like two little siblings playing. Exactly two children, fully and warmly dressed. No text, no letters."
KA = "little toddler Lord Krishna (about three years old, soft blue skin, round cheeks, curly black hair, golden crown with one peacock feather, long yellow silk winter kurta, small pearl necklace, tilak on the forehead)"
RA = "little toddler Radha (about three years old, fair skin, round cheeks, two black braids with flowers, small golden maang tikka, long-sleeved pink and red lehenga with a warm shawl collar)"
JOBS += [("g1", [], f"Winter dawn with light fog in a Vrindavan courtyard, clay lamps, tulsi pot: {RA} holds one end of a big thick red quilt with golden stars, {KA} on the other side pulls at the other end with all his strength, both lean back, tug of war, he grins mischievously, she looks shocked." + G3),
         ("g2", ["g1"], "The same two children as in image 1, same clothes, same courtyard: little Krishna runs away towards the camera laughing with the whole red quilt over his shoulders like a cape, far behind him little Radha stands without the quilt and stretches out her hand." + G3),
         ("g3", ["g1"], "The same two children as in image 1, same clothes, same courtyard: close shot, little Radha sits on a low step, arms folded, cheeks puffed up, sulking and shivering, turned away; behind her little Krishna peeks out from behind a pillar with the red quilt in his arms and a guilty look." + G3),
         ("g4", ["g1"], "The same two children as in image 1, same clothes, same courtyard: both sit side by side on the step wrapped together in the big red quilt, only their faces and hands look out; little Krishna offers her a small clay pot of white butter, little Radha smiles happily, golden first sunlight, a small white calf looks on behind them." + G3)]
C3 = " High-end 3D animated feature film still, big expressive eyes, glossy soft materials, colourful cinematic light, vertical composition, the whole face large and clear in the upper half, calm lower third. Exactly one face per character. No text, no letters."
DI = "a cute cartoon brain character: round soft pink brain as head and body in one, two big eyes, thick dark eyebrows, a wide clearly visible closed mouth with dark lip line, small arms and legs, tiny captain's cap"
UN = "a cute cartoon finger character: one upright human index finger with a fingernail at the top like a helmet, two big eyes and a wide clearly visible closed smiling mouth with dark lip line on the front, small arms and legs, tiny red scarf"
JOBS = [("c1", [], f"Close shot from the front: {DI}, startled, eyebrows raised, eyes wide open, both hands on a glowing control desk inside a round futuristic control room in the head, warm lights." + C3),
        ("c2", [], f"Close shot from the front: {UN}, proud and cheeky, one arm on the hip, the other hand points at himself, blue-purple glowing background inside the body." + C3),
        ("c3", ["c1"], "The same brain character from image 1, same cap, same control room, close shot from the front, now leaning forward with folded arms, one eyebrow up, sceptical closed-mouth smile." + C3),
        ("c4", ["c1", "c2"], "The brain character from image 1 on the left and the finger character from image 2 on the right stand side by side in the control room, both seen from the front to the knees, look at each other, closed mouths, friendly rivalry." + C3)]
JOBS = [("k1", ["shiv"], f"Close shot, head and shoulders, seen from the front: {SH}, majestic righteous anger: brows drawn together, burning intense human eyes looking straight ahead, lips firmly closed, the red mark on his forehead glows softly, long hair flies in the storm wind, dark thunder clouds and one lightning behind him. Noble, divine, beautiful, not a monster, no teeth, no glowing eyes." + K3),
        ("k3", ["parv"], "Close shot, head and shoulders, seen from the front: the goddess from image 1 (same face, same golden crown, emerald green saree) on snowy mount Kailash in the storm wind, one eyebrow raised, calm, strict and unafraid, lips closed with the hint of a smile, warm light on her face, dark clouds behind." + K3),
        ("k5", ["ganesh"], "The little elephant-headed god from image 1 (same face, golden crown, yellow and maroon clothes, one trunk, two arms) sits in the snow on mount Kailash. Next to him Lord Shiva's trishul, a trident with exactly three prongs (one long straight prong in the middle, one curved prong on each side), stands stuck in the snow; a red shawl hangs from it like a small tent, and under this tent a tiny shivering brown mouse is wrapped in a warm cloth. The little god bends lovingly over the mouse. Soft snowfall, small warm glow under the shawl." + K3)]
JOBS += [("k4", ["shiv", "parv"], f"Close shot from the side, two heads and shoulders in profile facing each other on snowy mount Kailash: on the left {SH}, stern, brows drawn together, lips firmly closed, noble and divine, no teeth; on the right the goddess from image 2 (same face, golden crown, emerald green saree) looks calmly and boldly into his eyes, lips closed, slight smile. Storm clouds and one lightning between them." + K3),
         ("g2", ["kan", "rad"], "Winter dawn with light fog in an old Vrindavan courtyard with clay lamps and flower pots. In front, big and seen from the front: the little blue-skinned boy from image 1 (short curly black hair without any braid, golden crown with one peacock feather, yellow kurta) runs towards the camera laughing, a thick red quilt with golden stars lies over his shoulders like a cape. Far behind him the little girl from image 2 (two braids, pink lehenga) stretches out her hands. Exactly two children." + G3),
         ("g3", ["kan", "rad"], "Winter dawn in an old Vrindavan courtyard, close shot: on the left the little girl from image 2 (two braids, golden crown, plain pink lehenga without stars) sits on a low stone step, arms folded, cheeks puffed up, sulking. She has no quilt. On the right, behind a stone pillar, the little blue-skinned boy from image 1 (short curly black hair, golden crown with one peacock feather, yellow kurta) peeks out guiltily and hugs the only quilt, a thick red one with golden stars. Exactly two children, exactly one quilt." + G3)]
HA = "a cute cartoon hand character like a white-gloved mascot: one big open human hand in a soft orange glove, seen from the palm side, exactly five fingers spread upwards (four fingers and one thumb) like a funny hairdo, a friendly face in the middle of the palm with two big eyes, thick eyebrows and a wide clearly visible closed smiling mouth with dark lip line, a blue wristband with a small collar at the bottom"
JOBS_HAND = [("c2", [], f"Close shot from the front: {HA}, proud and cheeky, one eyebrow up. Blue-purple glowing background." + C3),
        ("c4", ["brain", "c2"], "Two friends side by side behind a glowing control desk in a round futuristic control room, seen from the chest up: on the left the pink brain character with the captain's cap from image 1, on the right the orange hand character with the face on the palm and five fingers from image 2. They look at each other, closed mouths, friendly rivalry." + C3)]
JOBS = JOBS_HAND
# 25 Dec, the owner: "characters are not good, make them sweeter". Three looks of the same two children, and the family, to choose from.
SWEET = " Both have very big round sparkling dark eyes with bright highlights, long soft lashes, relaxed happy eyebrows, chubby rosy cheeks, tiny nose, sweet open smile, small round body, rich jewellery. Close shot, the two faces fill the upper half of the picture. Warm golden morning light, vivid saturated colours, marigold garlands, soft blurred temple courtyard full of flowers behind. Each child has two arms and two hands with five fingers. Dignified and divine, vertical composition, calm lower quarter. No text, no letters, no logo."
KS = "baby Lord Krishna, soft sky-blue skin, curly black hair, small ornate golden crown with one big peacock feather, yellow silk clothes, pearl and gold necklaces, tilak on the forehead"
RS = "baby Radha, fair glowing skin, black hair in two braids with white flowers, golden maang tikka and small crown, pink and gold embroidered lehenga"
FAM = " Faces soft, young, beautiful and kind with gentle smiles and large calm eyes, glowing skin, vivid colours, golden light, flowers and snowy Kailash behind, rich detail, close shot, faces in the upper half. Dignified and divine, vertical composition. No text, no letters, no logo."
JOBS = [("s1", [], f"Adorable 3D animated feature film still: {KS} and {RS} sit cheek to cheek wrapped in one thick red quilt with golden stars and laugh." + SWEET),
        ("s2", [], f"Beautiful hand-made devotional idols come to life, smooth polished porcelain and marble skin, real silk and zari clothes, real jewels: {KS} and {RS} side by side under one red velvet quilt with golden border, smiling at each other." + SWEET),
        ("s3", [], f"Luminous soft Indian devotional digital painting, silky smooth shading, delicate faces: {KS} and {RS} together under one red quilt with golden stars, he smiles mischievously, she giggles." + SWEET),
        ("s4", [], f"Adorable 3D animated feature film still: {KS}, alone, peeks out of a thick red quilt with golden stars, cheeky happy smile, looks straight into the camera." + SWEET.replace("Both have", "He has").replace("the two faces fill", "his face fills").replace("Each child has", "He has")),
        ("s5", [], "Luminous Indian devotional art, half painting half 3D film: Lord Shiva (light blue skin, long black hair with top knot and one crescent moon, three white lines on the forehead, serpent around the neck, rudraksha beads) and Goddess Parvati (golden crown, red bindi, red and gold silk saree) hold little baby Ganesha (elephant head, small golden crown, big happy eyes) between them." + FAM),
        ("s6", [], "Adorable 3D animated feature film still: little baby Ganesha with elephant head, big sparkling eyes, small golden crown, yellow dhoti, covers a tiny cute mouse with a small red blanket and smiles lovingly." + FAM)]
# The most seen ones (6 to 32 lakh views): temple idols come to life, faces close, very big feelings. Ours: Kanha of dark blue stone, Radha of white marble and gold.
KM = "baby Krishna as a living temple idol of smooth polished deep-blue stone with a soft shine, chubby cheeks, huge painted eyes with long lashes, white and red tilak, curly black hair, ruby and gold crown with a tall peacock feather, strings of real pearls, yellow silk dhoti with blue border"
RM = "baby Radha as a living temple idol of smooth polished creamy white marble with rosy cheeks and fine gold ornament lines, huge painted eyes with long lashes, red bindi, black hair, ruby and gold crown, red silk veil and red lehenga with heavy gold embroidery, strings of real pearls"
MU = " Photorealistic macro photo of real hand-made devotional idols that are alive, very strong clear feeling in the faces, faces large and close in the upper half, warm lamps and rich blurred old haveli behind, vivid colours, shallow depth of field. Each child has exactly two arms and two hands with five fingers. Sweet, funny and respectful, vertical composition. No text, no letters, no logo, no watermark."
JOBS = [("m1", [], f"On the left {KM}, sits snugly wrapped up to the chin in one thick red quilt with golden stars, very cheeky side glance and naughty smile. On the right {RM}, without quilt, cries loudly with open mouth and big shiny tears, shivers." + MU),
        ("m2", [], f"Tug of war: on the left {RM}, on the right {KM}; both pull at one thick red quilt with golden stars between them, he laughs with wide open mouth and closed eyes, she is angry with puffed cheeks." + MU),
        ("m3", [], f"{KM} and {RM} cheek to cheek under one thick red quilt with golden stars, both laugh happily with open mouths, one small clay bowl of white butter in front." + MU),
        ("m4", [], f"Close portrait, only one child: {KM}, a thick red quilt with golden stars around him like a hood, looks straight into the camera with a naughty smile, white butter around his mouth." + MU),
        ("m5", [], f"Close portrait, only one child: {RM}, arms crossed, puffed cheeks, sulking and looking away, one shiny tear on the cheek, very sweet." + MU)]
# The stone Kanha was too dark and doll-like; the feelings were right. So: the children of s1 with those feelings.
K1 = "the blue baby Krishna of image 1 (same sweet face, sky-blue skin, curly hair, golden crown with peacock feather, yellow silk clothes, pearls)"
R1 = "the baby Radha of image 1 (same sweet face, fair skin, two braids with white flowers, golden maang tikka, pink and gold clothes)"
Q = "one thick red quilt with golden stars"
S1 = " Same 3D animated feature film look as image 1. Very strong, clear, funny feelings in the faces, huge sparkling eyes, chubby rosy cheeks. Faces large and close in the upper half. Cold blue misty winter dawn outside and warm orange lamps, marigold garlands, blurred old courtyard, vivid rich colours. Exactly two children, each with two arms and two hands with five fingers. Sweet and respectful, vertical composition, calm lower quarter. No text, no letters, no logo."
JOBS = [("q1", ["s1"], f"New scene. On the left {K1} sits wrapped up to the chin in {Q}, naughty side glance, cheeky closed-mouth smile. On the right {R1}, without any quilt, cries loudly with wide open mouth, eyebrows up, big shiny cartoon tears, shivers with cold." + S1),
        ("q2", ["s1"], f"New scene. Tug of war with {Q}: on the left {R1} pulls with puffed cheeks and angry eyebrows; on the right {K1} pulls the other end and laughs with wide open mouth. The quilt is stretched between their hands." + S1),
        ("q3", ["s1"], f"New scene, seen from the front. {K1} runs towards the camera in the courtyard, {Q} flies behind him like a cape, he laughs with wide open mouth. Behind him {R1} runs after him with stretched arms, mouth open, funny and angry." + S1),
        ("q4", ["s1"], f"New scene. In front on the right {R1} sits with crossed arms and puffed cheeks, sulks, turned away, one shiny tear. Behind her on the left {K1} peeks guiltily with big puppy eyes and offers her {Q} with both hands." + S1),
        ("q5", ["s1"], f"New scene. {K1} and {R1} sit cheek to cheek, both wrapped together to the chin in {Q}, eyes closed with joy, laugh with wide open mouths." + S1),
        ("f5", ["s5"], "Edit image 1: on the forehead of the blue Lord Shiva remove the vertical line and paint three horizontal parallel white ash lines across the forehead (tripund) with a small vertical third eye in the middle, no red dot; no earring change. On the forehead of the goddess only one round red bindi, no lines. Everything else stays exactly as in image 1. No text.")]
# One portrait for each character, after real pictures (brass Laddu Gopal of a temple, Radha-Krishna of Vrindavan, Ravi Varma's family of Shiva). The owner approves these first.
PO = " Portrait of one character alone, seen from the front, head to waist, face large in the upper half, looks into the camera with a sweet gentle smile, huge sparkling kind eyes, lovely chubby face, rich traditional temple jewellery, vivid colours, golden light, marigold garlands, blurred temple behind. Exactly two arms, two hands with five fingers. Adorable 3D animated feature film look with fine real cloth and jewels. Divine and dignified, vertical composition. No text, no letters, no logo."
GO = PO.replace("Adorable 3D animated feature film look with fine real cloth and jewels.", "Photorealistic picture of a real hand-made idol of polished warm golden brass that is alive, real silk clothes, real pearls.")
JOBS = [("p1", ["s4"], "The blue child Lord Krishna of image 1 (same face), sky-blue skin, one tall peacock feather in the golden crown, curly black hair, U-shaped yellow sandal tilak, pearls, yellow silk clothes, holds a small wooden flute." + PO),
        ("p2", ["s1"], "Only the girl, baby Radha of image 1 (same face), fair glowing skin, two braids with white flowers, golden crown and maang tikka, round red bindi, red and pink lehenga with golden zari, a thin red veil on the hair, a lotus flower in the hand. No boy in the picture." + PO),
        ("p3", [], "Laddu Gopal, baby Krishna, golden shining skin of brass, chubby cheeks, huge painted eyes with long black lashes, red lips, U-shaped tilak, big ornate crown with a tall peacock feather, curly black hair, strings of pearls, yellow and red silk clothes with zari." + GO),
        ("p4", [], "Baby Radha, golden shining skin of brass, chubby cheeks, huge painted eyes with long black lashes, red lips, round red bindi, ornate crown, nose ring, red silk veil and red lehenga with heavy zari, strings of pearls." + GO),
        ("p5", ["shiv"], "Lord Shiva of image 1, but young, beautiful, calm and smiling with large kind eyes, light blue skin, three horizontal white ash lines on the forehead with a small vertical third eye in the middle, matted hair in a top knot with a crescent moon, one cobra around the neck, rudraksha beads, tiger skin." + PO),
        ("p6", ["parv"], "The goddess Parvati of image 1, young and beautiful, large kind eyes, soft motherly smile, golden crown, one round red bindi, long black hair, red silk saree with golden border, gold jewellery and marigold garland." + PO),
        ("p7", ["s6"], "The baby Ganesha of image 1 with big warm brown eyes, elephant head, trunk curled to one side, on the right side of the picture one small white tusk, on the left side of the picture only a short broken stump, three horizontal white lines and a red tilak on the forehead, golden crown, red dhoti and yellow shawl, holds a modak sweet; a tiny cute brown mouse sits beside him." + PO),
        ("p8", [], "Little child Hanuman, the monkey god: soft light brown fur, round monkey face with peach muzzle, rosy cheeks, small golden crown, white and red tilak, golden necklace, red dhoti, one small golden mace on the shoulder, hands otherwise free." + PO)]
KERNEL = r'''
import base64, gc, io, json, pathlib, subprocess, sys, time, traceback
out = pathlib.Path("/kaggle/working"); report = {"clips": {}}; t0 = time.time()
try:
    import urllib.request       # an account without a verified phone has no internet and no GPU: say so at once, then the common one is tried
    try: urllib.request.urlopen("https://huggingface.co/api/models?limit=1", timeout=20).read()
    except Exception as exc: raise RuntimeError("Could not resolve host: no internet in this notebook: " + repr(exc)[:150])
    for pkgs in (["diffusers>=0.37", "transformers>=4.56", "accelerate", "safetensors"],):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", *pkgs], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("pip: " + r.stderr[-600:])
    import torch
    from PIL import Image
    from diffusers import Flux2KleinPipeline
    import torch.nn.functional as F
    sdpa = F.scaled_dot_product_attention       # a T4 has no saving attention for bfloat16: float16 has (24 Dec: every edit of a picture was lost to this)
    def light(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, **kw):
        q, k, v = query, key, value
        if q.dtype != torch.bfloat16 or q.shape[-2] < 1500: return sdpa(q, k, v, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal, **kw)
        m = attn_mask.half() if attn_mask is not None and attn_mask.dtype == torch.bfloat16 else attn_mask
        return sdpa(q.contiguous().half(), k.contiguous().half(), v.contiguous().half(), attn_mask=m, dropout_p=dropout_p, is_causal=is_causal, **kw).to(torch.bfloat16)
    F.scaled_dot_product_attention = light
    report["gpu"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    pipe = Flux2KleinPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16)
    pipe.vae.enable_tiling(); pipe.vae.enable_slicing(); pipe.enable_model_cpu_offload(); report["load_seconds"] = round(time.time() - t0)
    have = {k: Image.open(io.BytesIO(base64.b64decode(v))).convert("RGB") for k, v in REFS.items()}
    for n, (name, refs, prompt) in enumerate(JOBS):
        t1 = time.time()
        try:
            kw = {"image": [have[r] for r in refs]} if refs else {}
            try: big = pipe(prompt=prompt, height=(768 if name[:4] == 'wide' else 1024 if name[:4] == 'logo' else 1344), width=(1344 if name[:4] == 'wide' else 1024 if name[:4] == 'logo' else 768), num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator('cpu').manual_seed(SEED + n), **kw).images[0]
            except torch.cuda.OutOfMemoryError: pipe.maybe_free_model_hooks(); gc.collect(); torch.cuda.empty_cache(); big = None
            im = big or pipe(prompt=prompt, height=(576 if name[:4] == 'wide' else 768 if name[:4] == 'logo' else 1024), width=(1024 if name[:4] == 'wide' else 768 if name[:4] == 'logo' else 576), num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(SEED + n), **kw).images[0]
            have[name] = im; im.save(out / (name + ".jpg"), quality=94); report["clips"][name] = {"ok": True, "seconds": round(time.time() - t1)}
        except Exception as exc:
            pipe.maybe_free_model_hooks(); report["clips"][name] = {"ok": False, "error": (type(exc).__name__ + ": " + str(exc))[:300]}; gc.collect(); torch.cuda.empty_cache()
        (out / "report.json").write_text(json.dumps(report))
    report["ok"] = True
except Exception as exc:
    report.update(ok=False, error=(type(exc).__name__ + ": " + str(exc))[:800], trace=traceback.format_exc()[-2500:])
report["total_seconds"] = round(time.time() - t0); (out / "report.json").write_text(json.dumps(report, indent=1)); print(json.dumps(report)[:3000])
'''
refs = {k: base64.b64encode(p.read_bytes()).decode() for k, p in (("shiv", here.parent / "krodh/shiv.webp"), ("ganesh", here.parent / "krodh/ganesh.webp"), ("parv", here.parent / "krodh/parvati.webp"), ("brain", here.parent / "dimaag/brain.webp"), ("kan", here.parent / "kanha/kanha.webp"), ("rad", here.parent / "kanha/radha.webp"), ("anjana", here / "anjana.jpg"), ("both", here / "both.jpg"), *((f"l{k}", here / f"l-{k}.webp") for k in (2, 3, 4, 6, 7, 8)))}
refs.update({f"s{k}": base64.b64encode((here.parent / f"sweet/s{k}.webp").read_bytes()).decode() for k in range(1, 7)})
refs = {k: v for k, v in refs.items() if any(k in r for _, r, _ in JOBS)}   # Kaggle takes at most 1 MB of source
assert len(repr(refs)) < 950000, len(repr(refs))
rep = gpu_clip.run([(n, b"", p) for n, _, p in JOBS], f"sanatan-pics-{os.environ['GITHUB_RUN_ID']}", out / "k", time.monotonic() + 3300,
                   source=f"JOBS = {JOBS!r}\nREFS = {refs!r}\nSEED = 801\n" + KERNEL, what="pictures")
print("HEARD", json.dumps(rep)[:3500], flush=True)
if not list((out / "k").glob("*.jpg")):
    sys.exit(1)
