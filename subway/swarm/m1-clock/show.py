# show.py plan.json : per ride, list the NEW stations it collects
import json, sys, pickle
name = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))[0]
d = json.load(open(sys.argv[1])); seen = set()
for a in d["actions"]:
    if a["Kind"] != "ride":
        print(f"   {a['T0']}-{a['T1']} {a['Kind']} {a['From']} -> {a['To']} {a['Meters']:.0f}m"); continue
    new = [s for s in a["Stops"] if s not in seen]; seen.update(a["Stops"])
    print(f"{a['Route']:3s}{a['T0']}-{a['T1']} {a['From']} -> {a['To']} +{len(new)}: " + ", ".join(name.get(s, s) for s in new))
