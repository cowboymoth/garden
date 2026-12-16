import json, sys
d = json.load(open(sys.argv[1])); ride=walk=wait=0; prev=None
for a in d["actions"]:
    t0, t1 = a["T0s"], a["T1s"]
    if prev is not None:
        while t0 < prev - 3600: t0 += 86400; t1 += 86400
        wait += max(0, t0-prev)
    while t1 < t0: t1 += 86400
    if a["Kind"]=="ride": ride += t1-t0
    else: walk += t1-t0
    prev = t1
f=lambda s:f"{s//3600}:{s//60%60:02d}"
print("ride",f(ride),"walk",f(walk),"wait",f(wait), "total", d["total"])
