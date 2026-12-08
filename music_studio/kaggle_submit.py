"""Submit a private GPU notebook through the official Kaggle CLI."""
import json
import os
import re
import subprocess
import time
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def hide_user(text, user):
    """The repository is public: never print the Kaggle username."""
    return re.sub(re.escape(user), "<user>", text, flags=re.I) if user else text


def print_startup_error(handle, user):
    """Fetch the notebook output and print only the redacted ACE error summary."""
    import sys
    sys.path.insert(0, str(HERE))
    from log_redact import redact
    out = Path("music_gpu_error")
    try:
        out.mkdir(exist_ok=True)
        subprocess.run(["kaggle", "kernels", "output", handle, "-p", str(out)], check=True, timeout=300, capture_output=True)
    except (subprocess.SubprocessError, OSError):
        print("Could not fetch the notebook output for an error summary.")
        return
    found = list(out.rglob("ace_error.txt"))
    if not found:
        print("No ace_error.txt in the notebook output; the failure happened outside ACE startup.")
        return
    lines = found[0].read_text(encoding="utf8", errors="replace").splitlines()[:40]
    print("--- ACE startup error (redacted) ---")
    print(redact("\n".join(lines), (user,)))
    print("--- end ---")


def main():
    if not os.environ.get("KAGGLE_API_TOKEN"):
        raise SystemExit("Missing Kaggle authorization; no job submitted.")
    user = os.environ.get("KAGGLE_USERNAME", "")
    job = os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", user) or not re.fullmatch(r"[0-9]+", job):
        raise SystemExit("Invalid Kaggle username or run ID")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + user)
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
        source = source.replace("# @@LOG_REDACT@@", (HERE/"log_redact.py").read_text(encoding="utf8"))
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
    pushed = subprocess.run(["kaggle","kernels","push","-p",str(folder),"--accelerator","NvidiaTeslaT4","--timeout","7200"],check=True,capture_output=True,text=True)
    print(hide_user((pushed.stdout or "").strip(), user))
    print("Private Kaggle run submitted:", slug)
    handle = user + "/" + slug
    deadline = time.monotonic() + 8100
    while time.monotonic() < deadline:
        result = subprocess.run(["kaggle", "kernels", "status", handle], capture_output=True, text=True, check=True, timeout=90)
        status = result.stdout.strip().lower()
        print("Kaggle status:", hide_user(status, user), flush=True)
        if re.search(r"\b(complete|completed)\b", status):
            break
        if re.search(r"\b(error|failed|cancelled|canceled)\b", status):
            print_startup_error(handle, user)
            raise SystemExit("Kaggle generation failed. Inspect private notebook logs.")
        time.sleep(60)
    else:
        raise SystemExit("GPU acceptance timed out; check the existing Kaggle job before resubmitting.")
    out = Path("music_gpu_output")
    out.mkdir(exist_ok=False)
    subprocess.run(["kaggle", "kernels", "output", handle, "-p", str(out)], check=True, timeout=300)
    reports = list(out.rglob("report.json"))
    if len(reports) != 1:
        raise SystemExit("Missing or ambiguous acceptance report")
    report = json.loads(reports[0].read_text(encoding="utf8"))
    song = reports[0].parent / "song.mp3"
    if not song.is_file() or report.get("technical_passed") is not True:
        raise SystemExit("No technically verified song")
    if hashlib.sha256(song.read_bytes()).hexdigest() != report.get("sha256"):
        raise SystemExit("Downloaded song hash does not match acceptance report")
    print("MP3 downloaded and verified; listening review remains pending.")

if __name__ == "__main__":
    main()
