"""fresh.py NEW.md: is this Rashifal new? Compares every sentence, and the place of the planet in every sign, with the earlier studio/lab/films/kal*.md. Exit 1 when too alike."""
import re,sys,glob,difflib
from pathlib import Path
W="सूर्य चंद्र मंगल बुध गुरु शुक्र शनि राहु केतु नक्षत्र भाव योग मूल मघा गोचर".split(); R="मेष वृषभ मिथुन कर्क सिंह कन्या तुला वृश्चिक धनु मकर कुंभ मीन".split()
def read(f):
    L=[l.strip() for l in Path(f).read_text().split("\n")[1:] if l.strip()]; pos={}; sent=[]
    for l in L:
        m=re.match(r"(?:और )?("+"|".join(R)+r")\s*[।!]",l); sent+=[x.strip() for x in re.split(r"[।!?]|\.\.\.",l) if len(x.split())>3]
        if m:
            b=l[m.end():]; p=[b.find(w) for w in W if w in b]
            if p: x=min(p)/max(1,len(b)); pos[m[1]]="A" if x<.2 else "B" if x<.5 else "C"
    return list(pos.items()),sent
new,ns=read(sys.argv[1]); bad=[]; seq="".join(p for _,p in new); print("place of the planet:",seq)
for c in "ABC":
    if c*3 in seq: bad.append(f"three signs in a row alike: {seq}")
if re.fullmatch(r"(.{2,4})\1+.{0,2}",seq): bad.append(f"a pattern: {seq}")
for f in sorted(glob.glob(str(Path(__file__).parents[1]/"films/kal*.md")))[-14:]:
    if Path(f).resolve()==Path(sys.argv[1]).resolve(): continue
    old,os_=read(f); o=dict(old); same=[k for k,p in new if o.get(k)==p]
    if seq=="".join(p for _,p in old) or len(same)>=.7*max(1,len(new)): bad.append(f"{Path(f).name}: planets stand in the same places")
    for a in ns:
        for b in os_:
            if difflib.SequenceMatcher(None,a.split(),b.split()).ratio()>.6: bad.append(f"{Path(f).name}: \"{a}\" ~ \"{b}\"")
print("\n".join(bad) or "fresh"); sys.exit(bool(bad))
