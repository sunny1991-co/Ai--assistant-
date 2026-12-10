"""Submit a private GPU notebook through the official Kaggle CLI."""
import json
import os
import re
import subprocess
import time
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_SLUG = "sahayak-music-cache"
# Pinned so the cached environment always matches the code it was built for.
ACE_COMMIT = "ca1e85fe9430179831e6bc6be790c332190a3866"
CACHE_CELL = """import shutil, json
# Download models once (no GPU needed) and save ACE-Step, its .venv and checkpoints as one file.
for args in (["acestep-download","--dir","checkpoints"], ["acestep-download","--model","acestep-5Hz-lm-0.6B","--dir","checkpoints"]):
    subprocess.run(["uv","run","--no-sync"]+args,cwd=ace,check=True)
out=pathlib.Path("/kaggle/working")
for old in out.glob("sahayak_cache.tar*"):
    old.unlink()
if shutil.which("zstd"):
    tar=out/"sahayak_cache.tar.zst"
    subprocess.run(["tar","-I","zstd -1 -T0","-cf",str(tar),"-C",str(root),"ACE-Step-1.5"],check=True)
else:
    tar=out/"sahayak_cache.tar"
    subprocess.run(["tar","-cf",str(tar),"-C",str(root),"ACE-Step-1.5"],check=True)
size=tar.stat().st_size/1e9
print(f"Cache file: {tar.name} {size:.1f} GB")
if size>19.0:
    tar.unlink()
    raise RuntimeError("Cache is larger than Kaggle's output limit; not saved")
(out/"cache_manifest.json").write_text(json.dumps({"ace_commit":ACE_COMMIT,"file":tar.name,"gb":round(size,1)}))
"""


def hide_user(text, user):
    """The repository is public: never print the Kaggle username."""
    return re.sub(re.escape(user), "<user>", text, flags=re.I) if user else text


def log_text(raw):
    """Kaggle returns the notebook log as JSON entries; join their text."""
    try:
        return "".join(e.get("data", "") for e in json.loads(raw) if isinstance(e, dict))
    except (ValueError, TypeError):
        return raw


def print_log_summary(handle, user):
    """Print a short, redacted error summary of a private notebook's log."""
    import sys
    sys.path.insert(0, str(HERE))
    from log_redact import ace_summary
    try:
        r = subprocess.run(["kaggle", "kernels", "logs", handle], capture_output=True, text=True, timeout=120)
    except (subprocess.SubprocessError, OSError):
        print("Could not fetch the notebook log.")
        return
    if r.returncode != 0:
        print("Could not fetch the notebook log (exit", r.returncode, ").")
        return
    print("--- Notebook log errors (redacted) ---")
    print(ace_summary(log_text(r.stdout), (user,)))
    print("--- end ---")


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
        print_log_summary(handle, user)
        return
    lines = found[0].read_text(encoding="utf8", errors="replace").splitlines()[:40]
    print("--- ACE startup error (redacted) ---")
    print(redact("\n".join(lines), (user,)))
    print("--- end ---")


ACCELERATORS = ("NvidiaTeslaT4", "NvidiaTeslaP100")
GENRES = ("bhakti", "hindi", "sad", "punjabi", "haryanvi", "dj")
MAX_SONGS = 4


def parse_request(request):
    """Accept {"songs": [...]} (up to 4) or the older single-song form."""
    songs = request.get("songs") if "songs" in request else [request]
    if not isinstance(songs, list) or not 1 <= len(songs) <= MAX_SONGS:
        raise SystemExit(f"Request 1 to {MAX_SONGS} songs")
    jobs = []
    for song in songs:
        genre, topic, duration = song.get("genre"), song.get("topic"), song.get("duration")
        lyrics = song.get("lyrics_file")
        if genre not in GENRES or not isinstance(topic, str) or not topic.strip() or len(topic) > 300 or type(duration) is not int or not 10 <= duration <= 180:
            raise SystemExit("Invalid song request")
        if lyrics is not None:
            if not isinstance(lyrics, str) or not re.fullmatch(r"music_studio/[a-z0-9_-]+\.txt", lyrics) or not Path(lyrics).is_file() \
                    or not Path(lyrics).read_text(encoding="utf8").strip():
                raise SystemExit("lyrics_file must be a nonempty music_studio/*.txt file in this branch")
        jobs.append({"genre": genre, "topic": topic.strip(), "duration": duration, "lyrics_file": lyrics})
    return jobs


def _credentials():
    if not os.environ.get("KAGGLE_API_TOKEN"):
        raise SystemExit("Missing Kaggle authorization; no job submitted.")
    user = os.environ.get("KAGGLE_USERNAME", "")
    job = os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", user) or not re.fullmatch(r"[0-9]+", job):
        raise SystemExit("Invalid Kaggle username or run ID")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + user)
    return user, job


def _prepare(source):
    source = source.replace("# @@LOG_REDACT@@", (HERE/"log_redact.py").read_text(encoding="utf8"))
    source = source.replace('root=pathlib.Path("/kaggle/working")', 'root=pathlib.Path("/tmp/sahayak_music_runtime")\nroot.mkdir(exist_ok=True)')
    return source.replace('ACE_COMMIT=None', 'ACE_COMMIT='+repr(ACE_COMMIT))


def _kernel_status(handle):
    result = subprocess.run(["kaggle", "kernels", "status", handle], capture_output=True, text=True, timeout=90)
    return (result.stdout or "").strip().lower() if result.returncode == 0 else ""


def _push(folder, meta, user, extra):
    (folder/"kernel-metadata.json").write_text(json.dumps(meta), encoding="utf8")
    pushed = subprocess.run(["kaggle","kernels","push","-p",str(folder)]+extra,check=True,capture_output=True,text=True)
    print(hide_user((pushed.stdout or "").strip(), user))


