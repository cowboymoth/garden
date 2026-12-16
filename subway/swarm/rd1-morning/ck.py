# ck.py plan.txt|legs [quick|train] [nlines] : per-day replay timelines (first nlines rides) + final elapsed
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'; n=int(sys.argv[3]) if len(sys.argv)>3 else 25
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')] if which not in ('all',) else []
if len(sys.argv)>4: days=sys.argv[4].split(',')
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True); src=src[:-4]+'.legs'
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired: out='TIMEOUT'
    return d,out
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,days))
for d,out in res:
    L=[l for l in out.splitlines() if ' ride ' in l or ' walk ' in l]
    bad=[l for l in out.splitlines() if l.startswith('BAD')]
    fin=[l for l in out.splitlines() if l.startswith('covered')]
    print('=====',d,bad,fin[-1] if fin else 'NOFIN')
    for l in L[:n]: print('  ',l[:105])
