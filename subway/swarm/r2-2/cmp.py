import sys, dl
d = dl.Dec()
R = []
for f in sys.argv[1:]:
    t0, legs = dl.parse_lines(open(f).read().splitlines())
    r = d.ev(t0, legs); R.append(set(r["miss"]))
    print(f, r["nvis"], dl.fmt(r["end"]))
a, b = R[0], R[1]
print("only missing in first:", [dl.NAME[x]+"["+x+"]" for x in sorted(a-b)])
print("only missing in second:", [dl.NAME[x]+"["+x+"]" for x in sorted(b-a)])
