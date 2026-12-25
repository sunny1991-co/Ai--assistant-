"""The quilt film as real motion (owner, 25 Dec: "cinematic, like the lift video, the person really moves"): start picture and what happens in three seconds."""
import base64
from pathlib import Path
here = Path(__file__).resolve().parent
TAIL = " High-end 3D animated feature film, smooth natural full body acting, cinematic shallow depth of field, soft winter morning light, gentle slow camera push in. The faces, the clothes and the crown stay the same."
SAY = {"3": "The little blue boy Krishna wrapped in the red quilt jumps up laughing and runs away to the left, the red quilt flaps behind him, the little girl in the pink saree runs after him with stretched arms and grabs for the quilt.",
       "1a": "The little girl in the pink saree cries and complains loudly, her mouth moves as she speaks, she turns to the little blue boy and pulls at his red quilt with both hands; he hugs the quilt tighter, giggles and leans away from her.",
       "2": "The little girl in pink and the little blue boy pull the red quilt hard to and fro like tug of war, both lean far back with their whole bodies, the girl speaks angrily, the boy laughs, the quilt swings.",
       "4b": "The sad little girl in the pink saree speaks softly with a pout, her lips move, she wipes a tear from her cheek with her hand, lowers her eyes and looks up again.",
       "4c": "The little blue boy speaks gently, his lips move, his sad face changes into a warm smile, he lifts one side of the red quilt with his arm and offers it to the girl beside him.",
       "5": "The little blue boy and the little girl in pink sit close together under the red quilt, laugh heartily with shaking shoulders, she leans her head on his shoulder, golden sunlight flickers.",
       "6": "The little blue boy wrapped in the red quilt looks at the viewer, winks, whispers a secret with moving lips, then grins cheekily and pulls the quilt tighter around himself.",
       "1b": "The little blue boy wrapped in the red quilt speaks cheekily, his lips move, he shrugs his shoulders innocently, tilts his head and giggles.",
       "4a": "The little blue boy turns his head to the crying girl in pink, looks at her with worried eyes, speaks softly, reaches out his hand and gently touches her arm; she sniffs and looks away."}
ONLY = (here / "go.txt").read_text().split("\n")[0].split()      # empty first line = all
JOBS = [(k, base64.b64encode((here / "p" / f"{k}.webp").read_bytes()).decode(), v + TAIL) for k, v in SAY.items() if not ONLY or k in ONLY]
