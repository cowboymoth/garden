# mk.py BASE.legs OUT.legs op [op ...]   ops:
#   t0=HH:MM                 set start time
#   rep:i:R,F,T[;R,F,T...]   replace leg i with legs
#   ins:i:R,F,T[;...]        insert legs before index i
#   del:i                    delete leg i
#   tail:BASE2:k             replace last k legs of BASE with last k2 legs of BASE2 (k2 given as BASE2:k:k2)
import json, sys
j = json.load(open(sys.argv[1])); L = j['Legs']
def legs(s): return [dict(Route=a, From=b, To=c) for a, b, c in (x.split(',') for x in s.split(';'))]
for op in sys.argv[3:]:
    if op.startswith('t0='): h, m = op[3:].split(':'); j['T0'] = int(h)*3600 + int(m)*60
    elif op.startswith('rep:'): _, i, s = op.split(':', 2); i = int(i); L[i:i+1] = legs(s)
    elif op.startswith('ins:'): _, i, s = op.split(':', 2); i = int(i); L[i:i] = legs(s)
    elif op.startswith('del:'): del L[int(op[4:])]
    elif op.startswith('tail:'): _, f2, k, k2 = op.split(':'); L2 = json.load(open(f2))['Legs']; L[len(L)-int(k):] = L2[len(L2)-int(k2):]
j['Legs'] = L; json.dump(j, open(sys.argv[2], 'w'))
print(sys.argv[2], len(L), 'legs, T0', f"{j['T0']//3600:02d}:{j['T0']//60%60:02d}")
