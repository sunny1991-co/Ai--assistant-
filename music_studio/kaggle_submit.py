"""Submit a private GPU notebook through the official Kaggle CLI."""
import json
import os
import re
import subprocess
from pathlib import Path

def main():
    if not os.environ.get("KAGGLE_API_TOKEN"):
        raise SystemExit("Missing Kaggle authorization; no job submitted.")
    user = os.environ.get("KAGGLE_USERNAME", "")
    job = os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", user) or not re.fullmatch(r"[0-9]+", job):
        raise SystemExit("Invalid Kaggle username or run ID")
    request = json.loads(Path("music_studio/gpu_request.json").read_text(encoding="utf8"))
    genre = request.get("genre")
    topic = request.get("topic")
    duration = request.get("duration")
    if genre not in ("bhakti", "hindi", "sad", "punjabi", "haryanvi", "dj") or not isinstance(topic, str) or not topic.strip() or len(topic)>300 or type(duration) is not int or not 10<=duration<=180:
        raise SystemExit("Invalid song request")
    slug = "sahayak-music-" + job
    folder = Path("kaggle_job")
    folder.mkdir(exist_ok=False)
    nb = json.loads(Path("music_studio/kaggle_gpu_test.ipynb").read_text())
    nb["cells"] = nb["cells"][:4]  # one song only; conserve quota
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        source = source.replace('root=pathlib.Path("/kaggle/working")', 'root=pathlib.Path("/tmp/sahayak_music_runtime")\nroot.mkdir(exist_ok=True)')
        source = source.replace('output=root/("music_test_"+uuid.uuid4().hex[:8])', 'output=pathlib.Path("/kaggle/working")/("music_test_"+uuid.uuid4().hex[:8])')
        source = source.replace('"--genre","bhakti","--topic","हनुमान जी पर अटूट विश्वास","--duration","60"', '"--genre",'+repr(genre)+',"--topic",'+repr(topic)+',"--duration",'+repr(str(duration)))
        cell["source"] = source.splitlines(keepends=True)
    (folder/"music.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf8")
    (folder/"kernel-metadata.json").write_text(json.dumps({
        "id": user+"/"+slug, "title": "Sahayak Music "+job,
        "code_file": "music.ipynb", "language": "python", "kernel_type": "notebook",
        "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []
    }), encoding="utf8")
    subprocess.run(["kaggle","kernels","push","-p",str(folder),"--accelerator","NvidiaTeslaT4","--timeout","7200"],check=True)
    print("Private Kaggle run submitted: https://www.kaggle.com/code/"+user+"/"+slug)
    print("Submission is not proof of audio generation. Check Kaggle output and report.json.")

if __name__ == "__main__":
    main()
