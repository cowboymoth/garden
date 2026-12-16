# miss.py plan.legs [quick|train|all]: per day, planned-legs-only finish time + MISSING list; then frequency of missing stations
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
legs=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
ws=['train','test'] if which=='all' else [which]
days=[l.split()[0] for w in ws for l in open(f'{R}/days_{w}.txt') if l.strip() and not l.startswith('#')]
def one(d):
    env=dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', GOMAXPROCS='1'); env.pop('COMPLETE',None)
    try: out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: return d,'TIMEOUT',[],''
    m=re.search(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\S+)',out)
    miss=re.findall(r'\[([^\]]+)\]', out.split('MISSING:')[-1]) if 'MISSING:' in out else []
    bad=re.findall(r'BAD LEG: (.*)',out)
    return d, (m.group(0) if m else 'NOMATCH'), miss, bad
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,days))
cnt=collections.Counter()
for d,s,miss,bad in res:
    print(d,s,'| missing',len(miss),' '.join(miss), '| BAD', bad if bad else '')
    cnt.update(miss)
print('FREQ:',' '.join(f'{k}:{v}' for k,v in cnt.most_common()))
