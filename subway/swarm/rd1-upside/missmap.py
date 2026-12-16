# missmap.py plan.txt [quick|train]: which timetable ride first covers each station that real days end up MISSING (no completion)
import sys, os, re, subprocess, json, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
subprocess.run(['python3',S+'/plan.py',src],capture_output=True)
legs=src[:-4]+'.legs'; J=json.load(open(src[:-4]+'.json'))
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')] if which in('quick','train','test') else which.split(',')
owner={}; rides=[]
seen=set()
for a in J['actions']:
    if a['Kind']!='ride': continue
    i=len(rides); rides.append(f"{a['T0'][:5]} {a['Route']:3} {a['From'][:20]:20} -> {a['To'][:20]}")
    for s in a['Stops']:
        if s not in seen: seen.add(s); owner[s]=i
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',GOMAXPROCS='1')
    out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True).stdout
    m=re.findall(r'elapsed (\S+)\nMISSING:(.*)',out)
    if not m: return d,None,[]
    return d,m[-1][0],re.findall(r'\[(\w+)\]',m[-1][1])
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,days))
tab=collections.defaultdict(list)
for d,el,ms in res:
    print(d,el,len(ms))
    for s in ms: tab[owner.get(s,-1)].append((d[5:],s))
for i in sorted(tab):
    byd=collections.defaultdict(list)
    for d,s in tab[i]: byd[d].append(s)
    print(f"{i:3} {rides[i] if i>=0 else '?':55} {len(byd)} days: "+' '.join(f"{d}:{','.join(v)}" for d,v in byd.items())[:300])
