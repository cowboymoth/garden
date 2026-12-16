# sweep.py: per day, the rides after the plan's last planned ride (= end-of-day sweep) and how long they took
import sys, glob, os
from frag import parse, fmt
tt = parse(sys.argv[1]); D = sys.argv[2]
last = [r for r in tt if r['kind'] == 'ride'][-1]
for fn in sorted(glob.glob(f'{D}/x.*.out')):
    rl = parse(fn); k = max((i for i, r in enumerate(rl) if r['kind'] == 'ride' and r['frm'] == last['frm'] and r['to'] == last['to']), default=None)
    if k is None: print(os.path.basename(fn), 'plan end not reached'); continue
    sw = [r for r in rl[k+1:] if r['kind'] == 'ride' and r['new'] > 0]
    print(os.path.basename(fn)[2:12], f"sweep {(rl[-1]['t1']-rl[k]['t1'])/60:4.0f} min", '; '.join(f"{r['route']} {r['frm'][:14]}->{r['to'][:14]} +{r['new']}" for r in sw))
