"""Test only: which free Spaces draw pictures, with their inputs (nothing is drawn).  python studio/lab/kumbh2.py DIR"""
import os, sys
from pathlib import Path
from huggingface_hub import HfApi
from gradio_client import Client
D = Path(sys.argv[1]); (D / "clips").mkdir(exist_ok=True); (D / "clips" / "x").write_text("x")
t = os.environ["HF_TOKEN"]; api = HfApi(token=t)
for s in ("black-forest-labs/FLUX.2-klein-4B", "black-forest-labs/FLUX.2-klein-9B", "black-forest-labs/FLUX.1-Kontext-Dev", "black-forest-labs/FLUX.1-schnell", "Tongyi-MAI/Z-Image-Turbo", "Qwen/Qwen-Image-Edit-2511", "mrfakename/Z-Image-Turbo"):
    try:
        i = api.space_info(s); print("picture space", s, i.runtime.stage, i.runtime.hardware, (i.card_data or {}).get("license"), flush=True)
        for n, e in Client(s, token=t, verbose=False).view_api(print_info=False, return_format="dict")["named_endpoints"].items():
            if len(e["parameters"]) > 2:
                print("picture  ", n, [(p["parameter_name"], p["python_type"]["type"][:28], p.get("parameter_default")) for p in e["parameters"]], flush=True)
    except Exception as exc:  # noqa: BLE001
        print("picture space", s, type(exc).__name__, str(exc)[:90].replace("\n", " "), flush=True)
try:
    q = api.get_zero_gpu_quota(); print("quota", q, flush=True)
except Exception as exc:  # noqa: BLE001
    print("quota", type(exc).__name__, str(exc)[:100])
print("quota names", [x for x in dir(HfApi) if "quota" in x])
import huggingface_hub; print("quota hub", huggingface_hub.__version__)
