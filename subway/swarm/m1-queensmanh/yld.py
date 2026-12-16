# yld.py plan.json : per ride, minutes since previous ride ended (incl. walk/wait) + ride minutes, new, min/new
import json, sys
d = json.load(open(sys.argv[1])); prev = None
def s(a, k): return a[k+'s'] + 86400*a['DayOffset'] if False else a[k+'s']
for a in d['actions']:
    if a['Kind'] != 'ride': continue
    t0, t1 = a['T0s'], a['T1s']
    if prev is not None and t0 < prev - 40000: t0 += 86400; t1 += 86400
    if t1 < t0: t1 += 86400
    gap = (t0 - prev)/60 if prev is not None else 0
    rid = (t1 - t0)/60; prev = t1
    print(f"{a['T0']:>12} {a['Route']:3s} {a['From'][:22]:22s}->{a['To'][:22]:22s} gap{gap:5.1f} ride{rid:5.1f} new{a['New']:3d}  {((gap+rid)/a['New']) if a['New'] else 99:5.1f}")
