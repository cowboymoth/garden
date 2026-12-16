# miss.py plan.legs [days-tag]: run plan legs WITHOUT the sweep on each day; tally which stations are missing.
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'reg'
if which=='reg': days=[d for d in [l.split()[0] for l in open(f'{R}/days_train.txt') if l.strip() and not l.startswith('#')] if d>='2026-11-13' and d!='2026-12-01']
else: days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#') and '12-01' not in l]
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',GOMAXPROCS='1')
    out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True).stdout
    m=re.findall(r'now (.+?), elapsed (\S+)',out); ms=re.findall(r'MISSING:(.*)',out)
    return d,(m[-1] if m else None),(re.findall(r' ([^\[]+?)\[(\w+)\]',ms[-1]) if ms else [])
with ThreadPoolExecutor(4) as ex: res=list(ex.map(one,days))
tally=collections.Counter()
for d,m,ms in res:
    print(d, m, len(ms), ' '.join(i for _,i in ms)[:200])
    for n,i in ms: tally[(i,n)]+=1
print('\nmost often missing:'); print('  '.join(f'{n}[{i}]x{c}' for (i,n),c in tally.most_common(40)))
