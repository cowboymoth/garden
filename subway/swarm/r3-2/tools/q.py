# fast decode via dl: q.py plan.txt [-a]  (prints timeline compactly, end, missing)
import sys
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
t0,legs=dl.parse_lines(open(sys.argv[1]).read().splitlines())
d=dl.Dec(); r=d.ev(t0,legs,log=True)
if not r: print("BAD PLAN"); sys.exit()
for l in r['log']:
    if '-a' in sys.argv or ' ride ' in l: print(l[:118])
print("covered",r['nvis'],"end",dl.fmt(r['end']),"elapsed",dl.fmt(r['end']-r['first']),"missing",len(r['miss']))
print("MISSING:",", ".join(f"{dl.NAME[m]}[{m}]" for m in r['miss']))
