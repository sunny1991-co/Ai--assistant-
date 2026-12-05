"""Choose and publish the next episode only after its complete predecessor exists."""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo
from katha_catalog import CATALOG, specification

ASSETS = {"long.mp4","thumbnail.jpg","youtube.txt","script.json","quality.json","episode.json"}

def gh(*args):
    return subprocess.check_output(["gh",*args],text=True)

def releases():
    pages=json.loads(gh("api","--paginate","--slurp","repos/"+os.environ["GITHUB_REPOSITORY"]+"/releases?per_page=100"))
    return [release for page in pages for release in page]

def ready(release):
    assets={a["name"] for a in release.get("assets",[]) if a.get("state")=="uploaded" and a.get("size",0)>0}
    return not release.get("draft") and ASSETS <= assets

def choose(series, items, day):
    by_tag={r["tag_name"]:r for r in items}
    completed=[]
    for n in range(1,len(CATALOG[series]["episodes"])+1):
        spec=specification(series,n)
        r=by_tag.get(spec["tag"])
        if r and ready(r):
            completed.append(r)
            continue
        if r and not r.get("draft"):
            raise ValueError("Published episode lacks required assets; repair it before advancing")
        if any(ready(by_tag.get(specification(series,j)["tag"],{})) for j in range(n+1,len(CATALOG[series]["episodes"])+1)):
            raise ValueError("Noncontiguous episode releases; stop for review")
        if any(("Edition-day: "+day) in (r.get("body") or "").splitlines() for r in completed):
            return None
        spec["edition_day"]=day
        return spec
    return None

def previous_context(spec,items,fetch=None):
    """Attach how the previous episode actually ended (and its illustration anchor) so the next
    episode continues from there instead of starting over. Missing data never blocks the run."""
    if spec["number"]<=1:
        return spec
    tag=specification(spec["series"],spec["number"]-1)["tag"]
    try:
        release=next(r for r in items if r["tag_name"]==tag)
        asset=next(a for a in release.get("assets",[]) if a["name"]=="script.json")
        fetch=fetch or (lambda a: gh("api","-H","Accept: application/octet-stream","repos/"+os.environ["GITHUB_REPOSITORY"]+"/releases/assets/"+str(a["id"])))
        prev=json.loads(fetch(asset))
        texts=[str(x["text"]).strip() for x in prev.get("long",[]) if str(x.get("text","")).strip()]
        words=" ".join(texts[-3:]).split()
        spec["previous_ending"]=" ".join(words[-120:])
        anchor=prev.get("continuity")
        if isinstance(anchor,str) and 20<=len(anchor.strip())<=600:
            spec["previous_continuity"]=anchor.strip()
    except Exception as exc:  # e.g. network hiccup: fall back to the subject-only recap
        print("Previous episode ending unavailable:",type(exc).__name__,exc)
    return spec

def select(series,path):
    day=datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    items=releases()
    spec=choose(series,items,day)
    if spec:
        spec=previous_context(spec,items)
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        f.write("has_work="+("true" if spec else "false")+"\n")
        if spec:
            f.write("tag="+spec["tag"]+"\n")
    if spec:
        Path(path).write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding="utf-8")
        print(spec["topic"])
    else:
        print("Already completed today or series finished.")

def publish(specpath,out):
    spec=json.loads(Path(specpath).read_text(encoding="utf-8"))
    out=Path(out)
    quality=json.loads((out/"quality.json").read_text())["long"]
    duration=float(quality["duration_seconds"])
    low,high=(600,730) if spec["series"]=="ram" else (540,670)
    if not low<=duration<=high:
        raise ValueError("Video is outside the target length")
    script=json.loads((out/"script.json").read_text(encoding="utf-8"))
    if script.get("episode",{}).get("tag")!=spec["tag"]:
        raise ValueError("Script episode identity mismatch")
    (out/"episode.json").write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding="utf-8")
    for name in ASSETS:
        if not (out/name).is_file() or not (out/name).stat().st_size:
            raise ValueError("Missing episode asset: "+name)
    items=releases()
    tag=spec["tag"]
    if any(r["tag_name"]==tag and ready(r) for r in items):
        print("Episode already published");return
    current=choose(spec["series"],items,spec["edition_day"])
    if not current or current["tag"]!=tag:
        raise ValueError("Episode order changed")
    existing=next((r for r in items if r["tag_name"]==tag),None)
    notes="Edition-day: "+spec["edition_day"]+"\n\nमूल ग्रंथ पर आधारित AI-सहायित कथा-वाचन; YouTube पर अपलोड से पहले समीक्षा करें।\n\n"+spec["source_url"]
    if not existing:
        gh("release","create",tag,"--draft","--title",spec["topic"],"--notes",notes,"--target",os.environ["GITHUB_SHA"],"--latest=false")
    elif not existing.get("draft"):
        raise ValueError("Will not overwrite a published episode")
    # The vertical teaser is optional: present → uploaded with the episode, absent → episode still completes.
    extra=[n for n in ("short.mp4",) if (out/n).is_file() and (out/n).stat().st_size]
    gh("release","upload",tag,*[str(out/name) for name in sorted(ASSETS)+extra],"--clobber")
    gh("release","edit",tag,"--notes",notes,"--draft=false","--latest=false")
    print("Completed:",tag)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("select");a.add_argument("series",choices=CATALOG);a.add_argument("spec")
    b=sub.add_parser("publish");b.add_argument("spec");b.add_argument("out")
    args=p.parse_args()
    if args.action=="select":select(args.series,args.spec)
    else:publish(args.spec,args.out)
