import sys, dl
d = dl.Dec()
for f in sys.argv[1:]:
    t0, legs = dl.parse_lines(open(f).read().splitlines())
    r = d.ev(t0, legs)
    if r is None: print(f, "BAD"); continue
    print(f, "covered", r["nvis"], "elapsed", dl.fmt(r["end"] - r["first"]), "end", dl.fmt(r["end"]), "miss", " ".join(dl.NAME[m]+"["+m+"]" for m in r["miss"]))
