# usage: ev.py pre suf mid1 [mid2 ...]  -> end time, missing for each middle
import sys, dl
d = dl.Dec()
pre = open(sys.argv[1]).read().splitlines(); suf = open(sys.argv[2]).read().splitlines()
for m in sys.argv[3:]:
    lines = pre + open(m).read().splitlines() + suf
    t0, legs = dl.parse_lines(lines)
    r = d.ev(t0, legs, log=True)
    if r is None: print(m, "BAD"); continue
    print(m, dl.fmt(r["end"]), "elapsed", dl.fmt(r["end"]-r["first"]), "miss", len(r["miss"]), [dl.NAME[x] for x in r["miss"]][:12])
    if "-v" in sys.argv[0:1]: pass
