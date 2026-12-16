# quick summary: arrival at Ditmars (before final N), end, missing count/list
import sys, dl
d = dl.Dec()
for f in sys.argv[1:]:
    t0, legs = dl.parse_lines([l for l in open(f).read().splitlines() if not l.startswith("#")])
    r = d.ev(t0, legs, log=True)
    if r is None: print(f, "BAD"); continue
    dit = [l for l in r["log"] if "-> Astoria-Ditmars Blvd" in l]
    print(f"{f}: ditmars {dit[-1][:22] if dit else '-'} end {dl.fmt(r['end'])} el {dl.fmt(r['end']-r['first'])} miss {len(r['miss'])}: {', '.join(dl.NAME[m]+'['+m+']' for m in r['miss'])[:600]}")
