# luckscan.py: OPTIMISTIC real-day view of a plan. For each real day, try every start time
# within +-90 min (2-min steps) and keep the best -- i.e. "if you happened to start at the
# luckiest moment that day". Same leg-following replay as realscore.py.
# Usage: python3 realday/luckscan.py plan.legs [train|test|quick]
import sys, os, re, subprocess, json, statistics, tempfile
from concurrent.futures import ThreadPoolExecutor
S = '/Users/arakelian/Desktop/garden/subway'; R = S + '/realday'
legs = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'train'
days = [l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
L = json.load(open(legs)); T0 = L['T0']
tmp = tempfile.mkdtemp()
def run(d, t0):
    f = f'{tmp}/{d}_{t0}.legs'; json.dump(dict(L, T0=t0), open(f, 'w'))
    env = dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    try: out = subprocess.run([S + '/solver', '-legs', f], env=env, capture_output=True, text=True, timeout=20).stdout
    except subprocess.TimeoutExpired: return None
    m = re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)', out)
    if not m or m[-1][0] != m[-1][1]: return None
    c, n, ft, fin, h, mi, s = m[-1]; return (int(h)*3600+int(mi)*60+int(s), ft)
f = lambda s: f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
best = {}
jobs = [(d, T0 + k*120) for d in days for k in range(-45, 46)]
with ThreadPoolExecutor(3) as ex:
    for (d, t0), r in zip(jobs, ex.map(lambda j: run(*j), jobs)):
        if r and (d not in best or r[0] < best[d][0]): best[d] = r
els = []
for d in days:
    if d in best: print(d, 'best start', best[d][1], 'elapsed', f(best[d][0])); els.append(best[d][0])
    else: print(d, 'no complete run'); els.append(10**6)
els.sort()
print(f'\nLUCKIEST-START SCORE ({which}): median {f(int(statistics.median(els))) if statistics.median(els) < 10**6 else "FAIL"} | best day {f(els[0])} | days under 21:14:42: {sum(e < 76482 for e in els)}/{len(els)}')
