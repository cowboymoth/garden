# waits.py plan.json -> per-leg summary incl. waiting before each ride
import json, sys
d = json.load(open(sys.argv[1])); A = d['actions']; prev = None
f = lambda t: f"{t//3600:02d}:{t//60%60:02d}"
tw = 0
for a in A:
    t0, t1 = a['T0s'] + (a['DayOffset'] if a['T0s'] < 40000 and a['DayOffset'] else 0), a['T1s']
    t0 = a['T0s']; t1 = a['T1s']
    w = t0 - prev if prev is not None else 0
    tw += max(w, 0)
    k = 'ride ' + a['Route'] if a['Kind'] == 'ride' else 'walk'
    print(f"{f(t0)}-{f(t1)} wait{w//60:4d}m  {k:7s} {a['From'][:24]:24s}->{a['To'][:24]:24s} {(t1-t0)//60:4d}m +{a['New']} {a.get('Meters',0):.0f}")
    prev = t1
print("total wait min", tw//60)
