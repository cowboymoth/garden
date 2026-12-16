import sys, dl
t0, legs = dl.parse_lines(open(sys.argv[1]).read().splitlines())
lo, hi = int(sys.argv[2]), int(sys.argv[3])
d = dl.Dec(); prev = None
for k in range(lo, hi+1):
    r = d.ev(t0, legs[:k], log=True)
    miss = set(r["miss"])
    if prev is not None:
        new = prev - miss
        print(k-1, legs[k-1], dl.fmt(r["end"]), [dl.NAME[x]+"["+x+"]" for x in sorted(new)])
    prev = miss