def _wait(handle, user, seconds, on_fail):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        status = _kernel_status(handle)
        print("Kaggle status:", hide_user(status, user), flush=True)
        if re.search(r"\b(complete|completed)\b", status):
            return
        if re.search(r"\b(error|failed|cancelled|canceled)\b", status):
            on_fail()
        time.sleep(60)
    raise SystemExit("Kaggle job timed out; check the existing job before resubmitting.")


def build_cache():
    """CPU-only notebook: install ACE-Step and download models once, save as notebook output."""
    user, job = _credentials()
    folder = Path("kaggle_cache_job")
    folder.mkdir(exist_ok=False)
    nb = json.loads(Path("music_studio/kaggle_gpu_test.ipynb").read_text())
    setup = nb["cells"][1]
    setup = dict(setup, source=_prepare("".join(setup["source"])).replace('subprocess.run(["nvidia-smi"],check=True)\n', ""))
    cache = dict(setup, source=CACHE_CELL)
    nb["cells"] = [nb["cells"][0], setup, cache]
    for cell in nb["cells"][1:]:
        cell["source"] = "".join(cell["source"]).splitlines(keepends=True)
        cell["outputs"], cell["execution_count"] = [], None
    (folder/"cache.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf8")
    _push(folder, {
        "id": user+"/"+CACHE_SLUG, "title": "Sahayak Music Cache",
        "code_file": "cache.ipynb", "language": "python", "kernel_type": "notebook",
        "is_private": True, "enable_gpu": False, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []
    }, user, ["--timeout", "10800"])
    print("Private cache build submitted (CPU only, no GPU quota):", CACHE_SLUG)
    def failed():
        print_log_summary(user+"/"+CACHE_SLUG, user)
        raise SystemExit("Cache build failed.")
    _wait(user+"/"+CACHE_SLUG, user, 11400, failed)
    print("Cache ready. Later song runs attach it automatically.")


def main():
    user, job = _credentials()
    request = json.loads(Path("music_studio/gpu_request.json").read_text(encoding="utf8"))
    jobs = parse_request(request)
    accelerator = request.get("accelerator", "NvidiaTeslaT4")
    if accelerator not in ACCELERATORS:
        raise SystemExit("accelerator must be one of " + ", ".join(ACCELERATORS))
    print("Kaggle GPU:", accelerator)
    need_llm = any(not j["lyrics_file"] for j in jobs)
    print(f"Songs in this run: {len(jobs)}; LLM {'on (automatic lyrics)' if need_llm else 'off (reviewed lyrics, fast mode)'}")
    slug = "sahayak-music-" + job
    folder = Path("kaggle_job")
    folder.mkdir(exist_ok=False)
    nb = json.loads(Path("music_studio/kaggle_gpu_test.ipynb").read_text())
    nb["cells"] = nb["cells"][:4]  # one song only; conserve quota
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = _prepare("".join(cell["source"]))
        source = source.replace('output=root/("music_test_"+uuid.uuid4().hex[:8])', 'output=pathlib.Path("/kaggle/working")/("music_test_"+uuid.uuid4().hex[:8])')
        source = re.sub(r"^JOBS=.*$", lambda m: "JOBS=" + repr(jobs), source, flags=re.M)
        source = source.replace("NEED_LLM=True", "NEED_LLM=" + repr(need_llm), 1)
        cell["source"] = source.splitlines(keepends=True)
    (folder/"music.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf8")
    cached = bool(re.search(r"\b(complete|completed)\b", _kernel_status(user+"/"+CACHE_SLUG)))
    print("Using saved ACE-Step cache:", "yes" if cached else "no (full install)")
    _push(folder, {
        "id": user+"/"+slug, "title": "Sahayak Music "+job,
        "code_file": "music.ipynb", "language": "python", "kernel_type": "notebook",
        "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [],
        "kernel_sources": [user+"/"+CACHE_SLUG] if cached else []
    }, user, ["--accelerator",accelerator,"--timeout","7200"])
    print("Private Kaggle run submitted:", slug)
    handle = user + "/" + slug
    def failed():
        print_startup_error(handle, user)
        raise SystemExit("Kaggle generation failed. Inspect private notebook logs.")
    _wait(handle, user, 8100, failed)
    out = Path("music_gpu_output")
    out.mkdir(exist_ok=False)
    subprocess.run(["kaggle", "kernels", "output", handle, "-p", str(out)], check=True, timeout=300)
    reports = sorted(out.rglob("report.json"))
    if len(reports) != len(jobs):
        raise SystemExit(f"Expected {len(jobs)} acceptance reports, found {len(reports)}")
    for report_path in reports:
        report = json.loads(report_path.read_text(encoding="utf8"))
        song = report_path.parent / "song.mp3"
        if not song.is_file() or report.get("technical_passed") is not True:
            raise SystemExit("No technically verified song: " + report_path.parent.name)
        if hashlib.sha256(song.read_bytes()).hexdigest() != report.get("sha256"):
            raise SystemExit("Downloaded song hash does not match acceptance report")
        print(f"Verified: {report_path.parent.name} {report.get('genre')} {report.get('duration_seconds', 0):.0f}s")
    print(f"{len(reports)} MP3 downloaded and verified; listening review remains pending.")

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--cache"]:
        build_cache()
    elif len(sys.argv) == 3 and sys.argv[1] == "--logs" and re.fullmatch(r"[a-z0-9-]+", sys.argv[2]):
        who = os.environ.get("KAGGLE_USERNAME", "")
        print_log_summary(who + "/" + sys.argv[2], who)
    else:
        main()
