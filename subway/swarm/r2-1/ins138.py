import dl, sys
lines = [l for l in open(sys.argv[1]).read().splitlines() if l.strip()]
t0, legs = dl.parse_lines(lines)
cands = [("4","[415]","138 St-Grand Concourse"),("5","[222]","138 St-Grand Concourse"),("4","125 St","138 St-Grand Concourse"),("5","125 St","138 St-Grand Concourse"),("4","138 St-Grand Concourse","125 St"),("4","138 St-Grand Concourse","Woodlawn"),("2","Wakefield-241 St","[222]")]
d = dl.Dec(); res = []
for i in range(len(legs)+1):
    for c in cands[:6]:
        L = legs[:i] + [c] + legs[i:]
        r = d.ev(t0, L, log=True)
        if r is None: continue
        sf = [l for l in r["log"] if "ride 1   South Ferry" in l]
        res.append((r["end"], len(r["miss"]), sf[0][:8] if sf else "", i, c))
res.sort(key=lambda x:(x[1],x[0],x[2]))
for x in res[:15]: print(dl.fmt(x[0]), x[1], x[2], x[3], x[4], legs[x[3]-1] if x[3] else None)
