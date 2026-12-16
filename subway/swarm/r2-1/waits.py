import json,sys
d=json.load(open(sys.argv[1])); prev=None; W=R=K=0
for a in d["actions"]:
    t0,t1=a["T0s"]+86400*a.get("DayOffset",0),a["T1s"]+86400*a.get("DayOffset",0)
    if prev is not None and t0-prev>60: print(f'wait {(t0-prev)/60:5.1f}m before {a["Kind"]} {a.get("Route","")} {a["From"]} at {a["T0"]}'); W+=t0-prev
    if a["Kind"]=="ride": R+=t1-t0
    else: K+=t1-t0
    prev=t1
print(f"ride {R/3600:.2f}h walk {K/3600:.2f}h wait {W/3600:.2f}h")
