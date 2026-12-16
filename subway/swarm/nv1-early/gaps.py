# gaps.py plan.json : list idle waits (gap between consecutive actions) >= 3 min, plus walks >= 8 min
import json, sys
d = json.load(open(sys.argv[1])); prev = None; pn = ""
f = lambda s: "%02d:%02d" % (s//3600 % 24, s//60 % 60)
for a in d["actions"]:
    t0, t1 = a["T0s"], a["T1s"]
    if prev is not None and t0 - prev >= 180:
        print(f"WAIT {(t0-prev)//60:3d}m at {f(prev)} before {a['Kind']} {a.get('Route','')} {a.get('From','')}")
    if a["Kind"] != "ride" and t1 - t0 >= 480:
        print(f"WALK {(t1-t0)//60:3d}m {f(t0)} {a.get('From','')} -> {a.get('To','')}")
    prev = t1
