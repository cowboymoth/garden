# gaps.py plan.json : list waits > 3 min between consecutive actions
import json,sys
d=json.load(open(sys.argv[1])); prev=None; pn=None
f=lambda s:"%02d:%02d:%02d"%(s//3600%24,s//60%60,s%60)
for a in d["actions"]:
    if prev is not None and a["T0s"]-prev>180: print(f(prev),"->",f(a["T0s"]),"wait %4.1f min"%((a["T0s"]-prev)/60), "before", a["Kind"], a.get("Route",""), a.get("From",""), a.get("To",""))
    prev=a["T1s"]
