# enum.py template.txt variants.py : evaluate all combos of placeholder variants; print best
import sys, itertools, dl
tmpl = open(sys.argv[1]).read(); V = {}; exec(open(sys.argv[2]).read())  # defines V = {"A": [...], ...}
keys = [k for k in V if "{"+k+"}" in tmpl]
d = dl.Dec(); res = []
for combo in itertools.product(*[range(len(V[k])) for k in keys]):
    s = tmpl
    for k, i in zip(keys, combo): s = s.replace("{"+k+"}", V[k][i])
    t0, legs = dl.parse_lines(s.splitlines())
    r = d.ev(t0, legs, log=True)
    if r is None: print("bad", combo); continue
    sf = [l[:8]+"->"+l[9:17] for l in r["log"] if "ride 1   South Ferry" in l or "ride 1   Chambers" in l][-1:]
    res.append((len(r["miss"]), r["end"], sf[0] if sf else "-", combo, s))
res.sort(key=lambda x: (x[0], x[1], x[2]))
for m, e, sf, c, s in res[:int(sys.argv[3]) if len(sys.argv) > 3 else 15]:
    print(m, dl.fmt(e), sf, dict(zip(keys, c)))
open(sys.argv[1] + ".best", "w").write(res[0][4])
