# score a route on every real day with the standalone decoder; time = first train -> LAST NEW STATION
# usage: python3 score70.py route.legs [N best days to show]
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S = '/Users/arakelian/Desktop/garden/subway'
days = sorted(d for d in os.listdir(S + '/realday') if d.startswith('2026-') and os.path.exists(f'{S}/realday/{d}/stop_times.txt'))
if os.environ.get('DAYS'): days = [l.split()[0] for l in open(os.environ['DAYS']) if l.strip() and not l.startswith('#')]
def tsec(s):
    d = 0
    if s.startswith('+1 '): d, s = 86400, s[3:]
    h, m, x = map(int, s.split(':')); return d + h * 3600 + m * 60 + x
def one(d):
    env = dict(os.environ, GTFS_DIR=f'{S}/realday/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    try: out = subprocess.run(['nice', os.environ.get('SOLVER', S + '/solver'), '-legs', sys.argv[1]] + os.environ.get('SFLAGS', '').split(), env=env, capture_output=True, text=True, timeout=40).stdout
    except subprocess.TimeoutExpired: return d, None
    m = re.search(r'covered (\d+)/(\d+), first train ((?:\+1 )?\d\d:\d\d:\d\d)', out)
    if not m or m.group(1) != m.group(2): return d, None
    first = tsec(m.group(3)); last = None
    for l in out.splitlines():
        mm = re.match(r'^((?:\+1 )?\d\d:\d\d:\d\d)-((?:\+1 )?\d\d:\d\d:\d\d) .* \+(\d+)\s+\d+$', l)
        if mm and int(mm.group(3)) > 0: last = tsec(mm.group(2))
    return d, (last - first) if last else None
with ThreadPoolExecutor(int(os.environ.get('T', '3'))) as ex: res = [r for r in ex.map(one, days)]
ok = sorted((t, d) for d, t in res if t)
f = lambda s: f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
allt = sorted([t for t, d in ok] + [10**6] * (len(days) - len(ok)))
q = lambda p: allt[min(len(allt) - 1, int(p * len(allt)))]
g = lambda s: 'FAIL' if s >= 10**6 else f(s)
print(f"{os.path.basename(sys.argv[1]):28} | 1-in-4 {g(q(.25))} | median {g(q(.5))} | best {g(allt[0])} | done {len(ok)}/{len(days)} | best days: " + '  '.join(f'{d[5:]} {f(t)}' for t, d in ok[:k]))
