# miss.py plan.txt [train|test|quick]: replay legs WITHOUT the end sweep; tally which stations are
# still missing on each real day, grouped by the timetable ride that normally collects them.
import sys, os, re, subprocess, json, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
FS='/Users/arakelian/Desktop/garden/subway/swarm/rd1-diagnose/tools/fsolver'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'train'
subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True)
legs=src[:-4]+'.legs'; tt=json.load(open(src[:-4]+'.json'))
first={}
for a in tt['actions']:
    if a['Kind']=='ride':
        for s in a['Stops']:
            if s not in first: first[s]=f"{a['Route']:3s}{a['From'][:16]}>{a['To'][:16]} {a['T0'][:5]}"
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',GOMAXPROCS='1')
    out=subprocess.run([FS,'-legs',legs],env=env,capture_output=True,text=True).stdout
    m=re.search(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\S+)',out)
    miss=re.findall(r'\[([^\]]+)\]',out.split('MISSING:')[1])
    return d,m.group(4),m.group(5),miss
with ThreadPoolExecutor(4) as ex: res=list(ex.map(one,days))
tally=collections.defaultdict(list)
for d,fin,el,miss in res:
    print(d,'legs end',fin,'el',el,'missing',len(miss))
    for s in miss: tally[first.get(s,'(never in timetable)')].append((d[5:],s))
print()
for k,v in sorted(tally.items(),key=lambda kv:-len(set(x[0] for x in kv[1]))):
    dd=sorted(set(x[0] for x in v)); ss=collections.Counter(x[1] for x in v)
    print(f"{len(dd):2d}d {k:45s} stations {dict(ss)}  days {' '.join(dd)}")
