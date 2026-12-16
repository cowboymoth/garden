import sys
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
t0, legs = dl.parse_lines(open(sys.argv[1]).read().splitlines())
# drop tail N legs
legs = [l for l in legs if not (l[0]=="N" and "Ditmars" in l[1]+l[2])]
blocks = {
 "Wsouth": [("W","Astoria-Ditmars Blvd","Whitehall St-South Ferry")],
 "Wnorth_back": [("W","Whitehall St-South Ferry","Astoria-Ditmars Blvd"),("N","Astoria-Ditmars Blvd","Queensboro Plaza")],
 "NQBP_W": [("N","Queensboro Plaza","Astoria-Ditmars Blvd"),("W","Astoria-Ditmars Blvd","Whitehall St-South Ferry")],
}
d = dl.Dec(); res=[]
for nm, b in blocks.items():
    for i in range(12, len(legs)-6):
        nl = legs[:i] + b + legs[i:]
        r = d.ev(t0, nl)
        if r: res.append((len(r["miss"]), r["end"]-r["first"], i, nm, r["miss"][:6]))
res.sort()
for m,e,i,nm,ms in res[:15]: print(m, dl.fmt(e), i, nm, "after", legs[i-1], ms)
