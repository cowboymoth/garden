# For a decoded plan json: list each action with the names of the NEW stations it covered.
import json, sys
C = json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json")); name = C["name"]
d = json.load(open(sys.argv[1])); seen = set()
for a in d["actions"]:
    new = []
    for s in a.get("Stops", []) or []:
        if s not in seen: seen.add(s); new.append(s)
    if a["Kind"] == "ride":
        print(f'{a["T0"]}-{a["T1"]} {a["Route"]:3} {a["From"][:22]:22}->{a["To"][:22]:22} +{len(new)}: ' + ", ".join(f"{name.get(s,s)}[{s}]" for s in new))
    else:
        if a.get("FromID") and a["FromID"] not in seen: seen.add(a["FromID"])
        if a.get("ToID") and a["ToID"] not in seen: seen.add(a["ToID"]); print("  walk-new", a["ToID"])
        print(f'{a["T0"]}-{a["T1"]} walk {a["From"][:22]}->{a["To"][:22]}')
