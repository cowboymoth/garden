# realscore.py: score a plan on REAL recorded days (what trains actually did), not the timetable.
# The runner follows the plan's legs, boarding the first real train that serves the needed stops;
# anything a disruption made them miss is swept up at the end (greedy completion).
# Prints each day's elapsed, then the MEDIAN (= the time you'd beat on half of days) and more.
# Usage: python3 realday/realscore.py plan.txt|plan.legs [train|test|all]
import sys, os, re, subprocess, statistics, json
from concurrent.futures import ThreadPoolExecutor
S = '/Users/arakelian/Desktop/garden/subway'; R = S + '/realday'
src = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'train'
days = [l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')] if which != 'all' else \
       [l.split()[0] for w in ('train', 'test') for l in open(f'{R}/days_{w}.txt') if l.strip() and not l.startswith('#')]
if src.endswith('.txt'):  # hand plan -> .legs via plan.py (decodes once on the timetable too)
    subprocess.run(['python3', S + '/plan.py', src], capture_output=True, text=True)
    src = src[:-4] + '.legs'
def one(d):
    env = dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    try: out = subprocess.run(['nice', os.environ.get('RS_SOLVER', S + '/solver'), '-legs', src], env=env, capture_output=True, text=True, timeout=30).stdout
    except subprocess.TimeoutExpired: return d, None   # completion wandered (bad day for this plan)
    m = re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)', out)
    if not m: return d, None
    c, n, ft, fin, h, mi, s = m[-1]
    return d, dict(cov=int(c), n=int(n), first=ft, fin=fin, el=int(h)*3600+int(mi)*60+int(s))
with ThreadPoolExecutor(int(os.environ.get("RS_THREADS", "2"))) as ex: res = list(ex.map(one, days))
f = lambda s: 'FAIL' if s >= 10**6 else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
els = []
for d, r in res:
    if not r: print(d, 'FAILED (could not finish within the replay window)'); els.append(10**6); continue
    full = r['cov'] == r['n']; el = r['el'] if full else 10**6
    els.append(el)
    print(f"{d}  {f(r['el']) if full else 'INCOMPLETE '+str(r['cov'])+'/'+str(r['n'])}  first {r['first']}  finish {r['fin']}")
els.sort()
q = lambda p: els[min(len(els)-1, int(p*len(els)))]
print(f"\nRECORD SCORE (25th percentile = the time you beat on 1 attempt in 4): {f(q(.25))}  | days under record 21:14:42: {sum(e < 76482 for e in els)}/{len(els)}")
print(f"REAL-DAY SPREAD ({which}, {len(els)} days): MEDIAN {f(int(statistics.median(els)))} | best {f(els[0])} | 25th pct {f(q(.25))} | 75th pct {f(q(.75))} | worst {f(els[-1])}")
print(f"days under record 21:14:42: {sum(e < 76482 for e in els)}/{len(els)} | under 22:14:10: {sum(e < 80050 for e in els)}/{len(els)}")
