# rem.py a.json b.json ... : list stations NOT covered by union of these plans, grouped by route
import json,sys
C=json.load(open('/Users/arakelian/Desktop/garden/subway/.served.json'));S=C['served'];N=C['name']
allst=set(s for r,v in S.items() if r!='SI' for s in v)
cov=set()
for f in sys.argv[1:]:
    for a in json.load(open(f))['actions']:
        for s in (a.get('Stops') or [a.get('FromID'),a.get('ToID')]) if a['Kind']=='ride' else []:
            cov.add(s)
rem=allst-cov
print(len(rem),'remaining')
done=set()
for r in sorted(S,key=lambda r:-len(set(S[r])&rem)):
    x=[s for s in S[r] if s in rem and s not in done]
    if not x or r=='SI': continue
    done|=set(x)
    print(f'{r:3} {len(x):3}:',', '.join(f'{N[s][:16]}[{s}]' for s in x))
