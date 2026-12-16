# cov.py PLAN.json [deadline HH:MM] [ntrip_start HH:MM]
# Shows, per action, new stations; flags stations on the target N trip (22:13 by default) collected
# earlier ("N-waste") and non-N stations collected after the deadline.
import json, pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
d = json.load(open(sys.argv[1]))
ntime = sys.argv[2] if len(sys.argv) > 2 else "22:13"
hh, mm = map(int, ntime.split(":")); nt = hh*3600+mm*60
nst = None
for tid, v in trips.items():
    if wk[tid][0] == "N" and v[0][1] == "D43" and v[0][2] == nt: nst = [s for _, s, _ in v]
NS = set(nst)
seen = {}
for a in d["actions"]:
    if a["Kind"] != "ride": continue
    new = []
    for s in a["Stops"]:
        if s not in seen: seen[s] = a["T0"]; new.append(s)
    nn = [s for s in new if s in NS]; on = [s for s in new if s not in NS]
    print(f"{a['T0']}-{a['T1']} {a['Route']:3s} {a['From'][:22]:22s}->{a['To'][:22]:22s} new {len(new):2d}  nonN {len(on):2d}  Nstops {len(nn):2d} {' '.join(nn)}")
allst = {s for v in trips.values() for _, s, _ in v}
print("non-N stations not seen:", sorted(allst - NS - set(seen)))
