import sys
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
t0, legs = dl.parse_lines(open(sys.argv[1]).read().splitlines())
blocks = {
 "5to138": [("5","125 St","[416]")],
 "4to138": [("4","125 St","[416]")],
 "5from222": [("5","[222]","[416]")],
 "4from138": [("4","[416]","125 St")],
 "5from138": [("5","[416]","125 St")],
 "5from138_86": [("5","[416]","86 St")],
}
d = dl.Dec(); res=[]
for nm, b in blocks.items():
    for i in range(1, len(legs)+1):
        nl = legs[:i] + b + legs[i:]
        try: r = d.ev(t0, nl)
        except Exception as e: r=None
        if r: res.append((len(r["miss"]), r["end"]-r["first"], i, nm, r["miss"][:4]))
res.sort()
for m,e,i,nm,ms in res[:12]: print(m, dl.fmt(e), i, nm, "after", legs[i-1], ms)
