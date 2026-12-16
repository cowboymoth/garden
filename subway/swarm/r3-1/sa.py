# Simulated annealing over the day legs, with the fixed W(20:36)+F ending.
# score = arrival at Ditmars + PEN * (#stations not covered by day legs nor by the W/F ending)
import sys, math, random, time
from lib import *
args = sys.argv[1:]
src, out = args[0], args[1]
iters = int(args[2]) if len(args) > 2 else 20000
seed = int(args[3]) if len(args) > 3 else 1
K0 = int(args[4]) if len(args) > 4 else 3      # fixed prefix legs
PEN = float(args[5]) if len(args) > 5 else 240
random.seed(seed)
t0, legs = legs_from_file(src)
# strip ending W/F if present
while legs and legs[-1][0] in ("W", "F") and legs[-1][1] in ("Astoria-Ditmars Blvd", "Coney Island-Stillwell Av", "[R01]", "[D43]"):
    legs = legs[:-1]
dec = Dec()
r = dec.ev(72000, [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
WF = ALL - set(r["miss"])
DIT = ("N", "[R09]", "[R01]")
pool = build_pool2()
seg = {}
for (rt, d), seq in pat.items():
    pos = {s: i for i, s in enumerate(seq)}
    pass
bystation = {}
for L in pool:
    rt, a, b = L; a, b = a[1:-1], b[1:-1]
    for d in ("0", "1"):
        seq = pat.get((rt, d))
        if not seq or a not in seq or b not in seq: continue
        i, j = seq.index(a), seq.index(b)
        if i < j:
            for s in seq[i:j+1]: bystation.setdefault(s, []).append(L)
            break
byroute = {}
for L in pool: byroute.setdefault(L[0], []).append(L)
def score(lg):
    r = dec.ev(t0, lg + [DIT])
    if r is None: return 1e12, None
    miss = set(r["miss"]) - WF
    return r["end"] + PEN * len(miss), miss
cur = list(legs); cs, cm = score(cur)
best, bs, bm = list(cur), cs, cm
print("start", fmt(int(cs)), len(cm), flush=True)
T0, T1 = 900.0, 5.0
st = time.time()
for it in range(iters):
    T = T0 * (T1 / T0) ** (it / iters)
    n = len(cur); new = list(cur)
    mv = random.random()
    if n - K0 < 2: mv = 0.5
    try:
        if mv < 0.2:
            i, j = random.sample(range(K0, n), 2); new[i], new[j] = new[j], new[i]
        elif mv < 0.4:
            i = random.randrange(K0, n); L = new.pop(i); j = random.randrange(K0, n); new.insert(j, L)
        elif mv < 0.48:
            i = random.randrange(K0, n); new.pop(i)
        elif mv < 0.68:
            if cm: s = random.choice(list(cm))
            else: s = random.choice(list(ALL - WF))
            c = bystation.get(s)
            if not c: continue
            L = random.choice(c); j = random.randrange(K0, n + 1); new.insert(j, L)
        elif mv < 0.88:
            i = random.randrange(K0, n); rt, a, b = new[i]
            c = [L for L in byroute.get(rt, []) if L[1] == a or L[2] == b]
            if not c: continue
            new[i] = random.choice(c)
        else:
            i, j = sorted(random.sample(range(K0, n), 2))
            if j - i > 6: continue
            new[i:j+1] = new[i:j+1][::-1]
    except ValueError:
        continue
    ns, nm = score(new)
    if ns <= cs or random.random() < math.exp((cs - ns) / T):
        cur, cs, cm = new, ns, nm
        if cs < bs:
            best, bs, bm = list(cur), cs, cm
    if it % 2000 == 0:
        print(it, "T=%.0f" % T, "cur", fmt(int(cs)), len(cm), "best", fmt(int(bs)), len(bm), "%.0fs" % (time.time() - st), flush=True)
write_plan(out, t0, best + [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
print("best", fmt(int(bs)), "missing", len(bm), sorted(bm))
