# run.py: save each clean day's real timeline for a legs file (max 2 nice'd solver procs)
# usage: python3 run.py X.legs OUTDIR [daysfile]
import sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor
S = '/Users/arakelian/Desktop/garden/subway'
legs, od = sys.argv[1], sys.argv[2]
df = sys.argv[3] if len(sys.argv) > 3 else S + '/realday/days_clean.txt'
days = [l.split()[0] for l in open(df) if l.strip() and not l.startswith('#')]
os.makedirs(od, exist_ok=True)
def one(d):
    env = dict(os.environ, GTFS_DIR=f'{S}/realday/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1', PLANOUT=f'{od}/{d}.json')
    try: out = subprocess.run(['nice', S + '/solver', '-legs', legs], env=env, capture_output=True, text=True, timeout=60).stdout
    except subprocess.TimeoutExpired: out = 'TIMEOUT\n'
    open(f'{od}/{d}.out', 'w').write(out)
with ThreadPoolExecutor(2) as ex: list(ex.map(one, days))
