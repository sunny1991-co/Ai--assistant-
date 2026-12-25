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
ONLY = (here / "go.txt").read_text().split("\n")[0].split()      # empty first line = all
JOBS = [(k, base64.b64encode((here / "p" / f"{k}.webp").read_bytes()).decode(), v + TAIL) for k, v in SAY.items() if not ONLY or k in ONLY]
