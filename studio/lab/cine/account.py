"""Does a channel's own free Kaggle account give a GPU and internet?  python account.py STUDIO_OF_MAIN OUT"""
import json, os, sys, time
sys.path.insert(0, sys.argv[1])
import gpu_clip
PROVEN = os.environ.get("PROVEN") == "yes"       # this account made clips before: a long queue is no reason to leave it
SRC = '''
import json, subprocess, urllib.request
r = {"clips": {}, "ok": True}
try: r["internet"] = urllib.request.urlopen("https://pypi.org/simple/six/", timeout=20).status == 200
except Exception as e: r["internet"] = False; r["why"] = type(e).__name__
g = subprocess.run("nvidia-smi -L", shell=True, capture_output=True, text=True).stdout
r["gpus"] = g.count("GPU ")
open("/kaggle/working/report.json", "w").write(json.dumps(r))
'''
rep = gpu_clip.run([], f"account-check-{os.environ['GITHUB_RUN_ID']}", sys.argv[2], time.monotonic() + (240 if PROVEN else int(os.environ.get('ACCOUNT_WAIT', 1200))), source=SRC, what="checks")
print("HEARD", json.dumps(rep), flush=True)
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a") as o: o.write("own=" + ("yes" if (rep.get("internet") and rep.get("gpus")) or (rep.get("state") == "queued" and PROVEN) else "no") + "\n")
