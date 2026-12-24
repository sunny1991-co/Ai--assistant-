"""Test only: our own lion family for the family-story channel, by the free FLUX.2 klein Space. One reference picture first, all others from it.  python studio/lab/papa/pics.py OUT [names]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import hf_clip
from gradio_client import Client, handle_file
from huggingface_hub import HfApi
from PIL import Image
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); here = Path(__file__).parent; only = (here / "go.txt").read_text().split("\n")[0].split()
END = " High-end 3D animated feature film still, expressive faces with big wet eyes, soft fur detail, cinematic light with depth, vertical composition, faces in the upper half, calm lower third, poor but clean small Indian home with mud walls. No text, no letters, no logo."
P = "the lion father from image 1 (same face, same brown mane with a little grey, same faded blue checked shirt with a patch on the elbow, thin and tired but warm)"
C = "the little lion daughter from image 1 (same face, small cub of six, two tiny red ribbons at the ears, same yellow frock)"
JOBS = [("ref", None, "Two original characters standing side by side, full bodies, plain warm wall: on the left a kind thin lion father who stands upright like a man, brown mane with a little grey, faded blue checked shirt with a patch on the elbow, brown trousers, worn torn sandals; on the right his little lion daughter, a small cub of about six who stands upright, two tiny red ribbons at the ears, yellow cotton frock. Both look into the camera." + END),
        ("p1", "ref", f"Evening, one small oil lamp. {P} sits on the floor across from {C} and smiles warmly at her with his hand on his stomach as if he were full; before her one steel plate with a single roti, before him no plate at all." + END),
        ("p2", "ref", f"Close shot: {P} gently pushes a steel plate with one single roti across the mat towards {C}, he smiles but his eyes are tired; she looks up at him." + END),
        ("p3", "ref", f"Deep night, dark blue light: {C} stands barefoot at a half open wooden door and peeks secretly into the kitchen, warm lamp light from the gap falls on her surprised face." + END),
        ("p4", "ref", f"Night kitchen seen from the door: only {P}, alone on the floor beside a small oil lamp, dips a small piece of dry roti into a steel glass of water, head bowed, tired eyes, dark room around him." + END),
        ("p5", None, "Close shot on a mud floor by lamp light at night: a pair of brand new shiny black school shoes for a small child in an open cardboard box, right beside a pair of very old torn worn-out men's sandals mended with string. Warm light on the new shoes." + END),
        ("p6", "ref", f"Night: {C} lies in bed under an old quilt, big tears in her open eyes, one paw over her mouth so that nobody hears her, soft moonlight on her face." + END),
        ("p7", "ref", f"Many years later, bright morning in a simple nice home: the daughter from image 1 is now a grown young lioness of about twenty eight, still two small red ribbons at the ears, white doctor's coat, stethoscope; beside her {P}, now old, mane almost white, in a clean cream kurta. She smiles proudly at him." + END),
        ("p8", "ref", f"Dining table in a simple nice home, evening: the grown daughter, a young lioness of about twenty eight with two small red ribbons at the ears and a white doctor's coat, pushes a steel plate with one roti towards her old father, {P}, now with an almost white mane and a cream kurta; he looks at her with a knowing smile and wet eyes." + END),
        ("p9", "ref", f"The old lion father, {P}, now with an almost white mane and a cream kurta, has torn one roti into two halves and holds one half out to his grown daughter, a young lioness with two small red ribbons at the ears and a white doctor's coat; both laugh with tears in their eyes, foreheads almost touching, golden evening light." + END)]
def left(t):
    try: return round(HfApi(token=t).get_zero_gpu_quota().remaining)
    except Exception as e: return type(e).__name__  # noqa: BLE001,E701
acc = hf_clip.tokens(); print("HEARD quota", [left(t) for t in acc], flush=True); k = 0; client = Client("black-forest-labs/FLUX.2-klein-4B", token=acc[0], verbose=False)
if (here / "ref.jpg").exists(): Image.open(here / "ref.jpg").save(out / "ref.jpg", quality=95)
for n, (name, ref, prompt) in enumerate(JOBS):
    if only and name not in only: continue
    for turn in range(3):
        t0 = time.time()
        try:
            im = [{"image": handle_file(str(out / f"{ref}.jpg")), "caption": None}] if ref else []
            r = client.predict(prompt=prompt, input_images=im, mode_choice="Distilled (4 steps)", seed=410 + n + 50 * turn, randomize_seed=False, width=576, height=1024, num_inference_steps=4, guidance_scale=1.0, prompt_upsampling=False, api_name="/infer")
            p = r[0]; Image.open(p["path"] if isinstance(p, dict) else p).convert("RGB").save(out / f"{name}.jpg", quality=95); print("HEARD", name, "ok", round(time.time() - t0), "s", flush=True); break
        except Exception as e:  # noqa: BLE001
            print("HEARD", name, type(e).__name__, str(e)[:160].replace("\n", " "), flush=True)
            if "filter" in str(e): break
            if k + 1 < len(acc): k += 1; client = Client("black-forest-labs/FLUX.2-klein-4B", token=acc[k], verbose=False)
print("HEARD quota", [left(t) for t in acc], flush=True)
