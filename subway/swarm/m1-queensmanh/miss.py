# miss.py plan.json [cutoff_action_index]  -> stations not yet visited after that many actions
import json, sys
C = json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json")); name = C["name"]
allst = set(); [allst.update(v) for k, v in C["served"].items() if k != "SI"]
d = json.load(open(sys.argv[1])); n = int(sys.argv[2]) if len(sys.argv) > 2 else len(d["actions"])
seen = set()
for i, a in enumerate(d["actions"][:n]):
    seen.update(a["Stops"] or []); seen.add(a["FromID"]); seen.add(a["ToID"])
print(len(allst), "total;", len(allst - seen), "missing after action", n, d["actions"][n-1]["T1"], d["actions"][n-1]["To"])
for s in sorted(allst - seen): print(" ", s, name[s])
