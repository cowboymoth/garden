# mk.py: write a variant .legs from the leader. usage: python3 mk.py NAME T0(HH:MM or -) 'op;op;...'
# ops:  del:i   ins:i:R:FROM:TO (insert before original index i)   set:i:R:FROM:TO   swap:i:j (move leg i to before j)
import json, sys
import os
B = json.load(open(os.environ.get('BASE', '/Users/arakelian/Desktop/garden/subway/swarm/rd1-upside/best_real_260138.legs')))
name, t0, ops = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else '')
legs = [dict(l, _i=i) for i, l in enumerate(B['Legs'])]
for op in [o for o in ops.split(';') if o]:
    p = op.split(':')
    pos = lambda i: next(k for k, l in enumerate(legs) if l.get('_i') == int(i))
    if p[0] == 'del': legs.pop(pos(p[1]))
    elif p[0] == 'ins': legs.insert(pos(p[1]), dict(Route=p[2], From=p[3], To=p[4]))
    elif p[0] == 'app': legs.append(dict(Route=p[1], From=p[2], To=p[3]))
    elif p[0] == 'set': legs[pos(p[1])].update(Route=p[2], From=p[3], To=p[4])
    elif p[0] == 'mv': l = legs.pop(pos(p[1])); legs.insert(pos(p[2]), l)
T0 = B['T0'] if t0 == '-' else int(t0[:2])*3600 + int(t0[3:5])*60
json.dump(dict(T0=T0, Legs=[{k: v for k, v in l.items() if k != '_i'} for l in legs]), open(f'v/{name}.legs', 'w'))
