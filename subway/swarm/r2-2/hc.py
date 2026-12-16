# leg-level local search. usage: hc.py plan.txt split_idx iters seed T out.txt
# legs[0:3] fixed; legs[3:split] mutable "day"; legs[split:] fixed "night" suffix.
import sys, random, math, json, dl
f, split, iters, seed, T, outf = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
random.seed(seed)
t0, legs = dl.parse_lines(open(f).read().splitlines())
pre, day, suf = legs[:3], legs[3:split], legs[split:]
PATS = json.load(open("pats.json"))
pool = []
for bf in ("bl2.txt", "bl3.txt"):
    for ln in open(bf):
        if "|" in ln:
            rt, a, b = [x.strip() for x in ln.split("|")]; pool.append((rt, a, b))
d = dl.Dec()
def key(dl_):
    r = d.ev(t0, pre + dl_ + suf)
    if r is None: return 1e12, None
    r2 = d.ev(t0, pre + dl_)
    if r2 is None: return 1e12, None
    return r["end"] + 0.25 * r2["end"] + 3600 * len(r["miss"]), r
def sid(rt, n):
    return dl.res(rt, n)
def shift(leg):
    rt, a, b = leg
    fa, fb = sid(rt, a), sid(rt, b)
    if not fa or not fb or rt not in PATS: return None
    cands = []
    for p in PATS[rt]:
        if fa in p and fb in p:
            i, j = p.index(fa), p.index(fb)
            if i < j: cands.append((p, i, j))
    if not cands: return None
    p, i, j = random.choice(cands)
    k = random.choice([-3, -2, -1, 1, 2, 3])
    if random.random() < 0.5: i = max(0, min(j - 1, i + k))
    else: j = max(i + 1, min(len(p) - 1, j + k))
    return (rt, "[" + p[i] + "]", "[" + p[j] + "]")
stats=[0,0]
cur = day[:]; cs, cr = key(cur); best = (cs, cur[:])
print("start", dl.fmt(cr["end"]), len(cr["miss"]), cs, flush=True)
for it in range(iters):
    nb = cur[:]; n = len(nb); m = random.random()
    if m < 0.2 and n > 1:
        i = random.randrange(n - 1); nb[i], nb[i + 1] = nb[i + 1], nb[i]
    elif m < 0.4:
        i = random.randrange(n); x = nb.pop(i); nb.insert(random.randrange(n), x)
    elif m < 0.5:
        nb.pop(random.randrange(n))
    elif m < 0.75:
        i = random.randrange(n); s = shift(nb[i])
        if s is None: continue
        nb[i] = s
    elif m < 0.9:
        nb.insert(random.randrange(n + 1), random.choice(pool))
    else:
        i = random.randrange(n); rt, a, b = nb[i]; nb[i] = (rt, b, a)
    s, r = key(nb)
    stats[0]+=1
    if r is None: stats[1]+=1; continue
    if s <= cs or random.random() < math.exp(-(s - cs) / T):
        cur, cs, cr = nb, s, r
        if s < best[0]:
            best = (s, nb[:])
            print(f"it {it} end {dl.fmt(r['end'])} miss {len(r['miss'])} key {s:.0f}", flush=True)
            with open(outf, "w") as fo:
                fo.write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n")
                for L in pre + best[1] + suf: fo.write(" | ".join(L) + "\n")
print("done", best[0], stats)
