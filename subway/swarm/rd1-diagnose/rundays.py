# run a .legs plan on each day of a set; save full solver output to OUTDIR/<day>.out
import sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
legs, which, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
tmo = int(sys.argv[4]) if len(sys.argv)>4 else 120
os.makedirs(outdir, exist_ok=True)
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
def one(d):
    env=dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    p=subprocess.Popen([S+'/solver','-legs',legs],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    try: out,_=p.communicate(timeout=tmo)
    except subprocess.TimeoutExpired:
        p.kill(); out,_=p.communicate(); out='TIMEOUT\n'+(out or '')
    open(f'{outdir}/{d}.out','w').write(out)
with ThreadPoolExecutor(6) as ex: list(ex.map(one,days))
