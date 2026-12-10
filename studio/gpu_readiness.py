"""Read-only GPU provider readiness report; never launches a compute job."""
import os
import subprocess
import urllib.request
from pathlib import Path

def present(*names):
    return all(os.environ.get(n, "").strip() for n in names)

def command_status(args):
    try:
        result = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45, check=False)
        return "Read-only request OK" if result.returncode == 0 else "Read-only request failed"
    except (OSError, subprocess.TimeoutExpired):
        return "CLI unavailable or timed out"

def hf_status():
    req = urllib.request.Request("https://huggingface.co/api/whoami-v2", headers={"Authorization": "Bearer " + os.environ["HF_TOKEN"]})
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return "Read-only authentication OK" if response.status == 200 else "Authentication unconfirmed"
    except Exception:
        return "Authentication unconfirmed"

def report(probe=False):
    modal = present("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
    kaggle = present("KAGGLE_API_TOKEN") or present("KAGGLE_USERNAME", "KAGGLE_KEY")
    hf = present("HF_TOKEN")
    rows = [
        ("Modal", "Configured" if modal else "Missing token pair", command_status(["modal", "app", "list"]) if modal and probe else "Not probed", "API; billing guard required"),
        ("Kaggle", "Configured" if kaggle else "Missing token", command_status(["kaggle", "kernels", "status", os.environ["KAGGLE_KERNEL"]]) if kaggle and present("KAGGLE_KERNEL") and probe else "Not probed; set KAGGLE_KERNEL", "Notebook; GPU quota applies"),
        ("Hugging Face", "Configured" if hf else "Missing token", hf_status() if hf and probe else "Not probed", "ZeroGPU Space API; quota applies"),
        ("Lightning AI", "Manual setup", "Not probed", "Studio; eligibility applies"),
        ("Google Colab", "Manual setup", "Not probed", "Interactive notebook only"),
        ("Paperspace", "Manual setup", "Not probed", "Notebook; availability applies"),
    ]
    return "\n".join(["## GPU readiness (no GPU started)", "", "| Provider | Configuration | Connection | Mode |", "|---|---|---|---|"] + ["| " + " | ".join(row) + " |" for row in rows] + ["", "GPU render performance: NOT MEASURED. No video generated. No provider quota or paid compute verified."])

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    output = report(args.probe)
    print(output)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as f:
            f.write(output + "\n")
