# j2t.py plan.json T0 > plan.txt : convert ride actions to legs (merging consecutive same-trip rides)
import json, sys
p = json.load(open(sys.argv[1])); print("T0", sys.argv[2])
last = None
legs = []
for a in p["actions"]:
    if a["Kind"] != "ride": last = None; continue
    if last and last["TripID"] == a["TripID"]:
        legs[-1][2] = a["ToID"]
    else:
        legs.append([a["Route"], a["FromID"], a["ToID"]])
    last = a
for r, f, t in legs: print("%s | [%s] | [%s]" % (r, f, t))
