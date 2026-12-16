# sweep.py TT.json OUTDIR: which planned rides "leak" stations into the end-of-route sweep, and what it costs.
# A station leaks on a day if the real run first collects it AFTER the last ride that matches the plan's final
# timetable ride (i.e. the COMPLETE greedy sweep had to go back for it). Sweep minutes of the day are split
# equally across the planned rides whose stations leaked.
import json, sys, os, collections
tt = json.load(open(sys.argv[1])); od = sys.argv[2]
def walk(acts):
    seen = {}; out = []
    for i, a in enumerate(acts):
        if a['Kind'] != 'ride': continue
        for s in a['Stops']:
            if s not in seen: seen[s] = i
    return seen
ttr = [a for a in tt['actions']]
tts = walk(ttr)
lastkey = [(a['FromID'], a['ToID']) for a in ttr if a['Kind'] == 'ride'][-1]
lab = lambda i: f"{ttr[i]['Route']:2s} {ttr[i]['From'][:20]}->{ttr[i]['To'][:20]} tt {ttr[i]['T0']}"
leak = collections.defaultdict(lambda: [0, 0.0, []])   # ride idx -> days, minutes, stations
other = collections.Counter()
tot = {}
for f in sorted(os.listdir(od)):
    if not f.endswith('.json'): continue
    d = f[:-5]
    try: j = json.load(open(f'{od}/{f}'))
    except Exception: continue
    acts = j['actions']
    # last index where the plan's final ride (or the plan) ends: last ride with same from/to as tt final ride
    idx = [i for i, a in enumerate(acts) if a['Kind'] == 'ride' and (a['FromID'], a['ToID']) == lastkey]
    if not idx: continue
    end = idx[-1]
    seen = walk(acts)
    lk = [s for s, i in seen.items() if i > end]
    if not lk: tot[d] = 0; continue
    endt = acts[end]['T1s']; fin = max(acts[seen[s]]['T1s'] for s in lk)
    mins = (fin - endt) / 60; tot[d] = mins
    srcs = collections.defaultdict(list)
    for s in lk:
        if s in tts: srcs[tts[s]].append(s)
        else: other[s] += 1
    for i, ss in srcs.items():
        leak[i][0] += 1; leak[i][1] += mins / len(srcs); leak[i][2] += ss
print(f"days with a sweep: {sum(1 for v in tot.values() if v > 0)}/{len(tot)}   total sweep minutes {sum(tot.values()):.0f}")
print(f"{'planned ride that leaked stations':62s} {'days':>4s} {'min':>5s}  stations (count)")
for i, (n, m, ss) in sorted(leak.items(), key=lambda kv: -kv[1][1]):
    c = collections.Counter(ss)
    print(f"{i:2d} {lab(i):60s} {n:4d} {m:5.0f}  " + ' '.join(f'{s}x{k}' for s, k in c.most_common(8)))
if other: print('not in timetable plan:', dict(other))
