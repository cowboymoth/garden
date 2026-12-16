import pickle, sys
from collections import Counter
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
# longest trip pattern per route+headsign
best = {}
for tid, v in trips.items():
    r, h = wk[tid]
    k = r
    if k not in best or len(v) > len(best[k][1]): best[k] = (h, v)
served = {}
for tid, v in trips.items():
    for _, s, _ in v: served.setdefault(s, set()).add(wk[tid][0])
for r in sys.argv[1:] or sorted(best):
    h, v = best[r]
    print(f"{r} -> {h} ({len(v)}): " + ", ".join(f"{name[s]}[{s}]" + ("*" if len(served[s]) == 1 else "") for _, s, _ in v))
