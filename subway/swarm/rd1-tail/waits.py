# waits.py plan.legs [quick|train] [minwait]: per day, list waits >= minwait minutes (where they happened) and final result
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
legs=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'; mw=int(sys.argv[3]) if len(sys.argv)>3 else 15
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
def sec(c):
    d=86400 if c.startswith('+1') else 0; h,m,s=map(int,c.split()[-1].split(':')); return d+h*3600+m*60+s
def one(d):
    env=dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired: return d,['TIMEOUT']
    res=[]; prev=None
    for ln in out.splitlines():
        m=re.match(r'((?:\+1 )?\d\d:\d\d:\d\d)-((?:\+1 )?\d\d:\d\d:\d\d) (\w+)\s+(\S*)\s+(.{30}) -> (.{30}) \+(\d+)\s+(\d+)',ln)
        if m:
            a,b=sec(m.group(1)),sec(m.group(2))
            if prev is not None and m.group(3)=='ride' and a-prev>=mw*60:
                res.append(f"{m.group(1)[-8:-3]} wait{(a-prev)//60:3d}m {m.group(4)} @{m.group(5).strip()[:18]}")
            prev=b
        if ln.startswith('covered'): res.append(ln.split(', ')[-1])
    return d,res
with ThreadPoolExecutor(6) as ex:
    for d,res in ex.map(one,days): print(d, ' | '.join(res))
