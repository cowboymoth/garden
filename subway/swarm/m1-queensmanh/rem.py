# rem.py plan.json endset.txt -> remaining non-end stations after the plan
import json, sys
C = json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json")); name = C["name"]
allst = set(); [allst.update(v) for k, v in C["served"].items() if k != "SI"]
d = json.load(open(sys.argv[1])); e = set(open(sys.argv[2]).read().split())
seen = set()
for a in d["actions"]:
    seen.update(a["Stops"] or []); seen.add(a["FromID"]); seen.add(a["ToID"])
r = sorted(allst - seen - e)
print(len(r), "remaining (non-end)")
print(" | ".join(s + " " + name[s] for s in r))
