# cp.py "PATTERN" plan1.txt plan2.txt ... [--days quick|train] : per day, elapsed (from first train) & covered at first ride line matching PATTERN
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
args=sys.argv[1:]; which='quick'
if '--days' in args: i=args.index('--days'); which=args[i+1]; del args[i:i+2]
pat=args[0]; plans=args[1:]
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
legs=[]
for p in plans:
    if p.endswith('.txt'): subprocess.run(['python3',S+'/plan.py',p],capture_output=True,text=True); p=p[:-4]+'.legs'
    legs.append(p)
def sec(t):
    d=0
    if t.startswith('+1 '): d=86400; t=t[3:]
    h,m,s=map(int,t.split(':')); return d+h*3600+m*60+s
def one(job):
    d,lg=job
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',lg],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired: return 'TIMEOUT'
    L=[l for l in out.splitlines() if (' ride ' in l or ' walk ' in l)]
    if not L: return 'none'
    t0=sec(L[0].split('-')[0].strip()) if not L[0].startswith('+1') else 0
    fin=[l for l in out.splitlines() if l.startswith('covered')]
    el=re.search(r'elapsed (\S+)',fin[-1]).group(1) if fin else 'NOFIN'
    for l in L:
        if re.search(pat,l):
            m=re.match(r'(\+1 )?(\d\d:\d\d:\d\d)',l); t=sec((m.group(1) or '')+m.group(2))
            cov=int(l.split()[-1]); e=t-t0
            return f'{e//3600}:{e//60%60:02d} c{cov} [{el}]'
    return f'nomatch [{el}]'
jobs=[(d,l) for d in days for l in legs]
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,jobs))
k=0
for d in days:
    print(d,' | '.join(f'{res[k+i]:>22}' for i in range(len(legs)))); 
    k+=len(legs)
