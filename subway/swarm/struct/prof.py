# profile: for each clean day, clock time (elapsed from first train) when running count first reaches checkpoints
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for l in open(S+'/realday/days_clean.txt') if l.strip() and not l.startswith('#')]
cps=[int(x) for x in (sys.argv[2] if len(sys.argv)>2 else '100,200,300,350,400,430,450,465,475').split(',')]
def tsec(s):
    d=0
    if s.startswith('+1 '): d,s=86400,s[3:]
    h,m,x=map(int,s.split(':')); return d+h*3600+m*60+x
def run(gt):
    env=dict(os.environ,NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    if gt: env['GTFS_DIR']=gt
    out=subprocess.run(['nice',S+'/solver','-legs',sys.argv[1]],env=env,capture_output=True,text=True,timeout=60).stdout
    first=None; res={}
    m=re.search(r'first train ((?:\+1 )?\d\d:\d\d:\d\d)',out)
    if m: first=tsec(m.group(1))
    for l in out.splitlines():
        mm=re.match(r'^((?:\+1 )?\d\d:\d\d:\d\d)-((?:\+1 )?\d\d:\d\d:\d\d) .* \+(\d+)\s+(\d+)$',l)
        if mm:
            n=int(mm.group(4))
            for c in cps:
                if n>=c and c not in res: res[c]=tsec(mm.group(2))-first
    return res
f=lambda s:'  --  ' if s is None else f'{s//3600:2d}:{s//60%60:02d}'
tt=run(None)
print('cp      '+' '.join(f'{c:>6}' for c in cps))
print('TT      '+' '.join(f(tt.get(c)) for c in cps))
with ThreadPoolExecutor(2) as ex: R=list(ex.map(lambda d:(d,run(S+'/realday/'+d)),days))
for d,r in R: print(d[5:]+'   '+' '.join(f(r.get(c)) for c in cps))
