# ms.py: same scoring as realday/realscore.py (2 solver procs max, nice), but saves each day's timeline
# usage: python3 ms.py X.legs [train|test|all] [outdir]   -> prints one summary line
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S = '/Users/arakelian/Desktop/garden/subway'; R = S + '/realday'
src = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else 'train'
od = sys.argv[3] if len(sys.argv) > 3 else None
ws = ('train', 'test') if which == 'all' else (which,)
days = [l.split()[0] for w in ws for l in open(f'{R}/days_{w}.txt') if l.strip() and not l.startswith('#')]
if od: os.makedirs(od, exist_ok=True)
def one(d):
    env = dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    try: out = subprocess.run(['nice', S + '/solver', '-legs', src], env=env, capture_output=True, text=True, timeout=30).stdout
    except subprocess.TimeoutExpired: return d, None
    if od: open(f'{od}/x.{d}.out', 'w').write(out)
    m = re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)', out)
    if not m: return d, None
    c, n, ft, fin, h, mi, s = m[-1]
    return d, (int(h)*3600+int(mi)*60+int(s)) if c == n else 10**6
with ThreadPoolExecutor(2) as ex: res = list(ex.map(one, days))
f = lambda s: 'FAIL' if s is None or s >= 10**6 else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
els = sorted(10**6 if r is None else r for d, r in res)
q = lambda p: els[min(len(els)-1, int(p*len(els)))]
print(f"{os.path.basename(src):28s} {which}: under_rec {sum(e < 76482 for e in els)} p25 {f(q(.25))} med {f(int(statistics.median(els)))} best {f(els[0])} | " + ' '.join(f"{d[5:]}={f(r)}" for d, r in res))
