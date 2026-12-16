# split.py in.txt out.txt [every=8] : split each long leg into sub-legs at well-served stations so a
# truncated/short-turned real train only costs one headway instead of the whole leg (staying on the same train is free).
import sys, json, csv, re, subprocess
from collections import defaultdict
S='/Users/arakelian/Desktop/garden/subway'
src,dst=sys.argv[1],sys.argv[2]; every=int(sys.argv[3]) if len(sys.argv)>3 else 8
subprocess.run(['python3',S+'/plan.py',src],capture_output=True)
acts=[a for a in json.load(open(src[:-4]+'.json'))['actions'] if a['Kind']=='ride']
# station "importance" = number of distinct routes stopping there (timetable)
rt={r['trip_id']:r['route_id'] for r in csv.DictReader(open(S+'/gtfs/trips.txt'))}
routes=defaultdict(set)
for r in csv.DictReader(open(S+'/gtfs/stop_times.txt')):
    routes[r['stop_id'][:3]].add(rt.get(r['trip_id']))
out=[]; j=0
for line in open(src):
    m=re.match(r'^\s*(\S+)\s*\|\s*\[?([^\]|]+?)\]?\s*\|\s*\[?([^\]|#]+?)\]?\s*(#.*)?$',line.rstrip('\n'))
    if not m or line.startswith('#') or line.startswith('T0'): out.append(line.rstrip('\n')); continue
    r,f,t=m.group(1),m.group(2).strip(),m.group(3).strip()
    k=None
    for i in range(j,len(acts)):
        if acts[i]['FromID']==f and acts[i]['ToID']==t: k=i; break
    if k is None or len(acts[k]['Stops'])<=every+2: out.append(line.rstrip('\n')); continue
    j=k+1; st=acts[k]['Stops']; R=acts[k]['Route']
    cuts=[0]
    while len(st)-1-cuts[-1]>every+2:
        lo,hi=cuts[-1]+max(3,every-3),min(len(st)-3,cuts[-1]+every+3)
        best=max(range(lo,hi+1),key=lambda i:(len(routes[st[i]]),-abs(i-cuts[-1]-every)))
        cuts.append(best)
    cuts.append(len(st)-1)
    out.append(f'# split: {line.strip()}')
    for a,b in zip(cuts,cuts[1:]): out.append(f'{R} | [{st[a]}] | [{st[b]}]')
open(dst,'w').write('\n'.join(out)+'\n')
