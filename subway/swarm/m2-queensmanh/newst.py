# newst.py PLAN.json  -> per ride: time, route, new station ids (first visit)
import json,sys
d=json.load(open(sys.argv[1])); seen=set()
for a in d['actions']:
    if a['Kind']!='ride': continue
    new=[s for s in a['Stops'] if s not in seen]; seen.update(a['Stops'])
    print(f"{a['T0']}-{a['T1']} {a['Route']:3} {a['FromID']}->{a['ToID']} +{len(new)}: {' '.join(new)}")
print(d['total'])
