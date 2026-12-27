"""The quilt film as real motion (owner, 25 Dec: "cinematic, like the lift video, the person really moves"): start picture and what happens in three seconds."""
import base64
from pathlib import Path
here = Path(__file__).resolve().parent
TAIL = " High-end 3D animated feature film, smooth natural full body acting, cinematic shallow depth of field, soft winter morning light, gentle slow camera push in. The faces, the clothes and the crown stay the same."
SAY = {"3": "The little blue boy Krishna wrapped in the red quilt jumps up laughing and runs away to the left, the red quilt flaps behind him, the little girl in the pink saree shouts and runs after him with stretched arms and grabs for the quilt. She is not crying, her cheeks are dry, no tears.",
       "1a": "The annoyed little girl in the pink saree complains loudly to the little blue boy, her mouth moves as she speaks, she turns to him and pulls at his red quilt with both hands; he hugs the quilt tighter, giggles and leans away from her. She is annoyed, not crying, her cheeks are dry, no tears.",
       "2": "The little girl in pink and the little blue boy pull the red quilt hard to and fro like tug of war, both lean far back with their whole bodies, the girl speaks angrily, the boy laughs, the quilt swings.",
       "4b": "The little girl in the pink saree pouts with a hurt face, looks down, then lifts both hands, covers her eyes and begins to sob softly, her shoulders shake; then she lowers her hands and speaks with moving lips.",
       "4c": "The little blue boy speaks gently, his lips move, his sad face changes into a warm smile, he lifts one side of the red quilt with his arm and offers it to the girl beside him.",
       "5": "The little blue boy and the little girl in pink sit close together under the red quilt, laugh heartily with shaking shoulders, she leans her head on his shoulder, golden sunlight flickers. Happy dry faces, no tears.",
       "6": "The little blue boy wrapped in the red quilt looks at the viewer, winks, whispers a secret with moving lips, then grins cheekily and pulls the quilt tighter around himself.",
       "1b": "The little blue boy wrapped in the red quilt speaks cheekily, his lips move, he shrugs his shoulders innocently, tilts his head and giggles.",
       "4a": "The little girl in pink looks down sadly and rubs her eyes with one hand. The little blue boy turns his head to her with worried eyes, speaks softly, reaches out his hand and gently touches her arm."}
TT = " Highly detailed devotional animated feature film, the same painted style, smooth natural full body acting, cinematic, one light, very gentle slow camera push in. The faces, crowns, jewellery and clothes stay the same."
TRI = {"t1": "The blue-skinned god Shiva with an angry face breathes heavily, his shoulders rise, he speaks loudly with moving lips and turns his head from left to right searching, his long hair and shawl blow hard in the storm wind, snow flies past, lightning flashes behind the mountains.",
       "t2": "The white bull Nandi with a golden headband looks startled, twitches his ears, swings his head to the side and steps backwards in the snow, the marigold garland swings, breath steams from his nose, snow blows, lightning flashes.",
       "t3": "The goddess Parvati in the red saree smiles calmly, speaks with moving lips, tilts her head and slowly raises one hand with the palm down to calm someone, her veil moves in the wind, snow flies past.",
       "t4": "The goddess Parvati in the red saree smiles, speaks with moving lips and lifts her hand to point behind; the blue-skinned god Shiva slowly turns his head away from her to look over his shoulder, his angry face becomes surprised, his hair blows in the wind.",
       "t5": "The little elephant-headed boy Ganesha leans forward and carefully pulls the red cloth of the small tent around the little mouse with one hand, the mouse shivers and snuggles in, Ganesha flaps his ears and smiles, the cloth flutters, the golden trident stands still.",
       "t5b": "The little elephant-headed boy Ganesha holds the tiny mouse wrapped in red cloth, rocks it gently in his arms, strokes it with his trunk, his ears flap slowly, he opens his eyes and smiles at the mouse.",
       "t6": "The blue-skinned god Shiva speaks tenderly with moving lips, smiles with wet eyes, caresses the cheek of the little elephant-headed boy Ganesha and draws him close, Ganesha flaps his ears happily and leans on him, light beams move.",
       "t7": "The happy family: the blue-skinned god Shiva laughs softly and speaks, the goddess Parvati lays her hand on the shoulder of the little elephant-headed Ganesha and smiles at him, Ganesha flaps his ears and cuddles the mouse, pink petals drift through the picture."}
