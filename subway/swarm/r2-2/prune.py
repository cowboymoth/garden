import sys, dl
t0, legs = dl.parse_lines(open(sys.argv[1]).read().splitlines())
d = dl.Dec()
def ev(L):
    r = d.ev(t0, L); return (len(r["miss"]), r["end"])
base = ev(legs); i = 3
while i < len(legs):
    nl = legs[:i] + legs[i+1:]
    if ev(nl) <= base: legs = nl; base = ev(legs)
    else: i += 1
with open(sys.argv[2], "w") as f:
    f.write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n")
    for L in legs: f.write(" | ".join(L) + "\n")
print(base, len(legs))
