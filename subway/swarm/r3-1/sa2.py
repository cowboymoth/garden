# SA v2 over day legs with fixed W(20:36)+F ending. score = Ditmars arrival + PEN*missing
import sys, math, random, time
from lib import *
src, out = sys.argv[1], sys.argv[2]
iters = int(sys.argv[3]); seed = int(sys.argv[4]); K0 = int(sys.argv[5]); PEN = float(sys.argv[6])
TS = float(sys.argv[7]) if len(sys.argv) > 7 else 600
random.seed(seed)
t0, legs = legs_from_file(src)
while legs and legs[-1][0] in ("W", "F"): legs = legs[:-1]
dec = Dec()
r = dec.ev(72000, [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
WF = ALL - set(r["miss"])
DIT = ("N", "[R09]", "[R01]")
pool = build_pool2()
poolset = set(pool)
bystation, byroute, byend = {}, {}, {}
for L in pool:
    rt, a, b = L; a, b = a[1:-1], b[1:-1]
    for d in ("0", "1"):
        seq = pat.get((rt, d))
        if not seq or a not in seq or b not in seq: continue
        i, j = seq.index(a), seq.index(b)
        if i < j:
            for s in seq[i:j+1]: bystation.setdefault(s, []).append(L)
            break
    byroute.setdefault(rt, []).append(L)
def score(lg):
    r = dec.ev(t0, lg + [DIT])
    if r is None: return 1e12, set()
    miss = set(r["miss"]) - WF
    return r["end"] + PEN * len(miss), miss
def flip(L): return (L[0], L[2], L[1])
cur = list(legs); cs, cm = score(cur)
best, bs, bm = list(cur), cs, cm
print("start", fmt(int(cs)), len(cm), flush=True)
T1 = 3.0
st = time.time(); last_imp = 0
for it in range(iters):
    T = TS * (T1 / TS) ** (it / iters)
    n = len(cur); new = list(cur)
    mv = random.random()
    if n - K0 < 3: continue
    if mv < 0.12:
        i, j = random.sample(range(K0, n), 2); new[i], new[j] = new[j], new[i]
    elif mv < 0.27:
        i = random.randrange(K0, n); L = new.pop(i); j = random.randrange(K0, n); new.insert(j, L)
    elif mv < 0.37:
        k = random.randint(2, 5); i = random.randrange(K0, n - k + 1); blk = new[i:i+k]; del new[i:i+k]
        j = random.randrange(K0, len(new) + 1); new[j:j] = blk
    elif mv < 0.44:
        i = random.randrange(K0, n); new.pop(i)
    elif mv < 0.62:
        s = random.choice(list(cm)) if cm else random.choice(list(ALL - WF))
        c = bystation.get(s)
        if not c: continue
        L = random.choice(c); j = random.randrange(K0, n + 1); new.insert(j, L)
    elif mv < 0.82:
        i = random.randrange(K0, n); rt, a, b = new[i]
        c = [L for L in byroute.get(rt, []) if L[1] == a or L[2] == b]
        if not c: continue
        new[i] = random.choice(c)
    elif mv < 0.9:
        i, j = sorted(random.sample(range(K0, n), 2))
        if j - i > 8: continue
        blk = [flip(L) for L in new[i:j+1][::-1]]
        new[i:j+1] = blk
    else:
        i = random.randrange(K0, n); new[i] = flip(new[i])
    ns, nm = score(new)
    if ns <= cs or random.random() < math.exp((cs - ns) / T):
        cur, cs, cm = new, ns, nm
        if cs < bs:
            best, bs, bm = list(cur), cs, cm; last_imp = it
    if it - last_imp > iters // 10:
        cur, cs, cm = list(best), bs, bm; last_imp = it
    if it % 20000 == 0:
        print(it, "T=%.0f" % T, "cur", fmt(int(cs)), len(cm), "best", fmt(int(bs)), len(bm), "%.0fs" % (time.time() - st), flush=True)
        write_plan(out, t0, best + [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
write_plan(out, t0, best + [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
print("best", fmt(int(bs)), "missing", len(bm), sorted(bm))
