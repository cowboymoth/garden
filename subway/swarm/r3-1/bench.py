import sys, time
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/r3-1")
from dl import Dec, parse_lines
t0, legs = parse_lines(open(sys.argv[1]).read().splitlines())
d = Dec(); d.ev(t0, legs)
s = time.time()
for i in range(20): r = d.ev(t0, legs)
print((time.time()-s)/20, r.keys(), r["nvis"], r["end"]-r["first"])
