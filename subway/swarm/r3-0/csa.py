# csa.py PREFIX.txt CLUSTERS.txt SECONDS SEED -> SA over cluster order/variants; writes PREFIX_csa.txt
# CLUSTERS.txt: blocks separated by lines "== name"; within a cluster, variants separated by "--"
import sys, random, math, time
import dl
pref, cfile, secs, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
random.seed(seed)
t0, base = dl.parse_lines(open(pref).read().splitlines())
import os
SUF = os.environ.get("SUF")
suffix = dl.parse_lines(open(SUF).read().splitlines())[1] if SUF else []
clusters = []
for blk in open(cfile).read().split("=="):
    blk = blk.strip()
    if not blk: continue
    lines = blk.splitlines(); nm = lines[0].strip()
    vars_ = []; cur = []
    for ln in lines[1:]:
        ln = ln.split("#")[0].strip()
        if ln == "--": vars_.append(cur); cur = []; continue
        if ln: cur.append(tuple(x.strip() for x in ln.split("|")))
    vars_.append(cur)
    clusters.append((nm, vars_))
D = dl.Dec()
def build(order, var):
    legs = list(base)
    for i in order:
        legs += clusters[i][1][var[i]]
    return legs + suffix
def cost(order, var):
    r = D.ev(t0, build(order, var))
    if r is None: return 1e9, None
    el = r["end"] - r["first"]
    return el + 900 * len(r["miss"]), r
n = len(clusters)
order = list(range(n)); var = [0] * n
if len(sys.argv) > 5:  # initial order given as names
    names = sys.argv[5].split(",")
    order = [next(i for i in range(n) if clusters[i][0] == nm) for nm in names]
    order += [i for i in range(n) if i not in order]
c, r = cost(order, var); best = (c, order[:], var[:], r)
T = 1200.0; start = time.time(); it = 0
while time.time() - start < secs:
    it += 1
    o2, v2 = order[:], var[:]
    m = random.random()
    if m < 0.35:
        i, j = random.sample(range(n), 2); o2[i], o2[j] = o2[j], o2[i]
    elif m < 0.7:
        i = random.randrange(n); x = o2.pop(i); o2.insert(random.randrange(n), x)
    elif m < 0.85:
        i = random.randrange(n); k = random.randint(2, 4); seg = o2[i:i+k]; o2[i:i+k] = seg[::-1]
    else:
        i = random.randrange(n)
        if len(clusters[i][1]) > 1: v2[i] = random.randrange(len(clusters[i][1]))
        else: continue
    c2, r2 = cost(o2, v2)
    frac = (time.time() - start) / secs; Tc = T * (1 - frac) + 30
    if c2 <= c or random.random() < math.exp((c - c2) / Tc):
        order, var, c = o2, v2, c2
        if c < best[0]:
            best = (c, order[:], var[:], r2)
            print("%6.0fs it%d best %s miss %d  %s" % (time.time()-start, it, dl.fmt(int(c) - 900*len(r2["miss"])), len(r2["miss"]), ",".join(clusters[k][0]+("" if var[k]==0 else str(var[k])) for k in order)), flush=True)
c, order, var, r = best
out = pref.replace(".txt", "_csa%d.txt" % seed)
with open(out, "w") as f:
    f.write("T0 %02d:%02d\n" % (t0 // 3600, t0 // 60 % 60))
    for l in build(order, var): f.write(" | ".join(l) + "\n")
print("wrote", out, dl.fmt(int(c)), "miss", r["miss"])
