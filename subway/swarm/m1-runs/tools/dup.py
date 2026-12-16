# dup.py plan.json -> per ride: total min, min spent arriving at already-visited stops (dup), new count
import json, sys, pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
d = json.load(open(sys.argv[1])); seen = set(); T = D = 0
for a in d['actions']:
    if a['Kind'] != 'ride': continue
    t = trips[a['TripID']]; stops = [(s, tt) for _, s, tt in t]
    i = a['BoardSeq']; j = a['AlightSeq']
    seg = stops[i:j+1]; dup = 0; new = 0
    if seg[0][0] not in seen: new += 1
    seen.add(seg[0][0])
    for (s0, t0), (s1, t1) in zip(seg, seg[1:]):
        if s1 in seen: dup += t1 - t0
        else: new += 1
        seen.add(s1)
    tot = seg[-1][1] - seg[0][1]; T += tot; D += dup
    print(f"{a['T0']:>11s} {a['Route']:3s} {a['From'][:20]:20s}->{a['To'][:20]:20s} {tot/60:5.1f}m dup {dup/60:5.1f}m new {new}")
print(f"ride total {T/3600:.2f} h, dup {D/3600:.2f} h")
