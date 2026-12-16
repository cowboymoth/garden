import sys,json,time
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
P=[tuple(x) for x in json.load(open('pool.json'))]
d=dl.Dec(); allst=set()
C=json.load(open('/Users/arakelian/Desktop/garden/subway/.served.json'))
for r,v in C['served'].items():
    if r!='SI': allst|=set(v)
out={}
s=time.time()
for rt,a,b in P:
    cov=set()
    for t in (2*3600,7*3600+1800,12*3600,17*3600+1800,22*3600+1800):
        r=d.ev(t,[(rt,'['+a+']','['+b+']')])
        if r: cov|=allst-set(r['miss'])
    out['|'.join((rt,a,b))]=sorted(cov)
print(time.time()-s)
json.dump(out,open('poolcov.json','w'))
