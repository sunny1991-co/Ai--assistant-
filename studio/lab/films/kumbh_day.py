"""The daily film of कुंभ भाग्य दीप: python kumbh_day.py DATE WORKDIR plan|shots k/n|join. The shot list of the day stands in films/kumbh_days/DATE.py; everything else is the builder of the film of the year."""
import sys,re
F="/home/user/Ai--assistant-/studio/lab/films/"; D=sys.argv[1]; sys.argv=[sys.argv[0]]+sys.argv[2:]; s=open(F+"kumbh_2027.py").read(); a=s.index("SH={"); b=s.index("END=2.6"); exec(s[:a]+open(f"{F}kumbh_days/{D}.py").read()+"\n"+s[b:])