SAY.update({"n2": "Tug of war: the little blue boy on the left laughs and pulls the red quilt towards himself with his whole body, the annoyed little girl in pink on the right shouts with moving lips and pulls back hard, both sway to and fro, the quilt swings between them. No tears.",
            "n4a": "The little girl in pink sulks behind her hands, her shoulders shake a little. The little blue boy, his whole face always visible to the viewer, speaks softly with clearly moving lips, looks worried and strokes her arm gently. No tears.",
            "n4b": "The little girl in the pink saree pleads: she speaks with clearly moving lips, shakes her head, stretches both open hands forward asking for something, then pouts. Her face always stays towards the viewer. Dry cheeks, no tears."})
PT = " High-end 3D animated feature film, natural human acting with head, shoulders and hands, warm oil lamp light that flickers softly, cinematic, still camera. The face, beard, tilak, beads and clothes stay the same."
PAN = {"pa": "The kind old Indian pandit with the white beard leans forward a little and speaks warmly to the viewer with clearly moving lips, raises his right hand from the book and gestures with the open palm, nods, blinks.",
       "pb": "The old pandit speaks with moving lips and counts on the fingers of his right hand, tilts his head from side to side, raises his eyebrows, the lamp flames flicker.",
       "pc": "The old pandit looks down, runs his finger along the lines of the open almanac, turns a page, then looks up at the viewer, smiles and begins to speak.",
       "pd": "The old pandit speaks, then joins both palms before his chest in a namaste, bows his head slightly and smiles at the viewer.",
       "pe": "Close view of the old pandit who talks to the viewer with lively eyebrows and clearly moving lips, chuckles, nods and tilts his head."}
ONLY = (here / "go.txt").read_text().split("\n")[0].split()      # empty first line = all
JOBS = [(k, base64.b64encode((here / "p" / f"{k}.webp").read_bytes()).decode(), v + (TT if k in TRI else PT if k in PAN else TAIL)) for k, v in {**SAY, **TRI, **PAN}.items() if not ONLY or k in ONLY]
import io
def small(f, q=92):              # Kaggle refuses a notebook over 1 MB ("kernel source must be less than 1 megabytes", 27 Dec): the picture in the size of the clip
    from PIL import Image
    im = Image.open(f).convert("RGB"); w = im.width > im.height; b = io.BytesIO(); im.resize((832, 480) if w else (480, 832), Image.LANCZOS).save(b, "WEBP", quality=q); return base64.b64encode(b.getvalue()).decode()
import json, os      # CINE_DAY=khoj|quiz, CINE_BATCH=a|b: the shots of the day of another channel, on that channel's own account
if os.environ.get("CINE_DAY"):
    J = json.loads((here.parent / "day" / f"{os.environ['CINE_DAY']}-cine.json").read_text())
    PICK = [(k, here.parent / "day/p" / f"{k}.webp", v + J["tail"]) for k, v in J[os.environ["CINE_BATCH"]].items() if k not in os.environ.get("CINE_DONE", "").split()]      # CINE_DONE: Hugging Face made these already
    for q in (92, 88, 84, 80, 75, 70, 65, 60):      # as fine as the 1 MB of Kaggle allows: eight rich wide pictures were too heavy (27 Dec)
        JOBS = [(k, small(f, q), v) for k, f, v in PICK]
        if sum(len(x[1]) + len(x[2]) for x in JOBS) < 700_000: break
