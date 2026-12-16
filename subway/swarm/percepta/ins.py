# try inserting each candidate leg at each position; report best (by end, then missing)
import sys, dl
f = sys.argv[1]; cands = [l.split("|") for l in sys.argv[2:]]
lines = [l for l in open(f).read().splitlines() if l.strip() and not l.startswith("#")]
t0, legs = dl.parse_lines(lines)
d = dl.Dec(); res = []
for c in cands:
    c = tuple(x.strip() for x in c)
    for i in range(3, len(legs) - 2):
        nl = legs[:i] + [c] + legs[i:]
        r = d.ev(t0, nl)
        if r: res.append((len(r["miss"]), r["end"], i, c))
res.sort()
for m, e, i, c in res[:8]: print(m, dl.fmt(e), i, c, "after:", legs[i-1])
