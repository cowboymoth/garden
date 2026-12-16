# build candidate-leg pool from timetable stop patterns
import pickle, json, collections
D = "/Users/arakelian/Desktop/garden/subway/"
name, wk, trips = pickle.load(open(D + ".svc.pkl", "rb"))
pats = collections.defaultdict(set)
for tid, v in trips.items():
    rt = wk[tid][0]
    if rt in ("Z", "FX"): continue
    seq = tuple(s for _, s, _ in v)
    pats[rt].add(seq)
routes_at = collections.defaultdict(set)
for rt, ps in pats.items():
    for p in ps:
        for s in p: routes_at[s].add(rt)
# stations near each other count as transfer points too (walk links) - use name-free approach: >=2 routes or terminal
key = {s for s, r in routes_at.items() if len(r) >= 2}
legs = {}
for rt, ps in pats.items():
    for p in ps:
        ks = [i for i, s in enumerate(p) if s in key or i == 0 or i == len(p) - 1]
        for a in range(len(ks)):
            for b in range(a + 1, len(ks)):
                i, j = ks[a], ks[b]
                k = (rt, p[i], p[j])
                cov = set(p[i:j + 1])
                if k not in legs or len(cov) > len(legs[k]): legs[k] = cov
print(len(legs), "legs;", len(key), "key stations")
out = [[k[0], k[1], k[2], sorted(v)] for k, v in legs.items()]
json.dump(out, open(D + "swarm/percepta/pool.json", "w"))
